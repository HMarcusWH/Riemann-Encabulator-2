"""Finite R5, R6 and R8 regressions. Run with python -IB finite_controls.py.

Sources at HMarcusWH/beilinson-soule-encabulator, PIN below, under roadmap/
SPLIT-OBSTRUCTION.md, w3torus.py, w3local.py, w3_unit.py and w3_finite.py.
All data are reconstructed locally. The finite C4 obstruction does not rule
out an unrestricted reduction. Its extension to all labels is external.
"""

import sys
from collections import Counter, defaultdict
from functools import reduce
from itertools import combinations, combinations_with_replacement, product
from math import gcd
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "verification"))
import check_relation_maps as maps
from check_linear import require, sha256

PIN = "e639d12716cb8626b615a9c94b430b1246593dbd"
FIXED = "E(t^2-2)+three_term+degree_one"
UNRESTRICTED = "KRS22"
CASES = ((1,), (2,), (3,), (4,), (2, 2), (5,), (6,), (8,), (2, 2, 2), (3, 3))
P = ()  # A separate vertex, never a pair.


class Group:
    """Residue tuples. A zero modulus means a free coordinate."""

    def __init__(self, orders):
        self.orders = orders
        self.zero = (0,) * len(orders)

    def norm(self, x):
        return tuple(v % m if m else v for v, m in zip(x, self.orders, strict=True))

    def add(self, *xs):
        return self.norm(map(sum, zip(*xs, strict=True)))

    def sub(self, a, b):
        return self.add(a, tuple(-v for v in b))

    def valid(self, q):
        g, u, v, w = q
        t = self.sub(self.add(v, w), g)
        return len({g, u, v}) == 3 and w != g and t not in (g, u)

    def derived(self, q):
        g, u, v, w = q
        return (
            self.sub(self.add(v, w), g),
            self.sub(self.add(u, g), v),
            self.sub(self.add(u, u), v),
            self.sub(self.add(u, w), g),
        )


def pair(x, y):
    return tuple(sorted((x, y)))


def directed(G, q):
    """The eleven directed rows on the local chart after the three-term relation."""
    g, u, v, w = q
    t, d, r, z = G.derived(q)
    col = Counter()
    for c, a, b, h, k in (
        (1, u, z, t, r),
        (1, g, z, u, w),
        (-1, d, z, w, r),
        (-1, g, z, d, t),
        (-1, d, t, g, z),
        (1, g, u, v, d),
        (1, u, d, g, r),
        (1, u, t, v, z),
        (-1, u, u, v, r),
        (1, d, t, u, w),
        (-1, g, t, v, w),
    ):
        x, y = pair(a, b), pair(h, k)
        require(G.add(*x) == G.add(*y), "unequal line labels")
        if x != y:
            col[x, y] += c
    return {e: c for e, c in col.items() if c}


def boundary(col):
    result = Counter()
    for (x, y), c in col.items():
        for h in x:
            for a in y:
                result[a, h] += c
            for b in x:
                result[b, h] -= c
    return {k: v for k, v in result.items() if v}


def counterexample(column=None):
    G = Group((0, 0))
    q = ((0, 0), (1, 0), (0, 1), (0, 1))
    require(G.valid(q), "inadmissible relation")
    actual = directed(G, q)
    if column is not None:
        require(column == actual, "changed directed coefficients")
    require(not boundary(actual), "nonzero boundary")

    def moment(j):
        total = 0
        for (x, y), c in actual.items():
            shift = sum(a[1] for a in x)
            for sign, row in ((1, y), (-1, x)):
                total += 2 * c * sign * sum((a[0] + shift) ** j for a in row)
        return total

    values = tuple(map(moment, range(5)))
    require(values == (0, 0, 0, 0, 48), "moment regression")
    return values


def inversion(order=6):
    """Odd projection of the equivariant augmentation columns e_i-e_0."""
    require(
        type(order) is int and 2 <= order <= 256 and order % 2 == 0,
        "even order required",
    )
    sign = [[(-i) % order, 1] for i in range(order)]
    reps = range(1, order // 2)
    s = {
        "rows": order,
        "columns": order,
        "entries": sorted(
            [[j, i, str(c)] for i in range(1, order) for j, c in ((i, 1), (0, -1))]
        ),
    }
    goal = {"relations": s, "targets": s, "rows": sign, "columns": sign, "parity": -1}
    p = {
        "rows": len(reps),
        "columns": order,
        "entries": sorted(
            [[i - 1, j, c] for i in reps for j, c in ((i, "1/2"), (order - i, "-1/2"))]
        ),
    }
    l = {
        "rows": order,
        "columns": len(reps),
        "entries": sorted(
            [[j, i - 1, c] for i in reps for j, c in ((i, "1"), (order - i, "-1"))]
        ),
    }
    return goal, {"projection": p, "section": l}


def symbol(x, y, z):
    return pair(x, y), z


def formal(G, q):
    """Rebuild the ten local terms, one split term and ten linear terms.

    The constant is zero on this chart. Only collapsed triangles are discarded.
    """
    g, u, v, w = q
    t, d, r, z = G.derived(q)
    x, y, h = pair(g, z), pair(d, t), pair(u, w)
    terms = [
        (1, P, pair(u, z), pair(t, r)),
        (1, P, x, h),
        (-1, P, pair(d, z), pair(w, r)),
        (1, x, y, P),
        (1, P, pair(g, u), pair(v, d)),
        (1, P, pair(u, d), pair(g, r)),
        (1, pair(u, t), P, pair(v, z)),
        (-1, P, pair(u, u), pair(v, r)),
        (1, y, P, h),
        (-1, pair(g, t), P, pair(v, w)),
        (-1, x, y, h),
    ]
    for c, a, b, k in (
        (1, z, u, r),
        (1, z, d, u),
        (-1, z, d, r),
        (1, t, g, u),
        (1, t, u, v),
        (-1, t, g, v),
        (1, z, t, w),
        (1, u, g, v),
        (1, d, u, r),
        (1, d, g, w),
    ):
        terms.append((c, pair(a, G.zero), pair(b, G.zero), pair(k, G.zero)))
    col = Counter()
    for c, a, b, k in terms:
        if len({a, b, k}) == 3:
            col[symbol(a, b, k)] += c
    return {k: v for k, v in col.items() if v}


def local(x, y):
    return -(1 + int(x[0] == x[1])) if x != y and y[0] == y[1] else 0


def degree_one(key):
    (x, y), z = key
    return all(any(not any(a) for a in v) for v in (x, y, z))


def functional(key):
    (x, y), z = key
    if len({x, y, z}) < 3 or degree_one(key):
        return 0
    if z == P:
        return -local(x, y) - local(y, x)
    if P in (x, y):
        return local(y if x == P else x, z)
    return 8 - 12 * int(z[0] == z[1])


def lines(G, labels):
    lines = defaultdict(list)
    for x in combinations_with_replacement(labels, 2):
        lines[G.add(*x)].append(x)
    return lines.values()


def document(labels, columns):
    idx = {k: i for i, k in enumerate(labels)}
    entries = sorted(
        [idx[k], j, str(c)]
        for j, col in enumerate(columns)
        for k, c in col.items()
        if c
    )
    return {"rows": len(labels), "columns": len(columns), "entries": entries}


def scope(family):
    require(family in (FIXED, UNRESTRICTED), "unknown family")
    return sha256({"source": PIN, "family": family, "target": "9/t^2", "field": "Q(t)"})


def integral_label(a, b):
    """Finite valuation calculation for a+b sqrt(2), sufficient for 9/t²."""
    norm = a * a - 2 * b * b
    require(norm != 0, "zero torus argument")

    def valuation(sign):
        x, y, n = a, b, 0
        while True:
            # Divide by 3 + sign * sqrt(2), of norm seven.
            u, v = 3 * x - 2 * sign * y, 3 * y - sign * x
            if u % 7 or v % 7:
                return n
            x, y, n = u // 7, v // 7, n + 1

    return valuation(1) - valuation(-1), int(norm < 0)


def fixed_centre(tuples=None, family=FIXED):
    """Pull C4 back to a finite set of admissible lifts in Z x C2."""
    require(scope(family) == scope(FIXED), "wrong allowed family for obstruction")
    G = Group((4,))
    labels = [(i,) for i in range(4)]
    cases = list(product(labels, repeat=4))
    if tuples is not None:
        require(sorted(tuples) == cases, "incomplete formal tuple coverage")
    # Independent normalized expansion in directed edge coordinates.
    values = {}
    for u, v, w in product(labels, repeat=3):
        q = (G.zero, u, v, w)
        t, d, _, z = G.derived(q)
        y = sum(c * local(*e) for e, c in directed(G, q).items())
        h = symbol(pair(G.zero, z), pair(d, t), pair(u, w))
        require(y == functional(h), "normalized split contribution")
        values[u, v, w] = y
    nonzero = {tuple(v[0] for v in k): y for k, y in values.items() if y}
    require(
        nonzero
        == {
            (1, 2, 1): -4,
            (1, 3, 3): 8,
            (2, 1, 2): -4,
            (2, 3, 2): -4,
            (3, 1, 1): 8,
            (3, 2, 3): -4,
        },
        "wrong normalized table",
    )
    # Enumerate every orientation on each line, including the degree-one line.
    vertices = [[P, *v] for v in lines(G, labels)] + [[pair(a, G.zero) for a in labels]]
    basis = []
    for line in vertices:
        for x, y, z in combinations(line, 3):
            orbit = [symbol(x, y, z), symbol(y, z, x), symbol(z, x, y)]
            require(sum(map(functional, orbit)) == 0, "three-term sum")
            basis.extend(orbit)
    index = {k: i for i, k in enumerate(basis)}
    # Reduction mod 4 is determined on the generator. Check all labels of
    # every expansion, including labels that coincide only after projection.
    Z = Group((0, 2))

    def phi(a):
        return ((a[0] + 2 * a[1]) % 4,)

    require(
        phi(Z.add((0, 1), (0, 1))) == G.zero and phi((0, 1)) == (2,), "C2 presentation"
    )

    def project(key):
        (x, y), z = key

        def image(p):
            return P if p == P else pair(*map(phi, p))

        return symbol(*map(image, (x, y, z)))

    columns = []
    for q in cases:
        col = formal(G, q)
        reduced = tuple(G.sub(a, q[0]) for a in q[1:])
        require(all(k in index for k in col), "missing formal symbol")
        require(
            sum(c * functional(k) for k, c in col.items() if P in (*k[0], k[1]))
            == values[reduced],
            "formal local value",
        )
        require(
            not sum(c * functional(k) for k, c in col.items()),
            "formal column obstructed",
        )
        lift = tuple(
            (a[0] + shift, 0) for a, shift in zip(q, (0, 16, 48, 112), strict=True)
        )
        require(Z.valid(lift) and tuple(map(phi, lift)) == q, "invalid lift")
        require(
            tuple(map(phi, Z.derived(lift))) == G.derived(q), "projection not additive"
        )
        source = formal(Z, lift)
        pushed = Counter()
        for key, c in source.items():
            k = project(key)
            if len({*k[0], k[1]}) == 3:
                pushed[k] += c
        require(
            {k: v for k, v in pushed.items() if v} == col, "projected expansion differs"
        )
        columns.append(source)
    # The fibres at infinity, zero and ±3 have these labels. A finite
    # t-value a maps to [sqrt(2)-a]. Infinity is the identity.
    theta = integral_label(0, 1)
    target = symbol(
        (Z.zero, Z.zero),
        (theta, theta),
        pair(integral_label(3, 1), integral_label(-3, 1)),
    )
    require(
        all(Z.add(*v) == Z.zero for v in (*target[0], target[1])),
        "witness not on one line",
    )
    require(
        project(target) == symbol(((0,), (0,)), ((2,), (2,)), ((1,), (3,))),
        "wrong witness",
    )
    # Include all three-term cancellations and degree-one columns upstairs.
    triangles = {
        tuple(sorted((*xy, z))) for col in [*columns, {target: 1}] for xy, z in col
    }
    for x, y, z in sorted(triangles):
        columns.append({symbol(x, y, z): 1, symbol(y, z, x): 1, symbol(z, x, y): 1})
    original = sorted({k for col in columns for k in col})
    columns.extend({k: 1} for k in original if degree_one(k))
    images = []
    for k in original:
        xy, z = project(k)
        terms = [] if len({*xy, z}) < 3 else [[index[xy, z], "1"]]
        images.append([repr(k), terms])
    goal = {
        "labels": list(map(repr, original)),
        "images": images,
        "dimension": len(basis),
        "relations": document(original, columns),
        "targets": document(original, [{target: 1}]),
    }
    proof = {"functional": list(map(str, map(functional, basis))), "pairing": ["8"]}
    result = maps.pullback(goal, proof)
    return {
        "scope": scope(family),
        "normalized": len(values),
        "formal": len(cases),
        "valid": sum(map(G.valid, cases)),
        "triangles": len(basis) // 3,
        "lifted_triangles": len(triangles),
        "pairing": int(result["pairing"][0]),
    }


def monomials():
    """The actual 22 arguments and constant as (weight, sign, power of f).

    f=3/t is transcendental, so powers of f are independent in Q[f,1/f].
    This is a specialization in Q(t), with t nonzero.
    """
    xs = (1, 0, 0)
    us = []
    for i, a in enumerate(xs):
        # 1 + x_i (x_{i-1}-1)
        p = Counter({0: 1})
        p[a + xs[i - 1]] += 1
        p[a] -= 1
        require([v for v in p.values() if v] == [1], "auxiliary not a unit monomial")
        us.append(next(k for k, v in p.items() if v))
    require(us == [0, 1, 0], "wrong auxiliaries")
    raw = []
    for i, a in enumerate(xs):
        b, c = xs[(i + 1) % 3], xs[i - 1]
        u, w = us[i], us[i - 1]
        raw.extend(
            (
                (1, 1, u),
                (1, 1, u - c - a),
                (1, 1, w - u - b),
                (-1, 1, u - c),
                (1, -1, w + a - u),
                (-1, 1, w - u - b - c),
                (1, 1, a),
            )
        )
    return raw + [(1, -1, sum(xs)), (-3, 1, 0)]


def unrestricted(family=UNRESTRICTED, terms=None):
    """Check the single KRS22 relation with arguments (3/t,1,1)."""
    require(scope(family) == scope(UNRESTRICTED), "wrong allowed family for reduction")
    raw = monomials()
    if terms is not None:
        require(terms == raw, "incorrect signed term ledger")
    collected = Counter()
    for c, sign, power in raw:
        # [x^{-1}]=[x], also for x=-f.
        collected[sign, abs(power)] += c
    row = {k: v for k, v in collected.items() if v}
    require(row == {(1, 1): 4, (-1, 1): 4, (1, 2): -1}, "wrong unrestricted reduction")
    return {
        "scope": scope(family),
        "target": "9/t^2",
        "reduced": {"3/t": 4, "-3/t": 4},
        "degree": 1,
    }


def cross_check_ledger():
    """Optional independent polynomial cross-check using the R7 adapter."""
    from fractions import Fraction

    goal = {
        "characteristic": 0,
        "evaluation": None,
        "arguments": [[[3], [0, 1]], [[1], [1]], [[1], [1]]],
    }
    ledger = maps.substitution_table(goal)
    for (weight, sign, power), term in zip(monomials(), ledger, strict=True):
        # Avoid inversion for the comparison: N/D = sign*(3/t)^power.
        n, d = (list(map(Fraction, term[k])) for k in ("numerator", "denominator"))
        left = [0] * max(power, 0) + [v * 3 ** max(-power, 0) for v in n]
        right = [0] * max(-power, 0) + [sign * v * 3 ** max(power, 0) for v in d]
        require(left == right and weight == term["weight"], "unrestricted term differs")
    return maps.substitution(goal, {"terms": ledger})


def exact_rank(columns, limit=None):
    """Fraction-free elimination over Q. A proven upper bound permits an early exit."""
    pivots = {}
    for col in columns:
        if len(pivots) == limit:
            break
        v = col.copy()
        while v:
            i = min(v)
            if i not in pivots:
                g = reduce(gcd, v.values())
                pivots[i] = {k: n // g for k, n in v.items()}
                break
            p = pivots[i]
            a, b = p[i], v[i]
            g = gcd(a, b)
            a, b = a // g, b // g
            v = {
                k: r
                for k in v.keys() | p.keys()
                if (r := a * v.get(k, 0) - b * p.get(k, 0))
            }
    return len(pivots)


def direct_ranks(orders):
    """Compare orbit counts to actual boundary kernels and all admissible relations."""
    require(orders in CASES, "outside the finite regression domain")
    G = Group(orders)
    labels = list(product(*(range(n) for n in orders)))
    edges = [
        (x, y)
        for line in lines(G, labels)
        for x, y in product(line, repeat=2)
        if x != y
    ]
    J = {e: boundary({e: 1}) for e in edges}
    dim = len(edges) - exact_rank(J.values())
    goal = {"orders": list(orders), "directions": []}
    orbit = maps.character_table(goal)
    require(
        dim == maps.characters(goal, orbit)["dimension"],
        "kernel and orbit dimensions differ",
    )
    cols = []
    ids = {edge: i for i, edge in enumerate(edges)}
    for q in product(labels, repeat=4):
        if G.valid(q):
            col = directed(G, q)
            require(not boundary(col), "admissible column has nonzero boundary")
            cols.append({ids[e]: c for e, c in col.items()})
    rank = exact_rank(cols, dim)
    require(dim - rank == int(orders == (3,)), "unexpected gap in admissible span")
    return len(edges), dim, len(cols), rank


def wedge():
    """Rebuild the triangle lift in w3_wedge.py and check the whole rational sum.

    Use the two span-two identities of w3_skew.py to remove all wide rows.
    The digest pins the actual rational coefficients, including the quarters.
    """
    from fractions import Fraction as Q
    from hashlib import sha256 as digest

    Z = Group((0, 0, 0, 0))
    B = Group((0, 0, 0))
    add, sub, o = B.add, B.sub, B.zero
    e, f, g = (1, 0, 0), (0, 1, 0), (0, 0, 1)
    weights = Counter()

    def put(c, i, levels, *tail):
        q = tuple((i + j, *a) for j, a in zip(levels, tail, strict=True))
        require(Z.valid(q), "inadmissible wedge column")
        require(
            all(0 <= a[0] <= 3 for a in (*q, *Z.derived(q))), "labels outside interval"
        )
        weights[q] += Q(c)

    def replay():
        col = Counter()
        for q, c in weights.items():
            if c:
                for k, v in directed(Z, q).items():
                    col[k] += c * v
        return {k: v for k, v in col.items() if v}

    for a, b in ((o, f), (f, e), (e, o)):
        for t, sign in ((g, 1), (o, -1)):
            put(sign, 0, (3, 1, 2, 3), a, a, sub(add(a, a), t), b)
        for t, sign in ((b, 1), (a, -1)):
            put(sign, 0, (3, 2, 3, 2), a, sub(add(a, t), g), sub(a, g), g)

    def square(c, i, a, b, l, direction):
        t = next(v for v in product((-1, 0, 1), repeat=3) if v not in (a, b))
        for x, y in ((a, b), (b, a)):
            put(-c, i, (0, 0, -direction, direction), x, y, l, sub(add(t, x), l))

    moments = Counter()
    for (x, y), c in replay().items():
        if y[1][0] - y[0][0] == 2:
            for i, *tail in x:
                a = tuple(tail)
                moments[i, a, sub(y[0][1:], a)] += c
    for (i, a, b), v in moments.items():
        if not v or o in (a, b):
            continue
        m, n = sub(b, a), sub(a, b)
        c = -v / 2
        put(c, i - 2, (1, 1, 0, 3), a, o, a, b)
        put(c, i - 2, (3, 1, 2, 3), b, a, a, m)
        put(-c, i - 2, (3, 1, 2, 3), m, o, m, b)
        put(-c, i - 2, (3, 1, 2, 3), b, a, add(a, b), m)
        put(-c, i - 2, (3, 2, 3, 2), m, b, b, sub(o, a))
        put(-c, i - 2, (3, 2, 3, 2), b, a, o, b)
        for sign, p, q, d in (
            (-1, m, o, n),
            (1, m, o, a),
            (-2, o, o, b),
            (-1, o, o, a),
            (1, o, n, b),
            (-1, b, sub(o, b), a),
            (2, b, b, n),
        ):
            if d != o:
                square(v * sign / 4, i, p, add(p, d), sub(p, q), -1)
    for (x, y), v in replay().items():
        if y[1][0] - y[0][0] == 2 and x[0] != x[1]:
            square(v / 2, x[0][0], x[0][1:], x[1][1:], y[0][1:], 1)
    result = replay()
    require(not boundary(result), "wedge boundary")
    altern = Counter()
    for (x, y), v in result.items():
        widths = [b[0] - a[0] for a, b in (x, y)]
        require(max(widths) <= 1, "remaining wide term")
        if min(widths):
            a, b = x[0][1:], x[1][1:]
            h = sub(y[0][1:], a)
            altern[x[0][0]] += v * sum(
                a[i] * (b[j] * h[k] - b[k] * h[j])
                for i, j, k in ((0, 1, 2), (1, 2, 0), (2, 0, 1))
            )
    require({i: v for i, v in altern.items() if v} == {2: 2}, "wrong wedge moment")
    pairs = sorted((q, str(c)) for q, c in weights.items() if c)
    require(
        digest(str(pairs).encode()).hexdigest()
        == "3bf57c78378ec906aae96d7c248c2a68c67fad6d4a57923c2b1519c005aed150",
        "wedge pin",
    )
    return len(pairs), len(result), max(c.denominator for c in weights.values())


if __name__ == "__main__":
    print(fixed_centre())
    print(unrestricted())
    print("moments", counterexample())
    print("wedge", wedge())
    for orders in CASES:
        print(orders, direct_ranks(orders), flush=True)
