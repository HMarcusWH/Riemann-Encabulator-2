"""Recompute the finite arithmetic behind RE2 issue #84 with the standard library.

    python3 -IBS verification/check_projective.py
    python3 -IBS verification/check_projective.py --all

The first command checks F81. The second includes F64 and nine smaller fields.
Indices are zero-based, infinity is encoded by q, and coefficients are exact.
The extension argument uses the one-base-face lemma and fixed points of
projectivities. The checks below enumerate its finite premises, including the
actual block matchings. No extension field cutoff or solver output is used.
"""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from itertools import combinations, combinations_with_replacement, permutations
import json
from math import gcd
from pathlib import Path
import re
import sys


FIXTURES = Path(__file__).resolve().parents[1] / "qa/integration/beilinson-soule/projective"
SMALL = (11, 16, 17, 19, 23, 25, 27, 29, 31)
WITNESSES = [
    ({7: 2, 11: -2, 52: 3, 58: -1}, {78: 1, 79: -2, 210: -2, 516: -1, 541: -1}),
    ({29: 2, 33: -2, 46: 1, 52: 3}, {100: -1, 108: 2, 409: -1, 514: -2, 541: -1}),
]
Z = {3: 1, 11: -1, 13: -1, 31: 1, 34: 1, 36: -1, 41: 1, 52: 1}
FILL_Z = {69: 1, 70: -1, 137: -1, 157: -1, 216: 1}
Z64 = {3: 1, 8: -2, 13: 1, 22: -3, 30: -1}
FILL64 = {110: -1, 147: -1, 153: 1, 184: 1}


class Rejected(ValueError):
    """The supplied data or a computed proof premise failed verification."""


def require(ok, why):
    if not ok:
        raise Rejected(why)


def chart(q):
    """Construct the map sending any ordered triple to infinity, zero and one."""
    require(type(q) is int and q in (*SMALL, 64, 81), "unsupported field")
    # Constant term first. The tuple after p gives t^d in the polynomial basis.
    p, replacement = {
        16: (2, (1, 0, 0, 1)), 25: (5, (3, 0)), 27: (3, (2, 0, 1)),
        64: (2, (1, 1, 0, 0, 0, 0)), 81: (3, (1, 2, 0, 0)),
    }.get(q, (q, (0,)))
    d = len(replacement)
    require(p**d == q, "field size")
    powers = [p**k for k in range(d)]
    vectors = [tuple((a // b) % p for b in powers) for a in range(q)]

    def encode(v):
        return sum((x % p) * b for x, b in zip(v, powers))

    def multiply(a, b):
        # Horner evaluation reduces by the monic polynomial at every step.
        out = [0] * d
        for c in reversed(b):
            top = out[-1]
            out = [(x + top*y + c*z) % p
                   for x, y, z in zip([0] + out[:-1], replacement, a)]
        return encode(out)

    diff = [[encode(x-y for x, y in zip(a, b)) for b in vectors] for a in vectors]
    times = [[multiply(a, b) for b in vectors] for a in vectors]
    require(all(1 in row for row in times[1:]), "noninvertible nonzero field element")
    inv = [None] + [row.index(1) for row in times[1:]]

    def normalize(a, b, c, rest):
        # Send a to infinity, then translate and scale the affine chart.
        def affine(x):
            if a == q:
                return x
            return 0 if x == q else inv[diff[x][a]]
        base = affine(b)
        scale = times[inv[diff[affine(c)][base]]]
        return tuple(scale[diff[affine(x)][base]] for x in rest)

    return normalize


def parity(xs):
    return (-1)**sum(x > y for i, x in enumerate(xs) for y in xs[i+1:])


class Space:
    """Oriented k-subsets modulo projectivities with odd-stabilizer orbits removed."""

    def __init__(self, q, k, normalize):
        self.reps = []
        self.lookup = {}
        self.normalize = normalize
        orders = []
        for triple in permutations(range(k), 3):
            order = triple + tuple(i for i in range(k) if i not in triple)
            orders.append((order, parity(order)))
        for tail in combinations(range(2, q), k-3):
            if tail in self.lookup:
                continue
            rep = (q, 0, 1) + tail
            orbit = {}
            dead = False
            # Every relabelling is an ordered triple followed by some order
            # on its complement. Sorting that complement supplies its sign.
            for order, sign in orders:
                a, b, c, *rest = (rep[i] for i in order)
                image = normalize(a, b, c, rest)
                key = tuple(sorted(image))
                orientation = sign * parity(image)
                if key in orbit and orbit[key] != orientation:
                    dead = True
                orbit[key] = orientation
            require(tail == min(orbit), "orbit ordering")
            idx = len(self.reps)
            if not dead:
                require(orbit[tail] == 1, "orientation")
                self.reps.append(rep)
            for key, sign in orbit.items():
                require(key not in self.lookup, "duplicate orbit")
                self.lookup[key] = (None, 0) if dead else (idx, sign)

    def faces(self, rep):
        """Keep individual deletions, even those later cancelling in one row."""
        for i in range(len(rep)):
            a, b, c, *rest = rep[:i] + rep[i+1:]
            image = self.normalize(a, b, c, rest)
            row, sign = self.lookup[tuple(sorted(image))]
            if sign:
                yield i, row, sign * parity(image) * (-1)**i

    def matrix(self, higher):
        columns = []
        for rep in higher.reps:
            column = Counter()
            for _, i, v in self.faces(rep):
                column[i] += v
            columns.append({i: x for i, x in column.items() if x})
        return columns


def apply(columns, vector):
    out = Counter()
    for j, a in vector.items():
        require(type(j) is int and 0 <= j < len(columns), "column index")
        for i, x in columns[j].items():
            out[i] += a*x
    return {i: x for i, x in out.items() if x}


class Complex:
    """The two exact integer boundary matrices A = d5 and B = d6."""

    def __init__(self, q):
        self.q = q
        f = chart(q)
        self.p4, self.p5, self.p6 = [Space(q, k, f) for k in (4, 5, 6)]
        self.A = self.p4.matrix(self.p5)
        self.B = self.p5.matrix(self.p6)
        self.dims = tuple(len(p.reps) for p in (self.p4, self.p5, self.p6))
        require(all(not apply(self.A, col) for col in self.B), "boundary squared")

    def tails(self, chain, degree):
        reps = {5: self.p5, 6: self.p6}[degree].reps
        return {reps[i][3:]: x for i, x in chain.items()}

    def matrix(self, degree=6):
        """Export the rebuilt boundary in the sparse linear CLI format."""
        require(degree in (5, 6), "unsupported boundary")
        rows, cols = (self.dims[0], self.A) if degree == 5 else (self.dims[1], self.B)
        return dict(format="encabulator/sparse-matrix-v1", rows=rows, columns=len(cols),
                    entries=sorted([i, j, str(x)] for j, col in enumerate(cols) for i, x in col.items()))


def rank(columns, omit=()):
    """Exact rank over Q by integer cross products and content reduction."""
    pivots = {}
    for orig in columns:
        v = {i: x for i, x in orig.items() if i not in omit and x}
        while v:
            i = min(v)
            if i not in pivots:
                g = gcd(*v.values())
                pivots[i] = {j: x//g for j, x in v.items()}
                break
            u = pivots[i]
            v = {j: x for j in v.keys() | u.keys()
                 if (x := u[i]*v.get(j, 0) - v[i]*u.get(j, 0))}
    return len(pivots)


def signed_norm(w):
    return sum(map(abs, w.values()))


def cycles8(columns):
    """Enumerate all nonzero integral cycles of signed length <= 8 up to sign.

    Sort the signed letters of each reduced chain by basis index. Put its
    first four letters on the left and the remaining zero to four on the
    right. If the last left index is below the midpoint, the entire left
    half is in the first alphabet. Otherwise the entire right half is in
    the second. Only the smaller alphabet on each pass needs a lookup table.
    """
    n = len(columns)
    # Each row of a half-boundary is in [-4*m,4*m]. Equality of the full
    # additive codes therefore implies equality of the last digit modulo
    # 8*m+1, hence exact equality. Divide and repeat for the preceding rows.
    weights = [0] * n
    for i in sorted(set().union(*columns)):
        row = [v.get(i, 0) for v in columns]
        radix = 8*max(map(abs, row)) + 1
        weights = [radix*w + x for w, x in zip(weights, row)]
    # 2*i = +e_i, 2*i+1 = -e_i. Choose positive first sign on each half.
    values = [x for w in weights for x in (w, -w)]
    mid = 2*(n//2)

    def halves(lo, hi, left):
        for k in ((4,) if left else (1, 2, 3, 4)):
            for h in combinations_with_replacement(range(lo, hi), k):
                if h[0] % 2:
                    continue
                if k == 4:
                    a, b, c, d = h
                    if b == a+1 or c == (b ^ 1) or d == (c ^ 1):
                        continue
                    yield values[a] + values[b] + values[c] + values[d], h
                elif all((a ^ 1) != b for a, b in zip(h, h[1:])):
                    yield sum(values[i] for i in h), h

    out = set()

    def join(x, y, sign):
        if y and x[-1]//2 > y[0]//2:
            return
        z = Counter()
        for letter in x:
            z[letter//2] += -1 if letter % 2 else 1
        for letter in y:
            z[letter//2] += sign * (-1 if letter % 2 else 1)
        if sum(map(abs, z.values())) == len(x) + len(y):
            out.add(tuple(z.items()))

    for left in (True, False):
        group = defaultdict(list)
        for v, h in halves(0 if left else mid, mid if left else 2*n, left):
            group[abs(v)].append((v, h))
        for v, h in halves(0, 2*n, not left):
            if left and v == 0:
                join(h, (), 1)  # signed length <= 4
            if not left and h[-1] < mid:
                continue
            for u, f in group.get(abs(v), ()):
                x, y = (f, h) if left else (h, f)
                join(x, y, -1 if u == v else 1)
                if not v:  # Both relative signs are possible at boundary zero.
                    join(x, y, 1)
    return out


def _parse_vector(text):
    vector = {}
    last = -1
    for term in text.split(" "):
        match = re.fullmatch(r"(0|[1-9][0-9]*):(-?[1-9][0-9]*)", term)
        require(match, "expected index:nonzero-integer")
        i, x = map(int, match.groups())
        require(i > last, "unordered or duplicate index")
        vector[i] = x
        last = i
    return vector


def read_certificates(c, path, bound):
    """Check each primitive input and supplied integral filling independently."""
    certificates = {}
    for number, line in enumerate(Path(path).read_text(encoding="ascii").splitlines(), 1):
        try:
            require(line.count(" | ") == 1, "expected one cycle and one filling")
            w, f = map(_parse_vector, line.split(" | "))
            key = tuple(w.items())
            require(key[0][1] > 0 and gcd(*w.values()) == 1, "noncanonical primitive cycle")
            require(key not in certificates, "duplicate cycle")
            require(len(f) <= bound, "filling exceeds support bound")
            require(not apply(c.A, w) and apply(c.B, f) == w, "invalid filling")
            certificates[key] = f
        except Rejected as exc:
            raise Rejected(f"{Path(path).name} line {number}: {exc}") from exc
    return certificates


def exhaustive_upper(c, bound, directory=FIXTURES):
    certificates = read_certificates(c, Path(directory) / f"F{c.q}.txt", bound)
    cases = cycles8(c.A)
    lengths = Counter()
    for row in cases:
        w = dict(row)
        require(not apply(c.A, w) and 1 <= signed_norm(w) <= 8, "cycle enumeration")
        lengths[signed_norm(w)] += 1
    # Every nonprimitive cycle scales a primitive filling by an integer.
    primitive = {w for w in cases if gcd(*(x for _, x in w)) == 1}
    require(primitive == certificates.keys(), "incomplete or extraneous certificate coverage")
    if c.q == 81:
        # A shortening to four all-foreign terms requires <=4 coordinates.
        short = {k for k, f in certificates.items() if len(k) <= 4 and len(f) == 5}
        require(short == {tuple(sorted(w.items())) for w, _ in WITNESSES}, "short input list")
    return dict(by_length=[lengths[i] for i in range(1, 9)], cycles=len(cases), primitive=len(primitive),
                by_filling_size=[sum(len(u) == i for u in certificates.values()) for i in range(1, bound+1)])


def exclude_short(w, columns, limit, incidence_only=False):
    """Exclude spans of <= limit distinct columns, over Q.

    A row occurring just once among the target and chosen columns must occur
    again. If none remain, check exact span membership and try all unused
    columns. Incidence alone proves the result when no such node is reached.
    """
    supports = [set(d) for d in columns]
    require(all(len(t) <= 6 for t in supports), "column support bound")
    incident = defaultdict(list)
    for j, t in enumerate(supports):
        for i in t:
            incident[i].append(j)
    visits = [0] * (limit+1)

    def walk(path, seen, single, left):
        visits[len(path)] += 1
        if not single:
            require(not incidence_only, f"singleton-free family {path}")
            selected = [columns[j] for j in path]
            require(rank(selected+[w]) > rank(selected), f"shorter filling {path}")
            options = range(len(columns))
        else:
            options = incident[min(single)]
        if not left:
            return
        for j in options:
            if j in path:
                continue
            t = supports[j]
            rem = (single - t) | (t - seen)
            if len(rem) <= 6*(left-1):
                walk(path+(j,), seen | t, rem, left-1)

    walk((), set(w), set(w), limit)
    return visits


def _fixed_points(c, source, target):
    """For a matching of ordered four-blocks return its base fixed points.

    The unique projectivity carrying the first triple to the second has the
    fourth image prescribed exactly when the two normalized fourth points
    agree. A point is fixed when its two chart coordinates coincide.
    """
    norm = c.p4.normalize

    def coordinates(block):
        a, b, d, x = block
        chart_values = {a: c.q, b: 0, d: 1}
        rest = [y for y in range(c.q+1) if y not in chart_values]
        chart_values.update(zip(rest, norm(a, b, d, rest)))
        return chart_values[x], chart_values

    value, left = coordinates(source)
    image, right = coordinates(target)
    if value != image:
        return None
    return [x for x in left if left[x] == right[x]]


def marked_pairs(c, w):
    """Verify isolated surviving blocks and every possible base matching.

    A nonidentity base projectivity with one base fixed point has both fixed
    points over the base, counting multiplicity. Thus no matching here can
    fix the outside point of a putative foreign term.
    """
    faces = defaultdict(list)
    for i in w:
        for h, row, sign in c.p4.faces(c.p5.reps[i]):
            faces[row].append((i, sign, h))
    result = []
    for row, occurrences in faces.items():
        if len(occurrences) != 2:
            continue
        (i, a, h), (j, b, k) = occurrences
        if i != j or a != -b:
            continue
        pentad = c.p5.reps[i]
        source = pentad[:h] + pentad[h+1:]
        target = pentad[:k] + pentad[k+1:]
        fixed = []
        for order in permutations(range(4)):
            points = tuple(target[l] for l in order)
            roots = _fixed_points(c, source, points)
            if roots is not None:
                require(parity(order) == (-1)**(h+k+1), "matching orientation")
                require(1 <= len(roots) <= 2, "matching can fix an outside point")
                fixed.append(sorted(roots))
        require(fixed, "missing block matching")
        result.append(dict(pentad=i, label=c.p4.reps[row][-1], deletions=[h, k], fixed_points=fixed))
    require(result, "no isolated surviving pair")
    return sorted(result, key=lambda pair: (pair["pentad"], pair["label"]))


def _field(c, dims):
    ra, rb = rank(c.A), rank(c.B)
    require(c.dims == dims and (ra, rb) == (dims[0], dims[1]-dims[0]), "dimensions and ranks")
    return dict(q=c.q, dimensions=list(c.dims), ranks=[ra, rb])


def _witness(c, w, f, length, cost):
    require(signed_norm(w) == length and not apply(c.A, w), "witness cycle")
    require(len(f) == cost and all(f.values()) and apply(c.B, f) == w, "witness filling")


def verify81(directory=FIXTURES):
    c = Complex(81)
    report = _field(c, (13, 61, 542))
    _witness(c, Z, FILL_Z, 8, 5)
    # Any foreign boundary projects to zero or one coordinate. Including
    # every unit column overestimates the available projected fillings.
    augmented = c.B + [{i: 1} for i in range(len(c.A))]
    visits = exclude_short(Z, augmented, 4, incidence_only=True)
    require(visits == [1, 33, 883, 56, 0], "projected incidence search")

    # A base cycle on <=3 coordinates is zero or a multiple of column 541.
    # This leaves only four foreign terms, each with a distinct base face.
    require(c.B[541] == {52: -5, 60: 1}, "two-row relation")
    for indices in combinations(range(len(c.A)), 3):
        require(rank(c.A[j] for j in indices) == 3-int(52 in indices and 60 in indices),
                f"triple {indices}")
    marked = []
    for w, f in WITNESSES:
        _witness(c, w, f, 8, 5)
        exclude_short(w, c.B, 4)
        marked.append(marked_pairs(c, w))
    census = exhaustive_upper(c, 5, directory)
    require((census["cycles"], census["primitive"]) == (16646, 16631), "F81 census")
    return dict(report, census=census, projected_visits=visits, marked=marked, B8=5)


def verify64(directory=FIXTURES):
    c = Complex(64)
    report = _field(c, (11, 40, 241))
    require(all(rank(cols) == 3 for cols in combinations(c.A, 3)), "small cycle")
    _witness(c, Z64, FILL64, 8, 4)
    exclude_short(Z64, c.B, 3)
    census = exhaustive_upper(c, 4, directory)
    require((census["cycles"], census["primitive"]) == (5145, 5135), "F64 census")
    crossings = read_certificates(c, Path(directory) / "F64-crossings.txt", 5)
    require(len(crossings) == 12, "distinct F64 crossings")
    marked = []
    for key in crossings:
        w = dict(key)
        require(len(w) == 4 and signed_norm(w) == 10, "length ten")
        exclude_short(w, c.B, 4)
        marked.append(marked_pairs(c, w))
    return dict(report, census=census, marked=marked, B8=4, B10_lower_bound=5)


def small(q):
    """Prove every base cycle can be filled in at most its coordinate count."""
    require(q in SMALL, "expected one of the nine small fields")
    c = Complex(q)
    r = len(c.A) - rank(c.A)
    require(rank(c.B) == r, "base exactness")
    checked = 0
    for s in range(1, r):
        # The span of s independent columns contains the entire cycle space
        # on I precisely if its rank off I is s minus that space's dimension.
        pending = {}
        for indices in combinations(range(len(c.A)), s):
            d = s - rank(c.A[i] for i in indices)
            if d:
                pending[indices] = s-d
        checked += len(pending)
        for cols in combinations(c.B, s):
            if not pending:
                break
            if rank(cols) == s:
                for indices, target in list(pending.items()):
                    if rank(cols, indices) == target:
                        del pending[indices]
        require(not pending, f"unsettled subspace over F{q} at size {s}")
    return dict(q=q, cycle_dimension=r, nontrivial_subspaces=checked)


def verify_all(directory=FIXTURES):
    return [verify81(directory), verify64(directory), *(small(q) for q in SMALL)]


def main(argv):
    parser = ArgumentParser(description="Check projective filling certificates and extension premises.")
    parser.add_argument("--all", action="store_true", help="include F64 and nine small fields")
    args = parser.parse_args(argv)
    try:
        results = verify_all() if args.all else [verify81()]
    except (ValueError, OSError) as exc:
        print(json.dumps({"error": str(exc)}), file=sys.stderr)
        return 1
    print(json.dumps({"fields": results}, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
