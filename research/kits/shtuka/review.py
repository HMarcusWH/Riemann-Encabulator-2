"""Recompute the evidence by subspace ranks. Does not import the producer."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from model import Q, bands, bind, canonical, linear, need, rational, read, array


def rank(cols, rows):
    # Independent sequential span calculation. 'rows' also fixes empty shapes.
    basis = {}
    for c in cols:
        need(len(c) == rows, "row count")
        v = list(c)
        while any(v):
            i = max(j for j, x in enumerate(v) if x)
            if i not in basis:
                basis[i] = v
                break
            u = basis[i]
            w = v[i] / u[i]
            v = [x - w * y for x, y in zip(v, u)]
    return len(basis)


def invert_table(R, a, b):
    # Work on actual jumps, including gaps and repeated grades.
    X, Y = sorted(set(a)), sorted(set(b))
    D = {(i, j): R(x, y) for i, x in enumerate(X) for j, y in enumerate(Y)}
    out = []
    for (i, j), d in D.items():
        m = d - D.get((i + 1, j), 0) - D.get((i, j + 1), 0) + D.get((i + 1, j + 1), 0)
        need(m >= 0, "negative joint mass")
        out.extend([[X[i], Y[j]] for _ in range(m)])
    return out


def verify_bars(c, states, bars, n, rk):
    # Check every closed interval of sample points by its first and last
    # occupied bands. Intersections are built by stacking equality constraints.
    need(type(bars) is list and len(bars) <= n * max(0, len(c) - 1), "bar count")
    vectors = []
    spaces = [[v for i, v in zip(L, M) if i == 1] for L, M in states]
    for el in bars:
        b, a, vec = array(el, 3)
        l, r = c.index(rational(b)), c.index(rational(a))
        need(l < r, "empty bar")
        v = [rational(x, 8192) for x in array(vec, n)]
        for H in spaces[l + 1 : r + 1]:
            need(rk(H + [v], n) == len(H), "bar leaves its subspace")
        vectors.append((l, r, v))
    for l in range(1, len(c)):
        for r in range(l, len(c)):
            active = [v for i, j, v in vectors if i < l and r <= j]
            need(rk(active, n) == len(active), "dependent bars")
            # Variables are the common v and the unique local coordinates c_h.
            # Eliminate v by equating all local expansions to the first.
            T = spaces[l : r + 1]
            rows = n * (r - l)
            A = [x * (r - l) for x in T[0]]
            for j, H in enumerate(T[1:]):
                A.extend(
                    [Q(0)] * (j * n) + [-z for z in x] + [Q(0)] * (rows - n * (j + 1)) for x in H
                )
            need(len(A) - rk(A, rows) == len(active), "interval span mismatch")


def review_bands(g, result, rk):
    n, c, states = bands(g)
    for L, B in states:
        need(rk(B, n) == n, "singular basis")
    legs, points = [], []
    for u, (a, P), (b, Qb) in zip(c, states, states[1:]):

        def intersect(i, j):
            H = [x for x, t in zip(P, a) if t >= i]
            K = [x for x, t in zip(Qb, b) if t >= j]
            return len(H) + len(K) - rk(H + K, n)

        J = invert_table(intersect, a, b)
        need(
            sorted(x for x, y in J) == sorted(a) and sorted(y for x, y in J) == sorted(b),
            "marginals",
        )
        if all(x == y for x, y in J):
            continue
        points.append(u)
        dot = sum(x * y for x, y in J)
        dist = sum(a) + sum(b) - 2 * sum(min(x, y) for x, y in J)
        legs.append(
            dict(
                at=str(u),
                joint=J,
                pos=sorted(y - x for x, y in J),
                degree=sum(b) - sum(a),
                distance=dist,
                d2_squared=sum(x * x for x in a + b) - 2 * dot,
                pairing=dot,
            )
        )
    need(sum(l["degree"] for l in legs) == 0, "total modification")
    eps = min((v / u - 1 for u, v in zip(points, points[1:])), default=Q(1))
    exp_rk, wt = Q(1), Q()
    for (a, _), l, r in zip(states[1:], c, c[1:]):
        exp_rk *= (r / l) ** sum(a)
        wt += (r - l) * sum(a)
    one = all(not any(x >= 2 for x in L) for L, B in states)
    bars = result["bars"] if one else None
    if one:
        verify_bars(c, states, bars, n, rk)
        true = set(map(str, points))
        need(all(l in true and r in true for l, r, _ in bars), "bar endpoint is not a leg")
    return dict(
        legs=legs, epsilon=str(eps), exp_rk=str(exp_rk), wt=str(wt), order_one=one, bars=bars
    )


def review_linear(g, rk):
    a, b, A, k, s = linear(g)

    def table(t):
        H = [(u, v) for x, (u, v) in enumerate(zip(a, A)) if k is None or k[x] == t]

        def R(i, j):
            X = [v for u, v in H if u >= i]
            Y = [[z for w, z in zip(b, col) if w < j] for col in X]
            return rk(X, len(b)) - rk(Y, sum(w < j for w in b))

        return invert_table(R, [u for u, v in H], b)

    if k is None:
        J = table(None)
        leaks = []
        for p in range(min(b) - s + 1, max(a) + 1):
            X = [[z for w, z in zip(b, v) if w < p + s] for t, v in zip(a, A) if t >= p]
            r = rk(X, sum(w < p + s for w in b))
            if r:
                leaks.append([p, r])
        raw = [b[y] - a[x] for x, v in enumerate(A) for y, z in enumerate(v) if z]
        return dict(
            joint=J,
            pos=sorted(y - x for x, y in J),
            max_shift=min(raw, default=None),
            preserves=all(v >= s for v in raw),
            leaks=leaks,
            shear_distance=2 * sum(v for p, v in leaks),
        )
    J = [[t, x, y] for t in sorted(set(k)) for x, y in table(t)]
    need(all(x <= y for t, x, y in J) and len(J) == rk(A, len(b)), "rank mismatch")

    # Second differences of the integrated excess recover each page.
    def loss(r):
        return sum(max(r + i - j, 0) for t, i, j in J)

    page = max((j - i for t, i, j in J), default=-1) + 1
    rows = [
        [r, len(a) - 2 * (loss(r) - loss(r - 1)), loss(r + 1) - 2 * loss(r) + loss(r - 1)]
        for r in range(page + 1)
    ]

    def cut(cols, j):
        return rk(cols, len(b)) - rk(
            [[v for w, v in zip(b, col) if w < j] for col in cols], sum(w < j for w in b)
        )

    W = []
    for p in range(min(a, default=0) + 1, max(a, default=0) + 1):
        H = [v for i, v in zip(a, A) if i >= p]
        W.append([p, [cut(A, j) - cut(H, j) for j in range(p, max(a) + 1)]])
    return dict(
        degree_pairs=J,
        pages=rows,
        stable_from=page,
        stable_dimension=len(a) - 2 * rk(A, len(b)),
        block_8_7=W,
    )


def review_legs(g, result, rk):
    from model import legs

    n, types = legs(g)
    if result["realizable"] is True:
        w = result["witness"]
        need(w["cuts"] == g["cuts"] and w["n"] == n, "changed legs")
        proof = review_bands(w, result["profile"], rk)
        need([v["pos"] for v in proof["legs"]] == types, "wrong modification")
        return dict(realizable=True, witness=w, profile=proof)

    # Independent negative replay. Keep the coordinate labels all the way
    # through, assign each shift once, and only sort to report layer sizes.
    def extend(x, L):
        if not x:
            yield ()
        else:
            for j, h in enumerate(L):
                if (not j or h != L[j - 1]) and x[0] + h >= 0:
                    for tail in extend(x[1:], L[:j] + L[j + 1 :]):
                        yield (x[0] + h,) + tail

    zero = (0,) * n
    X = {zero}
    sizes = [1]
    for L in types:
        X = {v for x in X for v in extend(x, L)}
        sizes.append(len({tuple(sorted(x)) for x in X}))
    need(zero not in X, "reachable zero contradicts negative decision")
    return dict(realizable=False, reachable_counts=sizes)


def check(g, receipt, rk=rank):
    need(receipt["goal_sha256"] == bind(g), "changed goal")
    if g["kind"] == "legs":
        expected = review_legs(g, receipt["result"], rk)
    elif g["kind"] == "bands":
        expected = review_bands(g, receipt["result"], rk)
    else:
        expected = review_linear(g, rk)
    doc = dict(format="re2-research/flag-profile-v1", goal_sha256=bind(g), result=expected)
    need(canonical(doc) == canonical(receipt), "unsupported or incorrect evidence")
    return expected


if __name__ == "__main__":
    try:
        check(read(sys.argv[1]), read(sys.argv[2]))
        print("PASS")
    except (ValueError, TypeError, KeyError, IndexError, ArithmeticError, RecursionError) as e:
        sys.exit("Rejected: " + str(e))
