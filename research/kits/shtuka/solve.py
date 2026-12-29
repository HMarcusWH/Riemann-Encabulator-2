"""Producer. One ordered column reduction per linear map or adjacent pair."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from model import Q, bands, bind, canonical, eye, linear, need, read
from collections import Counter


def echelon(rows, n):
    rows = [r[:] for r in rows]
    pivots = []
    for j in range(n):
        t = len(pivots)
        q = next((i for i in range(t, len(rows)) if rows[i][j]), None)
        if q is None:
            continue
        pivots.append(j)
        rows[q], rows[t] = rows[t], rows[q]
        rows[t] = [x / rows[t][j] for x in rows[t]]
        for i, v in enumerate(rows):
            if i != t and v[j]:
                rows[i] = [x - v[j] * y for x, y in zip(v, rows[t])]
    return rows, pivots


def inverse(cols):
    n = len(cols)
    rows, pivots = echelon([list(r) + u for r, u in zip(zip(*cols), eye(n))], n)
    need(len(pivots) == n, "singular adapted basis")
    return [r[n:] for r in rows]


def null(rows, n):
    reduced, pivots = echelon(rows, n)
    out = []
    for j, v in enumerate(eye(n)):
        if j not in pivots:
            for i, k in enumerate(pivots):
                v[k] = -reduced[i][j]
            out.append(v)
    return out


def matches(a, b, A):
    # For every source threshold, the processed prefix spans its image.
    # Distinct leading target rows remain independent after any low-row projection.
    piv = {}
    targets = sorted(range(len(b)), key=lambda y: (b[y], y))
    for x in sorted(range(len(a)), key=lambda x: (-a[x], x)):
        v = A[x]
        for y in targets:
            if not v[y]:
                continue
            if y not in piv:
                piv[y] = [z / v[y] for z in v]
                yield x, y
                break
            v = [z - v[y] * w for z, w in zip(v, piv[y])]


def bars(states, inv, cuts, n):
    # For each contiguous interval, extend the sum of its two one-step
    # extensions to a basis. Only these extra directions are born here.
    annih = [[r for grade, r in zip(L, M) if not grade] for (L, _), M in zip(states, inv)]
    spaces, answer = {}, []
    for length in range(len(cuts) - 1, 0, -1):
        for l in range(1, len(cuts) - length + 1):
            r = l + length - 1
            X = null([v for part in annih[l : r + 1] for v in part], n)
            spaces[l, r] = X
            old = spaces.get((l - 1, r), []) + spaces.get((l, r + 1), [])
            cols = old + X
            indices = echelon([list(v) for v in zip(*cols)], len(cols))[1]
            for i in indices:
                if i >= len(old):
                    answer.append([str(cuts[l - 1]), str(cuts[r]), list(map(str, cols[i]))])
    return answer


def solve_bands(g):
    n, c, states = bands(g)
    inv = [inverse(B) for L, B in states]
    legs, points = [], []
    exp_rk, wt = Q(1), Q()
    for k, t in enumerate(c):
        a, P = states[k]
        b, _ = states[k + 1]
        A = [[sum(x * y for x, y in zip(row, col)) for row in inv[k + 1]] for col in P]
        joint = sorted([a[x], b[y]] for x, y in matches(a, b, A))
        shifts = sorted(y - x for x, y in joint)
        if not any(shifts):
            continue
        points.append(t)
        legs.append(
            dict(
                at=str(t),
                joint=joint,
                pos=shifts,
                degree=sum(shifts),
                distance=sum(map(abs, shifts)),
                d2_squared=sum(x * x for x in shifts),
                pairing=sum(x * y for x, y in joint),
            )
        )
        wt -= t * sum(shifts)
        exp_rk *= t ** (-sum(shifts))
    eps = min((v / u - 1 for u, v in zip(points, points[1:])), default=Q(1))
    first = all(max(a) <= 1 for a, _ in states)
    return dict(
        legs=legs,
        epsilon=str(eps),
        exp_rk=str(exp_rk),
        wt=str(wt),
        order_one=first,
        bars=bars(states, inv, c, n) if first else None,
    )


def solve_linear(g):
    a, b, A, k, s = linear(g)
    pairs = list(matches(a, b, A))
    pos = sorted(b[y] - a[x] for x, y in pairs)
    if k is None:
        leaks = Counter(p for x, y in pairs for p in range(b[y] - s + 1, a[x] + 1))
        return dict(
            joint=sorted([a[x], b[y]] for x, y in pairs),
            pos=pos,
            max_shift=min(pos, default=None),
            preserves=not leaks,
            leaks=[list(x) for x in sorted(leaks.items())],
            shear_distance=2 * sum(leaks.values()),
        )
    atoms = sorted([k[x], a[x], b[y]] for x, y in pairs)
    hist = Counter(pos)
    stable = max(pos, default=-1) + 1
    dim, rows = len(a), []
    for r in range(stable + 1):
        rows.append([r, dim, hist[r]])
        dim -= 2 * hist[r]
    W = [
        [s, [sum(i < s <= t <= j for _, i, j in atoms) for t in range(s, max(a) + 1)]]
        for s in range(min(a, default=0) + 1, max(a, default=0) + 1)
    ]
    return dict(
        degree_pairs=atoms, pages=rows, stable_from=stable, stable_dimension=dim, block_8_7=W
    )


def realize(g):
    from itertools import permutations
    from model import legs

    n, types = legs(g)
    zero = (0,) * n
    # Collapse coordinate permutations, retaining a genuine labeled path.
    paths = {zero: [zero]}
    sizes = [1]
    for L in types:
        new = {}
        for path in paths.values():
            for perm in sorted(set(permutations(L))):
                v = tuple(x + y for x, y in zip(path[-1], perm))
                if min(v) >= 0:
                    new.setdefault(tuple(sorted(v)), path + [v])
        paths = new
        sizes.append(len(paths))
    if zero not in paths:
        return dict(realizable=False, reachable_counts=sizes)
    B = [list(map(str, v)) for v in eye(n)]
    goal = dict(
        kind="bands",
        n=n,
        cuts=g["cuts"],
        states=[dict(levels=list(v), basis=B) for v in paths[zero][1:-1]],
    )
    return dict(realizable=True, witness=goal, profile=solve_bands(goal))


def solve(g):
    result = {"legs": realize, "bands": solve_bands}.get(g["kind"], solve_linear)(g)
    return dict(format="re2-research/flag-profile-v1", goal_sha256=bind(g), result=result)


if __name__ == "__main__":
    print(canonical(solve(read(sys.argv[1]))))
