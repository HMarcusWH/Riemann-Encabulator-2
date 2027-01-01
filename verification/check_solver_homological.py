"""Independent finite homological replay. Matrix inputs are lists of columns.

No producer, computer algebra library, or theorem supplied by the caller is
imported. Canonical decimal strings preserve the rational arithmetic.
"""

from contextvars import ContextVar
from fractions import Fraction as Q
from math import isqrt
from itertools import permutations, product, combinations
from collections import Counter
import json


# A dispatcher may reuse the module in concurrent or nested replays.
_BITS = ContextVar('homological_bits', default=65536)


def need(p, message="homological evidence rejected"):
    if not p:
        raise ValueError(message)


def same(a, b):
    need(json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True))


def keys(obj, fields):
    need(type(obj) is dict and set(obj) == set(fields.split()), "fields")


def arr(x):
    need(type(x) is list)
    return x


def index(k, maximum=1024, minimum=0):
    need(type(k) is int and minimum <= k <= maximum)
    return k


def degree(k):
    return index(k, 1024, -1024)


# Independent source pins. See the fresh kernel replay under solver/tests.
LEAN_SOURCES = {
    "KCoordinates": "6eb08112b9c61967885bada9554d500b8dad4ce0137755738f31637f62df7bc5",
    "FilteredTowers": "55e2413a16e164c9d1195e5ddca95a8178c21a7ebd00fa177d58a9ba314d7847",
}


def theorem(name):
    return dict(
        declaration="RE2." + name,
        source_sha256=LEAN_SOURCES[name.split(".")[0]],
        lean="4.37.1",
    )


def within_width(x, cap):
    return max(x.numerator.bit_length(), x.denominator.bit_length()) <= min(cap, _BITS.get())


def scalar(s, cap=96):
    # Bound lexical input separately from the negotiated component width.
    need(type(s) is str and 0 < len(s) <= cap + 2)
    x = Q(s)
    need(str(x) == s and within_width(x, cap), "noncanonical or oversized scalar")
    return x


def mat(cols, rows, width, cap=96):
    need(len(arr(cols)) == width and all(len(arr(c)) == rows for c in cols))
    return [[scalar(x, cap) for x in c] for c in cols]


def witness(cols, rows, width):
    return mat(cols, rows, width, 4096)


def dump(cols):
    return [[str(x) for x in c] for c in cols]


def unit(n, i):
    return [Q(i == j) for j in range(n)]


def eye(n):
    return [unit(n, i) for i in range(n)]


def dot(x, y):
    return sum((a * b for a, b in zip(x, y, strict=True)), Q())


def apply(A, x, n, prime=None):
    need(len(A) == len(x))
    if prime:
        out = [0] * n
        for c, k in zip(A, x):
            if k:
                for i, v in enumerate(c):
                    out[i] += v * k
        return [v % prime for v in out]
    return [dot([c[i] for c in A], x) for i in range(n)]


def mul(A, B, n, prime=None):
    return [apply(A, x, n, prime) for x in B]


def diff(x, y):
    return [a - b for a, b in zip(x, y, strict=True)]


def zero(A):
    return not any(any(col) for col in A)


def reduced(A, prime=None):
    """Gauss-Jordan on rows, retaining original pivot column indices."""
    rows = [list(row) for row in zip(*A, strict=True)]
    if prime:
        # All modular inputs are integral. Reduce before deciding which
        # columns pivot, including the augmented column of a lift.
        need(all(x.denominator == 1 for row in rows for x in row))
        rows = [[int(x) % prime for x in row] for row in rows]
    pivots = []
    for j in range(len(A)):
        k = len(pivots)
        candidate = next((i for i in range(k, len(rows)) if rows[i][j]), None)
        if candidate is None:
            continue
        pivots.append(j)
        rows[k], rows[candidate] = rows[candidate], rows[k]
        d = rows[k][j]
        if prime:
            inv = pow(d, -1, prime)
            rows[k] = [x * inv % prime for x in rows[k]]
        else:
            rows[k] = [x / d for x in rows[k]]
            need(all(within_width(x, 4096) for x in rows[k]), "pivot width")
        for i, row in enumerate(rows):
            if i != k and row[j]:
                if prime:
                    rows[i] = [(x - row[j] * y) % prime for x, y in zip(row, rows[k])]
                    continue
                rows[i] = diff(row, [x * row[j] for x in rows[k]])
                need(all(within_width(x, 8192) for x in rows[i]), "row width")
    return rows, pivots


def rank(A, prime=None):
    return len(reduced(A, prime)[1])


def image(A, prime=None):
    return [A[i] for i in reduced(A, prime)[1]]


def kernel(A, prime=None):
    rows, pivots = reduced(A, prime)
    out = []
    for j in range(len(A)):
        if j not in pivots:
            v = [int(i == j) for i in range(len(A))] if prime else unit(len(A), j)
            for i, k in enumerate(pivots):
                v[k] = -rows[i][j] % prime if prime else -rows[i][j]
            out.append(v)
    return out


def lift(A, y, prime=None):
    R, p = reduced(A + [y], prime)
    need(len(A) not in p)
    x = [0 if prime else Q()] * len(A)
    for i, k in enumerate(p):
        x[k] = R[i][-1]
    need(apply(A, x, len(y), prime) == ([v % prime for v in y] if prime else y))
    return x


def quotient(Z, B, prime=None):
    A = B + Z
    need(rank(A, prime) == rank(Z, prime))
    return [A[j] for j in reduced(A, prime)[1] if j >= len(B)]


def H(d, prime=None):
    return quotient(kernel(d, prime), d, prime)


def homogeneous(d, source, target, step):
    need(
        all(
            target[i] - source[j] == step
            for j, c in enumerate(d)
            for i, v in enumerate(c)
            if v
        )
    )


def page_prime(g):
    if g.get("ring", "Q") == "Q":
        need("prime" not in g)
        return None
    need(g["ring"] == "F_p")
    p = index(g.get("prime"), 65521, 2)
    need(p.bit_length() <= _BITS.get(), "prime width")
    need(all(p % k for k in range(2, isqrt(p) + 1)), "prime required")
    return p


def field_matrix(data, rows, width, prime):
    a = mat(data, rows, width)
    if not prime:
        return a
    need(all(x.denominator == 1 for c in a for x in c), "expected integer coefficients")
    return [[int(x) % prime for x in c] for c in a]


def complex_data(c, prime=None):
    keys(c, "degrees grading d")
    need(c["grading"] in ("chain", "cochain") and len(arr(c["degrees"])) <= (36 if prime else 24))
    degrees = [degree(x) * (-1 if c["grading"] == "chain" else 1) for x in c["degrees"]]
    n = len(degrees)
    d = field_matrix(c["d"], n, n, prime)
    homogeneous(d, degrees, degrees, 1)
    need(zero(mul(d, d, n, prime)))
    return degrees, d


def map_data(v, src, dst, prime=None):
    a, d = src
    b, e = dst
    f = field_matrix(v, len(b), len(a), prime)
    homogeneous(f, a, b, 0)
    need(mul(f, d, len(b), prime) == mul(e, f, len(b), prime))
    return f


def label(x, labels):
    (value,) = {i for q, i in zip(x, labels, strict=True) if q}
    return value


def smith(A, n, cert):
    """Replay transformations, never reproduce Smith elimination."""
    keys(cert, "u v u_inverse v_inverse diagonal")
    m = len(A)

    def transform(name, size):
        t = [list(row) for row in zip(*witness(cert[name], size, size))]
        inv = [list(row) for row in zip(*witness(cert[name + "_inverse"], size, size))]
        need(all(q.denominator == 1 for col in t + inv for q in col))
        need(mul(t, inv, size) == eye(size))
        return t, inv

    u, _ = transform("u", n)
    v, inv = transform("v", m)
    need(all(q.denominator == 1 for col in A for q in col))
    D = [scalar(x, 4096) for x in arr(cert["diagonal"])]
    need(len(D) <= min(n, m) and all(q.denominator == 1 and q > 0 for q in D))
    need(all(y % x == 0 for x, y in zip(D, D[1:])))
    need(
        mul(u, mul(A, v, n), n)
        == [[D[j] if j == i and j < len(D) else 0 for i in range(n)] for j in range(m)]
    )
    return dict(free=n - len(D), torsion=[str(d) for d in D if d != 1]), len(D), inv


def homology(g, p):
    a, d = complex_data(g["complex"])
    if g["ring"] == "Q":
        h = H(d)
        same(p, dict(cycles=dump(h), boundaries=dump(image(d))))
        return dict(dimension=len(h), degrees=[label(x, a) for x in h])
    need(g["ring"] == "Z")
    keys(p, "transforms")
    groups = []
    for k, item in zip(sorted(set(a)), arr(p["transforms"]), strict=True):
        keys(item, "outgoing boundaries_in_kernel")
        ix = [i for i, x in enumerate(a) if x == k]
        out = [d[i] for i in ix]
        inc = [[d[j][i] for i in ix] for j, x in enumerate(a) if x == k - 1]
        _, r, inv = smith(out, len(a), item["outgoing"])
        B = mul(inv, inc, len(ix))
        need(zero([x[:r] for x in B]))
        group, _, _ = smith(
            [x[r:] for x in B], len(ix) - r, item["boundaries_in_kernel"]
        )
        groups.append(dict(degree=k, group=group))
    return dict(groups=groups)


def chains(g, p):
    A = a, d = complex_data(g["source"])
    B = b, e = complex_data(g["target"])
    n, m = len(a), len(b)
    if g["kind"] == "chain.tensor":
        need(n * m <= 48)
        grades = [x + y for x in a for y in b]
        braid = [
            [j * n + i, (-1) ** ((x * y) % 2)]
            for i, x in enumerate(a)
            for j, y in enumerate(b)
        ]
        tensor = [
            [
                (d[i][r] if j == s else 0)
                + ((-1) ** (a[i] % 2) * e[j][s] if i == r else 0)
                for r in range(n)
                for s in range(m)
            ]
            for i in range(n)
            for j in range(m)
        ]
        same(p, dict(d=dump(tensor), braid=braid))
        return dict(degrees=grades)
    f = map_data(g["f"], A, B)
    if g["kind"] == "chain.cone":
        cone = [x + [Q()] * n for x in e] + [x + [-z for z in y] for x, y in zip(f, d)]
        h = H(cone)
        same(p, dict(degrees=b + [k - 1 for k in a], d=dump(cone), cycles=dump(h)))
        return dict(quasi_isomorphism=not h, dimension=len(h))
    need(n * m <= 144)
    rhs = [diff(x, y) for x, y in zip(f, map_data(g["g"], A, B))]

    def boundary(h):
        return [diff(x, [-q for q in y]) for x, y in zip(mul(e, h, m), mul(h, d, m))]

    if "h" in p:
        keys(p, "h")
        h = witness(p["h"], m, n)
        homogeneous(h, a, b, -1)
        need(boundary(h) == rhs)
        return dict(homotopic=True)
    keys(p, "separator")
    (dual,) = witness(p["separator"], n * m, 1)
    need(dot(dual, sum(rhs, [])) == 1)
    for i, x in enumerate(a):
        for j, y in enumerate(b):
            if x - y == 1:
                h = [[Q()] * m for _ in range(n)]
                h[i][j] = Q(1)
                need(dot(dual, sum(boundary(h), [])) == 0)
    return dict(homotopic=False)


def short(g, p):
    A = _, a = complex_data(g["left"])
    B = _, d = complex_data(g["middle"])
    C = _, c = complex_data(g["right"])
    i = map_data(g["inclusion"], A, B)
    j = map_data(g["projection"], B, C)
    n, m, r = len(a), len(d), len(c)
    need(n + r == m and zero(mul(j, i, r)) and rank(i) == n and rank(j) == r)
    u, v, w = H(a), H(d), H(c)
    l = [lift(j, y) for y in w]
    z = [lift(i, y) for y in mul(d, l, m)]
    delta = [lift(u + a, x)[: len(u)] for x in z]
    inc = [lift(v + d, x)[: len(v)] for x in mul(i, u, m)]
    proj = [lift(w + c, x)[: len(w)] for x in mul(j, v, r)]
    for f, h, sz in [(inc, proj, len(w)), (proj, delta, len(u)), (delta, inc, len(v))]:
        need(zero(mul(h, f, sz)) and rank(f) + rank(h) == len(h))
    same(
        p,
        dict(
            left=dump(u),
            middle=dump(v),
            right=dump(w),
            lifts=dump(l),
            preimages=dump(z),
            delta=dump(delta),
            inclusion=dump(inc),
            projection=dump(proj),
        ),
    )
    return dict(exact=True, connecting_rank=rank(delta))


def exact(g, p):
    if g["method"] == "parity_sequence":
        k = index(g["cutoff"], 32, 4)
        # Reconstruct the moment equations independently in positive coordinates.
        for start, count in [(0, k - 3), (1, k - 4)]:
            constraints = [
                [Q(j**r * (1 if j == 0 else 2)) for r in range(start, 8, 2)]
                for j in range(start, k + 1)
            ]
            need(len(kernel(constraints)) == count)
        shifts = [
            [Q(j + 5 if i == j + 1 else 0) for i in range(k - 3)] for j in range(k - 4)
        ]
        same(p, dict(shift=dump(shifts), center=dump([unit(k - 3, 0)])))
        return dict(exact=True, odd=k - 4, even=k - 3)
    if "left" in g:
        return short(g, p)
    a, n, m = [index(i, 64) for i in arr(g["shape"])]
    f = mat(g["incoming"], n, a)
    h = mat(g["outgoing"], m, n)
    need(zero(mul(h, f, m)))
    gap = n - rank(f) - rank(h)
    if g["method"] == "minor_pair":
        keys(p, "incoming outgoing")
        for name, A, rows in [("incoming", f, n), ("outgoing", h, m)]:
            cert = p[name]
            keys(cert, "rows columns prime")
            prime = index(cert["prime"], 2147483647)
            need(prime in (2147483647, 2147483629, 1000000007))
            I = [index(i, rows - 1) for i in arr(cert["rows"])]
            J = [index(j, len(A) - 1) for j in arr(cert["columns"])]
            need(len(I) == len(J) == rank(A))
            # Verify invertibility at the stated prime using modular row reduction.
            M = [
                [
                    int(A[j][i].numerator) * pow(A[j][i].denominator, -1, prime) % prime
                    for j in J
                ]
                for i in I
            ]
            for j in range(len(J)):
                pivot = next((k for k in range(j, len(J)) if M[k][j]), None)
                need(pivot is not None)
                M[j], M[pivot] = M[pivot], M[j]
                u = pow(M[j][j], -1, prime)
                for k in range(j + 1, len(J)):
                    M[k] = [(x - M[k][j] * u * y) % prime for x, y in zip(M[k], M[j])]
        need(gap == 0)
        return dict(exact=True)
    keys(p, "representatives dual")
    R = witness(p["representatives"], n, gap)
    D = witness(p["dual"], n, gap)
    need(zero(mul(h, R, m)) and all(dot(x, y) == 0 for x in D for y in f))
    need([[dot(x, y) for x in D] for y in R] == eye(gap))
    return dict(exact=gap == 0, gap=gap)


def algebra(g, p):
    if g["kind"] == "k.presentation":
        generators = arr(g["generators"])
        n = len(generators)
        named = "dimensions" in g
        m = (
            len(arr(g["exact"])) + len(arr(g["isomorphisms"]))
            if named
            else len(arr(g["relations"]))
        )
        need(
            n <= (32 if named else 128)
            and m <= 48
            and all(type(v) is str and 0 < len(v.encode()) <= 64 for v in generators)
        )
        need(len(set(generators)) == n)
        if named:
            keys(p, "relations splittings inverses smith")
            dims = [index(x, 24) for x in arr(g["dimensions"])]
            need(len(dims) == n)
            relations = []
            for e, h in zip(g["exact"], arr(p["splittings"]), strict=True):
                keys(e, "left middle right inclusion projection")
                a, t, z = [generators.index(e[k]) for k in ("left", "middle", "right")]
                algebra(
                    dict(
                        kind="k.field",
                        degree=0,
                        shape=[dims[a], dims[t], dims[z]],
                        inclusion=e["inclusion"],
                        projection=e["projection"],
                    ),
                    h,
                )
                relations.append(diff(diff(unit(n, t), unit(n, a)), unit(n, z)))
            for e, h in zip(g["isomorphisms"], arr(p["inverses"]), strict=True):
                keys(e, "from to matrix")
                a, t = [generators.index(e[k]) for k in ("from", "to")]
                size = dims[a]
                need(size == dims[t])
                need(
                    mul(mat(e["matrix"], size, size), witness(h, size, size), size)
                    == eye(size)
                )
                relations.append(diff(unit(n, a), unit(n, t)))
            same(p["relations"], dump(relations))
            return smith(relations, n, p["smith"])[0]
        relations = mat(g["relations"], n, m)
        if n <= 32:
            return smith(relations, n, p)[0]
        keys(p, "active_rows smith")
        active = [i for i, row in enumerate(zip(*relations, strict=True)) if any(row)]
        need(len(active) <= 32)
        same(p["active_rows"], active)
        reduced = [[column[i] for i in active] for column in relations]
        group, _, _ = smith(reduced, len(active), p["smith"])
        group["free"] += n - len(active)
        return group
    if g["kind"] == "k.field":
        if index(g["degree"], 1) == 0:
            a, n, c = [index(x, 24) for x in arr(g["shape"])]
            i = mat(g["inclusion"], n, a)
            j = mat(g["projection"], c, n)
            need(n == a + c and rank(i) == a and rank(j) == c and zero(mul(j, i, c)))
            keys(p, "section line_basis completion split")
            same(
                p["completion"],
                [
                    theorem("KCoordinates.coordinates_left"),
                    theorem("KCoordinates.coordinates_right"),
                ],
            )
            same(p["split"], theorem("KCoordinates.split_additive"))
            s = witness(p["section"], n, c)
            need(mul(j, s, c) == eye(c) and rank(i + s) == n)
            same(p["line_basis"], dump(i + s))
            return dict(degree=0, dimension=n, additive=True)
        n = len(arr(g["matrix"]))
        need(n <= 20)
        a = mat(g["matrix"], n, n)
        keys(p, "inverse transvections normal_form")
        same(p["normal_form"], theorem("KCoordinates.scalar_normal_forms"))
        reduced_rows = [list(x) for x in zip(*a)]
        need(len(arr(p["transvections"])) <= n * (n + 7))
        for step in p["transvections"]:
            i, j, q = arr(step)
            need(index(i, n - 1) != index(j, n - 1))
            coefficient = scalar(q, 4096)
            need(coefficient)
            reduced_rows[i] = [
                x + coefficient * y for x, y in zip(reduced_rows[i], reduced_rows[j])
            ]
            need(all(within_width(v, 4096) for v in reduced_rows[i]), "transvection width")
        need(mul(a, witness(p["inverse"], n, n), n) == eye(n))
        det = Q(1)
        for i in range(n):
            j = next(k for k in range(i, n) if a[k][i])
            if j != i:
                a[i], a[j] = a[j], a[i]
                det = -det
            det *= a[i][i]
            for k in range(i + 1, n):
                a[k] = diff(a[k], [x * a[k][i] / a[i][i] for x in a[i]])
        target = eye(n)
        if n:
            target[0][0] = det
        need(reduced_rows == target)
        return dict(degree=1, determinant=str(det))
    if g["kind"] == "k.comparison":
        w = index(g["weight"], 128)
        need(index(g["k_degree"]) == 2 * w - degree(g["motivic_degree"]))
        d = [index(v, 16) for v in arr(g["dimensions"])]
        need(2 <= len(d) <= 10 and len(arr(g["arrows"])) == len(d) - 1)
        maps = [mat(v, d[i + 1], d[i]) for i, v in enumerate(g["arrows"])]
        need(all(rank(x) == len(x) for x in maps))
        composites = []
        for i, n in enumerate(d):
            f = eye(n)
            for j in range(i, len(maps)):
                f = mul(maps[j], f, d[j + 1])
                composites.append(
                    {
                        "from": i,
                        "to": j + 1,
                        "map": dump(f),
                        "quotient_dimension": d[j + 1] - n,
                    }
                )
        keys(p, "composites flag_bases quotient_cuts exact_squares S_degree")
        bases = [witness(v, n, n) for v, n in zip(arr(p["flag_bases"]), d, strict=True)]
        need(all(rank(x) == len(x) for x in bases))
        for c in composites:
            i, j = c["from"], c["to"]
            need(mul(witness(c["map"], d[j], d[i]), bases[i], d[j]) == bases[j][: d[i]])
        same(p["composites"], composites)
        same(p["S_degree"], len(d))
        same(p["quotient_cuts"], [0] + d)
        count = 0
        for i, j, k in product(range(len(d) + 1), repeat=3):
            if i <= j <= k:
                x, y, z = ([0] + d)[i], ([0] + d)[j], ([0] + d)[k]
                need(set(range(x, y)) == set(range(x, z)) - set(range(y, z)))
                count += 1
        same(p["exact_squares"], count)
        return dict(
            nerve_degree=len(d) - 1, motivic_indices_match=True, comparison_proved=False
        )
    prime = index(g["prime"], 65521, 2)
    need(all(prime % x for x in range(2, int(prime**0.5) + 1)))

    def uv(q):
        need(q != 0)
        i = 0
        while q.numerator % prime == 0:
            q /= prime
            i += 1
        while q.denominator % prime == 0:
            q *= prime
            i -= 1
        return i, q.numerator * pow(q.denominator, -1, prime) % prime

    need(len(arr(g["symbols"])) <= 4096 and len(arr(g["steps"])) <= 4096)
    obs = Counter()
    tame = 1
    valuations = []
    for term in arr(g["symbols"]):
        m, a, c = arr(term)
        x, y = scalar(a), scalar(c)
        need(degree(m) != 0)
        obs[x, y] += m
        r, u = uv(x)
        s, v = uv(y)
        t = (-1) ** ((r * s) % 2) * pow(u, s, prime) * pow(v, -r, prime) % prime
        valuations.append([r, s, t])
        tame = tame * pow(t, m, prime) % prime
    for step in arr(g["steps"]):
        rule, m, a, *args = arr(step)
        x = scalar(a)
        need(x and degree(m) != 0)
        if rule == "steinberg":
            need(x != 1 and not args)
            obs[x, 1 - x] -= m
        else:
            need(rule in ("left", "right"))
            y, z = map(scalar, args)
            need(y and z)
            for v, weight in [(x, m), (y, m), (x * y, -m)]:
                obs[(v, z) if rule == "left" else (z, v)] += weight
    same(p, dict(valuations=valuations))
    need(any(obs.values()) == (tame != 1))
    return dict(zero=tame == 1, tame=tame)


def coupled(g, p):
    r = index(g["page"], 64, 1)

    def labels(data):
        need(len(arr(data)) <= 16)
        return [(degree(x), degree(y)) for x, y in map(arr, data)]

    D, E = labels(g["D"]), labels(g["E"])

    def arrow(k, A, B, u):
        f = mat(g[k], len(B), len(A))
        need(
            all(
                (a + u[0], b + u[1]) == B[i]
                for col, (a, b) in zip(f, A)
                for i, x in enumerate(col)
                if x
            )
        )
        return f

    i, j, k = (
        arrow("i", D, D, (-1, 1)),
        arrow("j", D, E, (r - 1, 1 - r)),
        arrow("k", E, D, (1, 0)),
    )

    def verify(i, j, k):
        for x, y, n in [(i, j, len(k)), (j, k, len(i)), (k, i, len(i))]:
            need(zero(mul(y, x, n)) and rank(x) + rank(y) == len(y))

    verify(i, j, k)
    d = mul(j, k, len(E))
    A, B = image(i), H(d)
    f = [lift(A, apply(i, x, len(D))) for x in A]
    h = [lift(B + d, apply(j, lift(i, x), len(E)))[: len(B)] for x in A]
    l = [lift(A, apply(k, y, len(D))) for y in B]
    verify(f, h, l)
    same(
        p,
        dict(
            d=dump(d),
            D=dump(A),
            E=dump(B),
            i=dump(f),
            j=dump(h),
            k=dump(l),
            next_d=dump(mul(h, l, len(B))),
        ),
    )
    return dict(page=r, d_rank=rank(d), next_dimension=len(B))


def filtered(g, p, return_page=False):
    prime = page_prime(g)
    scalar_type = int if prime else Q
    a, d = complex_data(g["complex"], prime)
    n = len(a)

    def levels(v):
        if type(v) is dict:
            keys(v, "increasing")
            return [-index(x, 16, -16) for x in arr(v["increasing"])]
        return [index(x, 16, -16) for x in arr(v)]

    F = levels(g["filtration"])
    need(
        n == len(F) <= (36 if prime else 12)
        and all(F[i] >= F[j] for j, c in enumerate(d) for i, x in enumerate(c) if x)
    )
    lo, hi = min(F, default=0), max(F, default=0)
    bound = hi - lo + 1

    def cycles(t, r):
        indices = [i for i, x in enumerate(F) if x >= t]
        restrictions = [[v for i, v in enumerate(d[j]) if F[i] < t + r] for j in indices]
        result = []
        for v in kernel(restrictions, prime):
            x = [scalar_type()] * n
            for i, value in zip(indices, v, strict=True):
                x[i] = value
            result.append(x)
        return result

    def page(r):
        all_reps = []
        positions = []
        denominators = []
        cells = {}
        for t in sorted(set(F)):
            B = cycles(t + 1, max(0, r - 1))
            if r:
                B += mul(d, cycles(t - r + 1, r - 1), n, prime)
            B = image(B, prime)
            Z = cycles(t, r)
            R = quotient(Z, B, prime)
            cells[t] = (R, B, len(all_reps))
            all_reps += R
            denominators += B
            positions.extend((t, label(x, a) - t) for x in R)

        def project(t, y):
            z = [scalar_type()] * len(all_reps)
            if t in cells:
                R, B, s = cells[t]
                z[s : s + len(R)] = lift(R + B, y, prime)[: len(R)]
            elif r:
                # The filtration has no jump here, so all cycles lie one step higher.
                need(all(F[i] > t for i, x in enumerate(y) if x))
            return z

        m = [project(t + r, apply(d, x, n, prime)) for x, (t, _) in zip(all_reps, positions)]
        need(zero(mul(m, m, len(m), prime)))
        return (
            dict(
                bidegrees=positions,
                lifts=dump(all_reps),
                denominators=dump(denominators),
                d=dump(m),
            ),
            all_reps,
            m,
            project,
        )

    if g["method"] == "filtered_lifts":
        r = index(g["page"], 64)
        first, _, m, project = page(r)
        second, y, _, project_next = page(r + 1)
        if return_page:
            return first, second, project, project_next
        h = H(m, prime)
        T = [
            lift(h + m, project(t, x), prime)[: len(h)]
            for x, (t, _) in zip(y, second["bidegrees"])
        ]
        need(rank(T, prime) == len(h) == len(y))
        need(
            sorted(label(c, first["bidegrees"]) for c in h)
            == sorted(second["bidegrees"])
        )
        inverse = [lift(T, e, prime) for e in eye(len(T))]
        need(mul(inverse, T, len(T), prime) == eye(len(T)))
        proof = dict(
            source=first,
            target=second,
            homology=dump(h),
            transition=dump(T),
            inverse=dump(inverse),
        )
        conclusion = dict(
            page=r, dimension=len(m), d_rank=rank(m, prime), next_dimension=len(h)
        )
        if "map" in g:
            other = g["target"]
            keys(other, "complex filtration")
            dest = complex_data(other["complex"], prime)
            dim = len(dest[0])
            f = map_data(g["map"], (a, d), dest, prime)
            Y, Z, pr, ps = filtered(
                dict(g, **other), None, True
            )
            need(
                all(
                    levels(other["filtration"])[i] >= F[j]
                    for j, col in enumerate(f)
                    for i, x in enumerate(col)
                    if x
                )
            )

            def induce(src, op):
                vectors = [[scalar_type(z) for z in col] for col in src["lifts"]]
                return [
                    op(t, apply(f, x, dim, prime))
                    for x, (t, _) in zip(vectors, src["bidegrees"])
                ]

            mr, ms = induce(first, pr), induce(second, ps)
            dy = [[scalar_type(x) for x in col] for col in Y["d"]]
            need(mul(dy, mr, len(dy), prime) == mul(mr, m, len(dy), prime))
            for (t, _), x, v in zip(second["bidegrees"], y, ms):
                w = apply([[scalar_type(z) for z in col] for col in Z["lifts"]], v, dim, prime)
                lift(dy, diff(apply(mr, project(t, x), len(dy), prime), pr(t, w)), prime)
            proof["comparison"] = dict(page=dump(mr), next=dump(ms))
            conclusion["map_rank"] = rank(mr, prime)
        same(p, proof)
        return conclusion
    stable, reps, m, _ = page(bound)
    h = H(d, prime)
    compare = [lift(h + d, x, prime)[: len(h)] for x in reps]
    need(zero(m) and rank(compare, prime) == len(h) == len(reps))
    for t in set(F):
        need(
            rank(cycles(t, bound) + d, prime) - rank(d, prime)
            == sum(s >= t for s, _ in stable["bidegrees"])
        )
    proof = dict(
        stable=stable,
        cohomology=dump(h),
        comparison=dump(compare),
        exhaustive_at=lo,
        zero_at=hi + 1,
        rule=theorem("FilteredTowers.shiftedStrong"),
    )
    if g["method"] == "bounded_filtration":
        same(p, proof)
        return dict(strong=True, target_dimension=len(h), stable_by=bound)
    step = index(g["step"], 4096)
    half = g["method"] == "boardman_half"
    need(a and step > max(a) - min(a) + 1 and (not half or lo >= 0))
    E1, _, _, project = page(1)
    tails = []
    for t in sorted(set(F)):
        x = cycles(t, hi + 1 - t)
        need(zero(mul(d, x, n)))
        reps = image([project(t, y) for y in x])
        tails.append(dict(level=t, from_page=hi + 1 - t, basis_in_E1=dump(reps)))
    extra_proof = {}
    extra_conclusion = {}
    obligations = ["theorem_7_1"] if half else ["W", "theorem_8_2"]
    if "compute_W" in g:
        need(not half and g["compute_W"] is True)
        # For t=s+r, boundaries are closed. Thus the intersection in
        # Boardman (8.7) is (dC intersect F^t) / (dF^s intersect F^t).
        # Project onto the rows below t to compute each intersection
        # directly, independently of the producer's cohomology ranks.
        def intersections(boundaries, first):
            dim = rank(boundaries)
            return [
                dim - rank([[x for x, level in zip(c, F) if level < t]
                            for c in boundaries])
                for t in range(first, hi + 1)
            ]

        global_dims = intersections(d, lo + 1)
        towers = []
        for s in range(lo + 1, hi + 1):
            local = intersections([c for c, level in zip(d, F) if level >= s], s)
            dims = diff(global_dims[s - lo - 1 :], local)
            need(all(x >= y for x, y in zip(dims, dims[1:] + [0])))
            towers.append(dict(level=s, zero_from=hi + 1 - s, dimensions=dims))
        extra_proof["whole_plane"] = dict(
            definition="Boardman (8.7)",
            kernel_zero_through=lo,
            source_zero_from=hi + 1,
            towers=towers,
            derived_limit=theorem("FilteredTowers.eventualDifference"),
        )
        extra_conclusion["W_zero"] = True
        obligations = ["theorem_8_2"]
    same(
        p,
        dict(
            block=proof,
            rule=theorem("FilteredTowers.translatedStrong"),
            block_degrees=[min(a), max(a)],
            index_set="N" if half else "Z",
            shift=[step, step],
            cohomology_tower=dict(
                target="H(C)",
                maps="inclusions",
                constant_through=lo,
                zero_from=hi + 1,
                limit=theorem("FilteredTowers.eventualZero"),
                derived_limit=theorem("FilteredTowers.eventualDifference"),
            ),
            cycle_tower=dict(
                E1=E1,
                maps="inclusions",
                constant_tails=tails,
                derived_limit=theorem("FilteredTowers.eventualDifference"),
            ),
            obligations=obligations,
            **extra_proof,
        ),
    )
    return dict(
        degreewise_finite=True,
        translated_strong=True,
        uniform_stable_by=bound,
        boardman_applied=False,
        conditional_to_colimit=True,
        RE_infty_zero=True,
        **extra_conclusion,
    )


def operad(g, p):
    degrees, d = complex_data(g["complex"])
    n = len(d)
    top = index(g["arity"], 4, 2)
    cap = index(g["degree"], 5-top)
    levels = [degree(i) for i in arr(g["filtration"])]
    need(1 <= n <= 4 and len(levels) == n)
    binary = g["ring"] == "F2"
    need(not binary or all(x.denominator == 1 for col in d for x in col))
    need(
        all(
            levels[i] >= levels[j]
            for j, c in enumerate(d)
            for i, x in enumerate(c)
            if x
        )
    )
    ops = iter(arr(g["operations"]))
    data = {}

    def tuples(a):
        for r in range(cap + 1):
            for t in product(permutations(range(a)), repeat=r + 1):
                if all(x != y for x, y in zip(t, t[1:])):
                    yield t

    def equal(x, y):
        need(all(not v or binary and v % 2 == 0 for v in diff(x, y)))

    def evaluate(t, x):
        if any(a == b for a, b in zip(t, t[1:])):
            return [Q()] * n
        key = tuple(tuple(t[0].index(i) for i in order) for order in t)
        arg = tuple(x[i] for i in t[0])
        parity = sum(
            degrees[x[i]] * degrees[x[j]] for i, j in combinations(t[0], 2) if i > j
        )
        return [v * (-1) ** (parity % 2) for v in data[key][arg]]

    cells = 1
    dc = cc = 0
    for a in range(2, top + 1):
        inputs = list(product(range(n), repeat=a))
        for t in tuples(a):
            if t[0] == tuple(range(a)):
                raw = next(ops)
                cols = (
                    mat(raw, n, len(inputs))
                    if arr(raw)
                    else [[Q()] * n for _ in inputs]
                )
                need(not binary or all(x in (0, 1) for c in cols for x in c))
                data[t] = dict(zip(inputs, cols))
        for t in tuples(a):
            cells += 1
            r = len(t) - 1
            for x in inputs:
                dc += 1
                y = evaluate(t, x)
                degree_y = sum(degrees[i] for i in x) - r
                level = sum(levels[i] for i in x)
                need(
                    all(
                        not v or (degree_y == degrees[i] and level <= levels[i])
                        for i, v in enumerate(y)
                    )
                )
                target = [Q()] * n
                if r:
                    for j in range(len(t)):
                        term = evaluate(t[:j] + t[j + 1 :], x)
                        target = [v + (-1) ** j * q for v, q in zip(target, term)]
                for i, k in enumerate(x):
                    sign = (-1) ** ((sum(degrees[y] for y in x[:i]) + r) % 2)
                    for j, w in enumerate(d[k]):
                        if w:
                            v = evaluate(t, x[:i] + (j,) + x[i + 1 :])
                            target = [c + sign * w * q for c, q in zip(target, v)]
                equal(apply(d, y, n), target)
    sentinel = object()
    need(next(ops, sentinel) is sentinel)
    for outer in range(2, top):
        for inner in range(2, top+2-outer):
            for t,u in product(tuples(outer),tuples(inner)):
                steps = len(t) + len(u) - 2
                if steps > cap:
                    continue
                for slot in range(outer):
                    shuffles = []
                    for first in combinations(range(steps), len(t) - 1):
                        sign = (-1) ** sum(x - i for i, x in enumerate(first))
                        seq = []
                        for j in range(steps + 1):
                            l = sum(i < j for i in first)
                            block = tuple(slot + r for r in u[j - l])
                            expanded = [block if i == slot else (i if i < slot else i + inner - 1,) for i in t[l]]
                            seq.append(tuple(y for chunk in expanded for y in chunk))
                        shuffles.append((sign, tuple(seq)))
                    for x in product(range(n), repeat=inner+outer-1):
                        cc += 1
                        h = evaluate(u, x[slot : slot + inner])
                        sign = (-1) ** (
                            (sum(degrees[j] for j in x[:slot]) * (len(u) - 1)) % 2
                        )
                        left = apply(
                            [
                                evaluate(t, x[:slot] + (j,) + x[slot + inner :])
                                for j in range(n)
                            ],
                            h,
                            n,
                        )
                        rhs = [Q()] * n
                        for s, v in shuffles:
                            rhs = [a + s * b for a, b in zip(rhs, evaluate(v, x))]
                        equal([v * sign for v in left], rhs)
    proof = dict(
        cells=cells,
        positive_arity_orbits=1 + len(data),
        differential_checks=dc,
        composition_checks=cc,
        unit="identity",
    )
    conclusion = dict(arity=top, degree=cap, checked=True, unrestricted=False)
    if "page" in g:
        need(not binary)
        page, _, project, _ = filtered(dict(g, method="filtered_lifts"), None, True)
        d = [[Q(x) for x in col] for col in page["d"]]
        reps = [[Q(x) for x in col] for col in page["lifts"]]
        bideg = page["bidegrees"]
        size = len(d)
        table = []
        for i, j in product(range(size), repeat=2):
            c = [Q()] * n
            for (s, t), out in data[((0, 1),)].items():
                c = [a + reps[i][s] * reps[j][t] * x for a, x in zip(c, out)]
            pos = tuple(x + y for x, y in zip(bideg[i], bideg[j]))
            value = project(pos[0], c)
            need(all(not x or u == pos for u, x in zip(bideg, value)))
            table.append(value)
        for i, j in product(range(size), repeat=2):
            left = apply(d, table[i * size + j], size)
            sign = (-1) ** (sum(bideg[i]) % 2)
            a = apply(table[j::size], d[i], size)
            b = apply(table[i * size : (i + 1) * size], d[j], size)
            need(left == [x + sign * y for x, y in zip(a, b)])
        proof["page_product"] = dict(page=page, binary=dump(table))
        conclusion["product_at"] = g["page"]
    same(p, proof)
    return conclusion


def check(goal, result, bits=65536, *, max_work=100_000, limit_error=ValueError):
    """Derive the conclusion from the submitted question and proof."""
    need(type(bits) is int and 1 <= bits <= 131072, "invalid coefficient width")
    token = _BITS.set(bits)
    try:
        g = goal
        keys(result, "route scope conclusion proof")
        p = result["proof"]
        method = g["method"]
        same(g["format"], "encabulator/solver-goal-v1")
        same(result["route"], method)
        if method in ("flag_joint", "filtered_page_ranks"):
            # Keep the pre-existing routes independently portable. Only a
            # finite flag or rank request needs this additional checker.
            from importlib.util import module_from_spec, spec_from_file_location
            from pathlib import Path
            path = Path(__file__).with_name("check_solver_shtuka.py")
            spec = spec_from_file_location("check_solver_shtuka", path)
            reviewer = module_from_spec(spec)
            spec.loader.exec_module(reviewer)
            return reviewer.check(g, result, bits, max_work, limit_error)
        scope = "finite_complex"
        entry = {
            "based_homology": ("chain.homology", "complex", homology),
            "cone_comparison": ("chain.cone", "source target f", chains),
            "homotopy_equations": ("chain.homotopy", "source target f g", chains),
            "koszul_tensor": ("chain.tensor", "source target", chains),
            "parity_sequence": ("chain.exact", "cutoff", exact),
            "minor_pair": (
                "chain.exact",
                (
                    "left middle right inclusion projection"
                    if "left" in g
                    else "shape incoming outgoing"
                ),
                exact,
            ),
            "gap_witness": ("chain.exact", "shape incoming outgoing", exact),
            "grothendieck_smith": (
                "k.presentation",
                (
                    "generators dimensions exact isomorphisms"
                    if "dimensions" in g
                    else "generators relations"
                ),
                algebra,
            ),
            "field_classes": (
                "k.field",
                (
                    "degree shape inclusion projection"
                    if g.get("degree") == 0
                    else "degree matrix"
                ),
                algebra,
            ),
            "symbol_derivation": ("k.milnor", "prime symbols steps", algebra),
            "higher_interface": (
                "k.comparison",
                "dimensions arrows weight motivic_degree k_degree",
                algebra,
            ),
            "bounded_barratt_eccles": (
                "operad.action",
                "complex filtration arity degree operations"
                + (" page" if "page" in g else ""),
                operad,
            ),
            "filtered_lifts": (
                "spectral.page",
                (
                    "complex filtration page map target"
                    if "map" in g
                    else "complex filtration page"
                ),
                filtered,
            ),
            "derived_couple": ("spectral.page", "page D E i j k", coupled),
            "bounded_filtration": (
                "convergence.strong",
                "complex filtration",
                filtered,
            ),
            "boardman_half": (
                "convergence.strong",
                "complex filtration step",
                filtered,
            ),
            "boardman_whole": (
                "convergence.strong",
                "complex filtration step" + (" compute_W" if "compute_W" in g else ""),
                filtered,
            ),
        }
        kind, required, verify = entry[method]
        need(g["kind"] == kind)
        if method in ("filtered_lifts", "bounded_filtration") and g["ring"] == "F_p":
            required += " prime"
        keys(g, "kind method format ring " + required)
        if method == "grothendieck_smith":
            need(g["ring"] == "Z")
        elif method == "bounded_barratt_eccles":
            need(g["ring"] in ("Q", "F2"))
        elif method in ("filtered_lifts", "bounded_filtration"):
            page_prime(g)
        elif method != "based_homology":
            need(g["ring"] == "Q")
        scope = {
            "k.presentation": "finite_presentation",
            "k.field": "field_coordinates",
            "k.milnor": "symbol_calculation",
            "k.comparison": "finite_diagram",
            "operad.action": "bounded_action",
        }.get(kind, scope)
        if method.startswith("boardman_"):
            scope = "tower_diagnostic"
        same(result["scope"], scope)
        same(result["conclusion"], dict(type=method, **verify(g, p)))
    except (
        TypeError,
        KeyError,
        IndexError,
        ArithmeticError,
        StopIteration,
        AttributeError,
    ) as error:
        raise ValueError("invalid homological evidence") from error
    finally:
        _BITS.reset(token)
