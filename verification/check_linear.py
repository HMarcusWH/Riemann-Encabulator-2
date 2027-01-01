"""Independent replay of encabulator/linear-certificate-v1 documents.

This checker shares no code with the Rust one: it reads the JSON forms with
the Python standard library and replays every identity with Fraction and
integer arithmetic. Use it as a library or from the command line:

    python3 -I verification/check_linear.py CERTIFICATE INPUT... [--old-columns FILE]
        [--representative FILE] [--charged-columns FILE]

Inputs follow the kind: MATRIX (rank, kernel, smith), MATRIX RHS (solve, affine_support with optional --charged-columns),
J S (gap), M S (exactness), S T (reduce: relations, then targets), BASIS (lll), MATRIX TARGET
(support, exclusion, affine_exclusion), MATRIX RHS OBJECTIVE (lp) or J S BLOCKS (block_quotient,
with an optional representative and charge list). It prints one JSON line and
exits 0 on acceptance, 1 on rejection, and 3 when a check exceeds its stated
replay limit and was not run (an exclusion over EXCLUSION_VISITS subsets).
"""
from fractions import Fraction
import hashlib
import json
import math
import re
import sys

MATRIX_FORMAT = "encabulator/sparse-matrix-v1"
CERTIFICATE_FORMAT = "encabulator/linear-certificate-v1"
_RATIONAL = re.compile(r"^(0|-?[1-9][0-9]*)(/[1-9][0-9]*)?$")


class Rejected(ValueError):
    pass


def require(ok, why):
    if not ok:
        raise Rejected(why)


def rational(value):
    if isinstance(value, bool):
        raise Rejected("values must be integers or reduced fractions")
    if isinstance(value, int):
        return Fraction(value)
    require(isinstance(value, str) and _RATIONAL.match(value), "values must be canonical rationals")
    q = Fraction(value)
    require(text(q) == value, "fractions must be reduced, with denominator above 1")
    return q


def text(q):
    return str(q.numerator) if q.denominator == 1 else f"{q.numerator}/{q.denominator}"


def index(value, bound=None):
    require(isinstance(value, int) and not isinstance(value, bool) and value >= 0, "indices are naturals")
    require(bound is None or value < bound, "index out of range")
    return value


class Matrix:
    def __init__(self, doc):
        require(isinstance(doc, dict), "a matrix is an object")
        require(doc.get("format", MATRIX_FORMAT) == MATRIX_FORMAT, "unsupported matrix format")
        self.rows, self.columns = index(doc["rows"]), index(doc["columns"])
        require(isinstance(doc.get("entries"), list), "entries must be a list")
        self.entries = []
        for e in doc["entries"]:
            require(isinstance(e, list) and len(e) == 3, "entries are [row, column, value]")
            i, j, v = index(e[0], self.rows), index(e[1], self.columns), rational(e[2])
            require(v != 0, "entries must be nonzero")
            self.entries.append((i, j, v))
        keys = [(i, j) for i, j, _ in self.entries]
        require(keys == sorted(set(keys)), "entries must be sorted and unique")
        self.by_row = [[] for _ in range(self.rows)]
        for i, j, v in self.entries:
            self.by_row[i].append((j, v))

    def canonical(self):
        body = ",".join(f'[{i},{j},"{text(v)}"]' for i, j, v in self.entries)
        return (f'{{"format":"{MATRIX_FORMAT}","rows":{self.rows},"columns":{self.columns},'
                f'"entries":[{body}]}}').encode()

    def digest(self):
        return hashlib.sha256(self.canonical()).hexdigest()

    def apply(self, x):
        return [sum((v * x[j] for j, v in row if x[j]), Fraction(0)) for row in self.by_row]

    def apply_left(self, y):
        out = [Fraction(0)] * self.columns
        for i, j, v in self.entries:
            if y[i]:
                out[j] += y[i] * v
        return out

    def select(self, columns):
        position = {c: k for k, c in enumerate(columns)}
        m = Matrix({"rows": self.rows, "columns": len(columns), "entries": []})
        m.entries = sorted((i, position[j], v) for i, j, v in self.entries if j in position)
        m.by_row = [[] for _ in range(m.rows)]
        for i, j, v in m.entries:
            m.by_row[i].append((j, v))
        return m


def canonical(value):
    return json.dumps(value, separators=(",", ":"), sort_keys=True, ensure_ascii=False).encode()


def sha256(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def sparse(vector, length):
    require(isinstance(vector, list), "sparse vectors are lists")
    out = [Fraction(0)] * length
    last = -1
    for e in vector:
        require(isinstance(e, list) and len(e) == 2, "sparse entries are [index, value]")
        i, v = index(e[0], length), rational(e[1])
        require(i > last and v != 0, "sparse entries must be increasing and nonzero")
        out[i], last = v, i
    return out


def sparse_text(vector):
    return [[i, text(v)] for i, v in enumerate(vector) if v]


def vector(doc, length):
    if isinstance(doc, list):
        require(len(doc) == length, "the vector has the wrong length")
        return [rational(v) for v in doc]
    require(isinstance(doc, dict) and index(doc["length"]) == length, "the vector has the wrong length")
    return sparse(doc["entries"], length)


def is_prime(n):
    if n < 2:
        return False
    for p in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37):
        if n % p == 0:
            return n == p
    d, s = n - 1, 0
    while d % 2 == 0:
        d, s = d // 2, s + 1
    for a in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37):
        x = pow(a, d, n)
        if x in (1, n - 1):
            continue
        for _ in range(s - 1):
            x = x * x % n
            if x == n - 1:
                break
        else:
            return False
    return True


def residue(q, p):
    require(q.denominator % p != 0, "the prime divides a denominator")
    return q.numerator * pow(q.denominator, -1, p) % p


def integer_rows(m):
    """Each row times the lcm of its denominators: rank and kernels are unchanged."""
    out = []
    for row in m.by_row:
        scale = 1
        for _, v in row:
            scale = scale * v.denominator // math.gcd(scale, v.denominator)
        out.append([(j, int(v * scale)) for j, v in row])
    return out


def determinant_mod(rows, minor_rows, minor_columns, p):
    """Determinant modulo p of the selected minor of integer or residue rows."""
    position = {c: k for k, c in enumerate(minor_columns)}
    a = [[0] * len(minor_columns) for _ in minor_rows]
    for r, i in enumerate(minor_rows):
        for j, v in rows[i]:
            if j in position:
                a[r][position[j]] = v % p
    det = 1
    n = len(a)
    for c in range(n):
        pivot = next((r for r in range(c, n) if a[r][c]), None)
        if pivot is None:
            return 0
        if pivot != c:
            a[c], a[pivot] = a[pivot], a[c]
            det = -det
        det = det * a[c][c] % p
        inverse = pow(a[c][c], -1, p)
        for r in range(c + 1, n):
            f = a[r][c] * inverse % p
            if f:
                a[r] = [(x - f * y) % p for x, y in zip(a[r], a[c], strict=True)]
    return det % p


def distinct(values, bound):
    return len(set(values)) == len(values) and all(index(v, bound) is not None for v in values)


def check_kernel(m, kernel, rank):
    n = m.columns
    free = kernel["free_columns"]
    require(len(free) == len(kernel["vectors"]) == n - rank and distinct(free, n),
            "the kernel basis has the wrong dimension")
    vectors = [sparse(v, n) for v in kernel["vectors"]]
    for k, z in enumerate(vectors):
        require(all(z[f] == (1 if k == l else 0) for l, f in enumerate(free)), "the kernel lacks the identity block")
        require(not any(m.apply(z)), "a kernel vector is not annihilated")
    return vectors


def _unit_incidence_minor(m, rows, columns):
    """Prove determinant ±1 by singleton cofactor expansion on a checked square minor.

    A singleton starts a component. Once its column is removed, each incident
    two-entry row becomes a singleton for its other column. Every newly reached
    column thus has a distinct pivot row and a unit pivot. Failure to reach all
    columns says nothing about the determinant, so keep the general fallback.
    """
    remaining = set(columns)
    edges = {}
    pending = []
    for i in rows:
        row = m.by_row[i]
        # Check the whole row. Even an unselected fraction can affect row scaling.
        if len(row) > 2 or any(v.denominator != 1 or abs(v.numerator) != 1 for _, v in row):
            return False
        inside = [j for j, _ in row if j in remaining]
        if not inside:
            return False
        if len(inside) == 1:
            pending.append(inside[0])
        else:
            a, b = inside
            edges.setdefault(a, []).append(b)
            edges.setdefault(b, []).append(a)
    while pending:
        j = pending.pop()
        if j in remaining:
            remaining.remove(j)
            pending.extend(edges.get(j, ()))
    return not remaining


def check_rank(m, c):
    r, minor = c["rank"], c["minor"]
    require(type(r) is int and len(minor["rows"]) == len(minor["columns"]) == r, "the minor must be rank by rank")
    require(distinct(minor["rows"], m.rows) and distinct(minor["columns"], m.columns), "minor indices invalid")
    require(isinstance(c["prime"], int) and c["prime"] < 1 << 63 and is_prime(c["prime"]), "the modulus is not prime")
    if not _unit_incidence_minor(m, minor["rows"], minor["columns"]):
        require(determinant_mod(integer_rows(m), minor["rows"], minor["columns"], c["prime"]) != 0,
                "the minor is singular")
    kernel = c.get("kernel")
    if kernel is None:
        require(r == min(m.rows, m.columns), "a kernel basis is required below full rank")
        return r, None
    return r, check_kernel(m, kernel, r)


RESIDUE = re.compile(r"[1-9][0-9]*")


def modular_residue(x, p):
    """The shared residue grammar: a canonical decimal string for a value in (0, p)."""
    require(isinstance(x, str) and RESIDUE.fullmatch(x) is not None, "residues are canonical decimal strings")
    value = int(x)
    require(value < p, "residues must lie in (0, p)")
    return value


def check_modular(m, c):
    p, r, minor = c["prime"], c["rank"], c["minor"]
    require(isinstance(p, int) and p < 1 << 63 and is_prime(p), "the modulus is not prime")
    require(type(r) is int and len(minor["rows"]) == len(minor["columns"]) == r and distinct(minor["rows"], m.rows)
            and distinct(minor["columns"], m.columns), "minor indices invalid")
    rows = [[(j, residue(v, p)) for j, v in row] for row in m.by_row]
    require(determinant_mod(rows, minor["rows"], minor["columns"], p) != 0, "the minor is singular mod p")
    free, n = c["free_columns"], m.columns
    require(len(free) == len(c["kernel"]) == n - r and distinct(free, n), "the kernel has the wrong dimension")
    for k, entries in enumerate(c["kernel"]):
        require(isinstance(entries, list), "kernel vectors are lists")
        z, last = [0] * n, -1
        for e in entries:
            require(isinstance(e, list) and len(e) == 2, "each entry is [index, residue]")
            i, x = index(e[0], n), modular_residue(e[1], p)
            require(i > last, "residue entries must have strictly increasing indices")
            z[i], last = x, i
        require(all(z[f] == (1 if k == l else 0) for l, f in enumerate(free)), "the kernel lacks the identity block")
        require(all(sum(v * z[j] for j, v in row) % p == 0 for row in rows), "a kernel vector fails mod p")
    return r


def dot(u, v):
    return sum((a * b for a, b in zip(u, v, strict=True) if a and b), Fraction(0))


def check_part(J, S, part, vanish=()):
    n = J.columns
    reps = [sparse(z, n) for z in part["representatives"]]
    funcs = [sparse(f, n) for f in part["functionals"]]
    require(len(reps) == len(funcs), "each representative needs one functional")
    for z in reps:
        require(not any(J.apply(z)), "a representative is not in the kernel of J")
    for f in funcs:
        require(not any(S.apply_left(f)), "a functional does not vanish on S")
        require(not any(dot(f, v) for v in vanish), "a new functional does not vanish on the old kernel")
    for i, f in enumerate(funcs):
        for k, z in enumerate(reps):
            require(dot(f, z) == (1 if i == k else 0), "the functionals are not dual to the representatives")
    return reps


def product_is_zero(J, S):
    """Decide J S = 0 exactly, row by row (issue #52, U5).

    For each row of J, the products J_ik S_k* are accumulated only for the k present in
    that row, using the row index of S, into a map keyed by output column. The row is
    tested once all its summands have arrived, then discarded. Work is the number of
    touched products; no dense column or result is allocated.
    """
    require(J.columns == S.rows, "S must have one row per column of J")
    for row in J.by_row:
        acc = {}
        for k, a in row:
            for j, b in S.by_row[k]:
                acc[j] = acc.get(j, 0) + a * b
        if any(acc.values()):
            return False
    return True


def product_is_zero_columns(J, S):
    """The earlier column-by-column loop, kept as an independent comparison in tests."""
    n = J.columns
    require(S.rows == n, "S must have one row per column of J")
    for col in range(S.columns):
        column = [Fraction(0)] * n
        for i, j, v in S.entries:
            if j == col:
                column[i] = v
        if any(J.apply(column)):
            return False
    return True


def check_gap(J, S, old, c):
    n = J.columns
    require(S.rows == n, "S must have one row per column of J")
    require(product_is_zero(J, S), "JS is not zero")
    rank_j, _ = check_rank(J, c["J"])
    rank_s, _ = check_rank(S, c["S"])
    gap = index(c["gap"])
    require(n - rank_j - rank_s == gap and gap >= 0, "the gap differs from dim ker J - rank S")
    require(len(c["total"]["representatives"]) == gap, "the total part has the wrong size")
    check_part(J, S, c["total"])
    split = c.get("split")
    if old is None:
        require(split is None, "the split does not match the request")
        return {"gap": gap}
    require(split is not None and split["old_columns"] == old, "the split does not match the request")
    require(old == sorted(set(old)) and all(index(x, n) is not None for x in old), "old columns invalid")
    rank_old, kernel = check_rank(J.select(old), split["old"])
    require(kernel is not None and len(kernel) == len(old) - rank_old, "the old kernel basis is incomplete")
    z_old = []
    for v in kernel:
        z = [Fraction(0)] * n
        for k, x in zip(old, v, strict=True):
            z[k] = x
        z_old.append(z)
    old_set = set(old)
    for z in check_part(J, S, split["inherited"]):
        require(all(x == 0 for i, x in enumerate(z) if i not in old_set), "an inherited representative uses a new column")
    check_part(J, S, split["new"], z_old)
    inherited, new = len(split["inherited"]["representatives"]), len(split["new"]["representatives"])
    require(inherited + new == gap, "the parts do not add up to the gap")
    return {"gap": gap, "inherited": inherited, "new": new}


def integers(rows):
    require(isinstance(rows, list) and all(isinstance(row, list) for row in rows), "expected integer rows")

    def integer(x):
        # Wide Smith transforms contain millions of canonical zero strings.
        if x == "0":
            return 0
        q = rational(x)
        require(q.denominator == 1, "expected integers")
        return q.numerator

    return [[integer(x) for x in row] for row in rows]


def multiply(a, b):
    # Accumulate whole rows for nonzero coefficients. In particular V V⁻¹
    # need not visit every triple of indices for a sparse Smith transform.
    width = len(b[0]) if b else 0
    require(all(len(row) == len(b) for row in a) and all(len(row) == width for row in b),
            "incompatible matrix dimensions")
    out = [[0] * width for _ in a]
    for result, row in zip(out, a):
        for x, source in zip(row, b):
            if x:
                for j, y in enumerate(source):
                    if y:
                        result[j] += x * y
    return out


def identity(n):
    return [[int(i == j) for j in range(n)] for i in range(n)]


def check_smith(m, c):
    require(all(v.denominator == 1 for _, _, v in m.entries), "Smith form needs an integer matrix")
    a = [[0] * m.columns for _ in range(m.rows)]
    for i, j, v in m.entries:
        a[i][j] = int(v)
    u, ui, v, vi = (integers(c[k]) for k in ("u", "u_inverse", "v", "v_inverse"))
    require(all(len(mat) == n and all(len(row) == n for row in mat)
                for mat, n in ((u, m.rows), (ui, m.rows), (v, m.columns), (vi, m.columns))),
            "Smith transforms must be square with the original dimensions")
    d = integers([c["invariants"]])[0]
    require(len(d) <= min(m.rows, m.columns), "too many Smith invariants")
    require(multiply(u, ui) == identity(m.rows) and multiply(v, vi) == identity(m.columns), "transforms are not inverse")
    product = multiply(multiply(u, a), v)
    want = [[d[i] if i == j and i < len(d) else 0 for j in range(m.columns)] for i in range(m.rows)]
    require(product == want, "U A V differs from D")
    require(all(x > 0 for x in d) and all(d[k + 1] % d[k] == 0 for k in range(len(d) - 1)), "invariants must divide")
    return {"rank": len(d)}


def gram_schmidt(b):
    star, norms, mu = [], [], [[Fraction(0)] * len(b) for _ in b]
    for i, row in enumerate(b):
        v = [Fraction(x) for x in row]
        for j in range(i):
            mu[i][j] = dot([Fraction(x) for x in row], star[j]) / norms[j]
            v = [x - mu[i][j] * y for x, y in zip(v, star[j])]
        norm = dot(v, v)
        require(norm != 0, "the basis is dependent")
        star.append(v)
        norms.append(norm)
    return mu, norms


def check_lll(basis, c):
    delta = rational(c["delta"])
    require(Fraction(1, 4) < delta < 1, "delta must lie in (1/4, 1)")
    u, reduced = integers(c["transform"]), integers(c["reduced"])
    k = len(basis)
    require(k and basis[0] and all(len(row) == len(basis[0]) for row in basis), "ragged or empty basis")
    require(len(u) == len(reduced) == k and all(len(r) == k for r in u), "wrong shapes")
    require(abs(determinant(u)) == 1, "the transform is not unimodular")
    require(multiply(u, basis) == reduced, "the reduced basis is not U B")
    mu, norms = gram_schmidt(reduced)
    for i in range(1, k):
        require(all(abs(mu[i][j]) <= Fraction(1, 2) for j in range(i)), "not size reduced")
        require(norms[i] >= (delta - mu[i][i - 1] ** 2) * norms[i - 1], "the Lovasz condition fails")
    return {"reduced": True}


def determinant(a):
    a = [[Fraction(x) for x in row] for row in a]
    n, det = len(a), Fraction(1)
    for c in range(n):
        p = next((r for r in range(c, n) if a[r][c]), None)
        if p is None:
            return 0
        if p != c:
            a[c], a[p] = a[p], a[c]
            det = -det
        det *= a[c][c]
        for r in range(c + 1, n):
            f = a[r][c] / a[c][c]
            a[r] = [x - f * y for x, y in zip(a[r], a[c])]
    return det


def supports(m):
    cols = [set() for _ in range(m.columns)]
    for i, j, _ in m.entries:
        cols[j].add(i)
    return cols


def single_row(cols, subset):
    """A row met by exactly one column of the subset, or None."""
    seen, repeated = set(), set()
    for j in subset:
        repeated |= seen & cols[j]
        seen |= cols[j]
    lonely = seen - repeated
    return min(lonely) if lonely else None


_END = object()  # private end marker: no record value, not even null, can equal it


def naturals(value, what):
    """A list of strict nonnegative integers. Booleans are refused even where 0 or 1 would fit."""
    require(isinstance(value, list), f"{what} must be a list")
    for x in value:
        require(type(x) is int and x >= 0, f"{what} must hold nonnegative integers")
    return value


def check_support(m, z, c):
    """Minimum support T of a vector v with D_T v = 0 and z.v != 0, and its exhaustion record.

    Every nonempty subset of live columns smaller than T with z nonzero on it is
    covered in enumeration order by a row met once (so a gain would survive in a
    smaller subset) or by y with y D_S = z_S (so z.v = 0 on its kernel). A
    "single" record must name that row as an in-range natural number, equal to
    the deterministic choice of single_row. A subset with no such row has no
    "single" proof: a missing row can never stand in for one.
    """
    require(isinstance(c, dict) and set(c) == {"support", "weights", "exhaustion", "counts"},
            "a support certificate has exactly support, weights, exhaustion and counts")
    cols = supports(m)
    require(isinstance(c["support"], list), "the support must be a list")
    support = [index(j, m.columns) for j in c["support"]]
    require(support == sorted(set(support)) and support, "invalid support")
    # A column without rows that meets z is a support of size one; otherwise every
    # minimal support uses only columns with rows, the live ones enumerated below.
    require(len(support) == 1 or all(cols[j] or not z[j] for j in range(m.columns)),
            "a column without rows meets the target")
    live = [j for j in range(m.columns) if cols[j]]
    weights = sparse(c["weights"], m.columns)
    require(all(weights[j] for j in support) and all(not weights[j] for j in range(m.columns) if j not in support),
            "the weights must be nonzero exactly on the support")
    require(not any(m.apply(weights)) and dot(z, weights) != 0, "the support vector fails D v = 0, z.v != 0")
    try:
        counts = _exhaust(m, z, c, cols, live, len(support))
    except Rejected as error:
        # The vector checked, so its support size remains a feasible upper bound.
        failure = Rejected(f"{error} (minimality is not proved; the vector itself checks, so "
                           f"{len(support)} is a feasible upper bound)")
        failure.upper_bound = len(support)
        raise failure from None
    return {"support": support, "size": len(support), "subsets_checked": sum(counts)}


def _exhaust(m, z, c, cols, live, size_of_support):
    """Replay the exclusion of every eligible subset smaller than the support. Returns the counts."""
    require(isinstance(c["exhaustion"], list), "the exhaustion record must be a list")
    records = iter(c["exhaustion"])
    counts = []
    for size in range(1, size_of_support):
        tested = 0
        for subset in eligible_subsets(live, z, size):
            tested += 1
            record = next(records, _END)
            require(record is not _END, "the exhaustion record ends early")
            require(isinstance(record, list) and len(record) == 2 and type(record[0]) is str,
                    "each exhaustion record is [tag, data]")
            tag, data = record
            if tag == "single":
                lonely = single_row(cols, subset)
                require(lonely is not None, "no row of this subset is met exactly once")
                require(index(data, m.rows) == lonely, "the named row is not met exactly once")
            elif tag == "span":
                y = sparse(data, m.rows)
                left = m.apply_left(y)
                require(all(left[j] == z[j] for j in subset), "y D_S differs from z_S")
            else:
                raise Rejected("unknown exhaustion record")
        counts.append(tested)
    require(next(records, _END) is _END, "unused exhaustion records")
    require(naturals(c["counts"], "counts") == counts, "the subset counts differ")
    return counts


EXCLUSION_FORMAT = "encabulator/support-exclusion-v1"
# Subset visits a default exclusion replay may make. The MCP producer stops at the same bound.
EXCLUSION_VISITS = 2_000_000


class Refused(Exception):
    """The check was not run because it exceeds a stated limit: neither accepted nor rejected."""


def eligible(live, quiet, size):
    """Subsets of `size` live columns meeting z: C(live, size) - C(quiet, size), quiet = live with z = 0."""
    from math import comb
    return comb(live, size) - comb(quiet, size)


def eligible_subsets(live, z, size):
    """Canonical lexicographic order without scanning combinations on which z vanishes.

    With one detecting column, as in affine homogenization, insertion of that
    same column into every sorted tuple preserves their order. More generally
    an all-quiet prefix can stop once there is no later detecting column.
    """
    from bisect import bisect_left
    from itertools import combinations
    if not 1 <= size <= len(live):
        return
    active = [i for i, j in enumerate(live) if z[j]]
    if not active:
        return
    if len(active) == 1:
        pos = active[0]
        j = live[pos]
        for subset in combinations(live[:pos] + live[pos+1:], size-1):
            slot = bisect_left(subset, j)
            yield subset[:slot] + (j,) + subset[slot:]
    elif len(active) == len(live):
        yield from combinations(live, size)
    elif size > 6 or 2 * len(active) >= len(live):
        # Legacy offline proofs can use levels above the bounded MCP depth.
        yield from (s for s in combinations(live, size) if any(z[j] for j in s))
    else:
        def walk(prefix, start, remaining, met):
            if remaining == 1:
                options = range(start, len(live)) if met else active[bisect_left(active, start):]
                for i in options:
                    yield prefix + (live[i],)
                return
            stop = len(live) - remaining + 1
            if not met:
                stop = min(stop, active[-1] + 1)
            for i in range(start, stop):
                j = live[i]
                yield from walk(prefix + (j,), i + 1, remaining - 1, met or bool(z[j]))
        yield from walk((), 0, size, False)


def check_exclusion(m, z, c, max_visits=EXCLUSION_VISITS):
    """No v with D v = 0 and z.v != 0 has support of size at most through_size (issue #52, U5).

    The checker derives the live columns (those with a row) and refuses a column without
    rows that meets z, which would be a support of size one. It regenerates every
    eligible subset of each size in the canonical U1 order: combinations of live columns,
    skipping those on which z vanishes. A subset with a row met exactly once is excluded
    by recomputation, since that row forces its coefficient to vanish and leaves a smaller
    case, and it takes no record. Every other subset needs the next span exception
    [ordinal, y], naming its zero-based ordinal among the eligible subsets of its size,
    with y D_T = z_T. Levels are contiguous from size one. Counts, ordinals and records
    must match exactly. Nothing is said about supports larger than through_size.
    """
    require(isinstance(c, dict) and set(c) == {"format", "through_size", "levels"},
            "an exclusion certificate has exactly format, through_size and levels")
    require(c["format"] == EXCLUSION_FORMAT, "unsupported exclusion format")
    through = c["through_size"]
    require(type(through) is int and through >= 0, "through_size must be a natural number")
    levels = c["levels"]
    require(isinstance(levels, list) and len(levels) == through,
            "the levels must run from size one through through_size")
    cols = supports(m)
    require(through == 0 or all(cols[j] or not z[j] for j in range(m.columns)),
            "a column without rows meets the target: that is a support of size one")
    live = [j for j in range(m.columns) if cols[j]]
    quiet = sum(1 for j in live if not z[j])
    counts = [eligible(len(live), quiet, k) for k in range(1, through + 1)]
    if sum(counts) > max_visits:
        raise Refused(f"the exclusion visits {sum(counts)} subsets, over this replay's limit of {max_visits}")
    entries = [[] for _ in range(m.columns)]
    for i, j, v in m.entries:
        entries[j].append((i, v))
    exceptions = []
    for k, level in enumerate(levels, 1):
        require(isinstance(level, dict) and set(level) == {"size", "eligible", "span_exceptions"},
                "a level has exactly size, eligible and span_exceptions")
        require(type(level["size"]) is int and level["size"] == k, "the levels must be contiguous from size one")
        require(type(level["eligible"]) is int and level["eligible"] == counts[k - 1],
                f"size {k} has {counts[k - 1]} eligible subsets")
        records = level["span_exceptions"]
        require(isinstance(records, list), "span_exceptions must be a list")
        ordinals = []
        for record in records:
            require(isinstance(record, list) and len(record) == 2 and type(record[0]) is int and record[0] >= 0,
                    "a span exception is [ordinal, y]")
            ordinals.append(record[0])
        require(all(a < b for a, b in zip(ordinals, ordinals[1:])), "span exception ordinals must strictly increase")
        require(not ordinals or ordinals[-1] < counts[k - 1], "a span exception ordinal is out of range")
        pending = iter(records)
        record = next(pending, _END)
        ordinal = 0
        for subset in eligible_subsets(live, z, k):
            if single_row(cols, subset) is not None:
                require(record is _END or record[0] != ordinal,
                        f"size {k} subset {ordinal} has a row met once and takes no span exception")
            else:
                require(record is not _END and record[0] == ordinal,
                        f"size {k} subset {ordinal} has no row met once and needs a span exception")
                y = sparse(record[1], m.rows)
                require(all(sum((y[i] * v for i, v in entries[j]), Fraction(0)) == z[j] for j in subset),
                        f"size {k} subset {ordinal}: y D_T differs from z_T")
                record = next(pending, _END)
            ordinal += 1
        require(ordinal == counts[k - 1], "the enumerated subsets differ from the combinatorial count")
        require(record is _END, f"size {k} has unused span exceptions")
        exceptions.append(len(records))
    return {"excluded_through": through, "eligible": counts, "span_exceptions": exceptions,
            "subsets_checked": sum(counts)}


def shaped(doc, rows, columns, what):
    """A sparse matrix whose declared shape is checked before any storage is allocated."""
    require(isinstance(doc, dict) and set(doc) <= {"format", "rows", "columns", "entries"},
            f"{what} is a sparse matrix")
    require(index(doc.get("rows")) == rows and index(doc.get("columns")) == columns,
            f"{what} must be {rows} x {columns}")
    require(isinstance(doc.get("entries"), list), f"{what} needs an entry list")
    return Matrix(doc)


def by_column(m):
    out = {}
    for i, j, v in m.entries:
        out.setdefault(j, []).append((i, v))
    return out


def check_reduction(S, T, c):
    """Batch reduction of the targets T by the relations S over Q (issue #52, R1).

    With g = len(I) and U = T[:, I], require Y S = 0 on every relation, Y U = I_g,
    and T = S X + U C with an empty remainder on every row. Then g equals
    rank [S T] - rank S, and a combination a of targets reduces exactly when
    C a = 0, with relation coefficients X a.
    """
    require(isinstance(c, dict) and {"I", "X", "C", "Y"} <= set(c) <= {"field", "I", "X", "C", "Y"},
            "a reduction has I, X, C and Y, and optionally field")
    require(c.get("field", "Q") == "Q", "reductions are certified over Q")
    m, s, t = S.rows, S.columns, T.columns
    require(T.rows == m, "S and T must have the same number of rows")
    require(isinstance(c["I"], list), "I must be a list")
    selected = [index(j, t) for j in c["I"]]
    require(len(set(selected)) == len(selected), "I repeats a target")
    g = len(selected)
    X, C, Y = shaped(c["X"], s, t, "X"), shaped(c["C"], g, t, "C"), shaped(c["Y"], g, m, "Y")
    position = {j: l for l, j in enumerate(selected)}
    t_rows = {}
    for i, j, v in T.entries:
        if j in position:
            t_rows.setdefault(i, []).append((position[j], v))
    for r, row in enumerate(Y.by_row):
        ys, yu = {}, {}
        for i, w in row:
            for k, v in S.by_row[i]:
                ys[k] = ys.get(k, 0) + w * v
            for l, v in t_rows.get(i, ()):
                yu[l] = yu.get(l, 0) + w * v
        bad = [k for k in sorted(ys) if ys[k]]
        require(not bad, f"Y S is nonzero at dual row {r}, relation {bad[0] if bad else ''}")
        for l in range(g):
            require(yu.get(l, 0) == (1 if l == r else 0),
                    f"Y U differs from the identity at dual row {r}, selected target {selected[l]}")
    s_cols, t_cols, x_cols, c_cols = by_column(S), by_column(T), by_column(X), by_column(C)
    reducible = []
    for j in range(t):
        rest = {}
        for k, a in x_cols.get(j, ()):
            for i, v in s_cols.get(k, ()):
                rest[i] = rest.get(i, 0) + a * v
        for l, a in c_cols.get(j, ()):
            for i, v in t_cols.get(selected[l], ()):
                rest[i] = rest.get(i, 0) + a * v
        for i, v in t_cols.get(j, ()):
            rest[i] = rest.get(i, 0) - v
        bad = [i for i in sorted(rest) if rest[i]]
        require(not bad, f"target {j}: S X + U C differs from T at row {bad[0] if bad else ''}")
        if j not in c_cols:
            reducible.append(j)
    return {"field": "Q", "residual_dimension": g, "representatives": selected, "reducible_targets": reducible}


def reduction_combination(c, a):
    """For a checked reduction body: X a when the combination a of targets reduces, else None."""
    t = index(c["C"]["columns"])
    require(isinstance(a, list) and len(a) == t, "one coefficient per target")
    a = [rational(v) if not isinstance(v, Fraction) else v for v in a]
    if any(Matrix(c["C"]).apply(a)):
        return None
    return Matrix(c["X"]).apply(a)


def check_lp(m, cost, b, c):
    """Standard form: minimize cost.x subject to A x = b, x >= 0.

    Certificates: optimal (primal, dual, value), infeasible (Farkas dual) or unbounded (a
    feasible point and an improving ray d >= 0 with A d = 0 and cost.d < 0).
    """
    if c["kind"] == "infeasible":
        exact_keys(c, ("kind", "dual"), "an infeasibility certificate")
        y = sparse(c["dual"], m.rows)
        require(all(v >= 0 for v in m.apply_left(y)) and dot(b, y) < 0, "the Farkas certificate fails")
        return {"status": "infeasible"}
    if c["kind"] == "unbounded":
        exact_keys(c, ("kind", "primal", "ray"), "an unboundedness certificate")
        # A feasible base point and a nonnegative kernel ray along which the cost strictly falls.
        x, d = sparse(c["primal"], m.columns), sparse(c["ray"], m.columns)
        require(m.apply(x) == b and all(v >= 0 for v in x), "the base point is infeasible")
        require(all(v >= 0 for v in d) and not any(m.apply(d)), "the ray leaves the feasible cone")
        require(dot(cost, d) < 0, "the ray does not improve the objective")
        return {"status": "unbounded"}
    require(c["kind"] == "optimal", "unknown LP certificate kind")
    exact_keys(c, ("kind", "primal", "dual", "value"), "an optimality certificate")
    x, y = sparse(c["primal"], m.columns), sparse(c["dual"], m.rows)
    require(m.apply(x) == b and all(v >= 0 for v in x), "the primal point is infeasible")
    require(all(r <= q for r, q in zip(m.apply_left(y), cost)), "the dual point is infeasible")
    value = dot(cost, x)
    require(value == dot(b, y) and rational(c["value"]) == value, "the primal and dual values differ")
    return {"status": "optimal", "value": text(value)}


PARTITION_FORMAT = "encabulator/block-partition-v1"
BLOCK_SCOPE = "original_slots_mod_supplied_moves"


def exact_keys(doc, keys, what):
    require(isinstance(doc, dict) and set(doc) == set(keys), f"{what} needs exactly the fields {', '.join(keys)}")
    return doc


class Partition:
    """An encabulator/block-partition-v1 document over n slots, checked before allocation."""

    def __init__(self, doc, n):
        exact_keys(doc, ("format", "count", "block_of", "weights"), "a block partition")
        require(doc["format"] == PARTITION_FORMAT, "unsupported block partition format")
        self.count = index(doc["count"])
        block_of, weights = doc["block_of"], doc["weights"]
        require(isinstance(block_of, list) and isinstance(weights, list), "block_of and weights are lists")
        require(len(block_of) == len(weights) == n, "the partition must cover every slot once")
        require(self.count <= n, "every block needs a slot")
        self.block_of = [index(k, self.count) for k in block_of]
        require(all(isinstance(w, str) for w in weights), "weights are rational strings")
        self.weights = [rational(w) for w in weights]
        require(all(self.weights), "weights must be nonzero")
        self.members = [[] for _ in range(self.count)]
        for i, k in enumerate(self.block_of):
            self.members[k].append(i)
        require(all(self.members), "every block id below count needs a slot")
        self.doc = {"format": PARTITION_FORMAT, "count": self.count, "block_of": self.block_of,
                    "weights": [text(w) for w in self.weights]}

    def totals(self, x):
        out = [Fraction(0)] * self.count
        for i, v in enumerate(x):
            if v:
                out[self.block_of[i]] += self.weights[i] * v
        return out


def charge_list(doc, n):
    """AF1's charge list: None charges every slot; [] charges none."""
    if doc is None:
        return list(range(n))
    require(isinstance(doc, list), "charged columns are a list of indices")
    charged = [index(c, n) for c in doc]
    require(all(a < b for a, b in zip(charged, charged[1:])), "charged columns must be strictly increasing")
    return charged


def check_class_minimum(P, charged, c, totals, totals_key, J):
    """One optimal representative of the class with these block totals."""
    n = len(P.block_of)
    require(sparse(c[totals_key], P.count) == totals, "the block totals differ")
    x = sparse(c["solution"], n)
    require(P.totals(x) == totals, "the solution does not have the block totals of the class")
    require(not any(J.apply(x)), "the solution is not a cycle")
    active = [k for k in range(P.count) if totals[k]]
    forced = [k for k in active if all(i in charged for i in P.members[k])]
    require(naturals(c["active_blocks"], "active blocks") == active
            and naturals(c["forced_charged_blocks"], "forced blocks") == forced,
            "the active or forced charged blocks are wrong")
    for key in ("support", "charged_support", "objective", "lower_bound"):
        index(c[key])
    support = sum(1 for v in x if v)
    charged_support = sum(1 for i, v in enumerate(x) if v and i in charged)
    require(c["support"] == support and c["charged_support"] == charged_support,
            "the support counts differ from the solution")
    require(c["objective"] == charged_support and c["lower_bound"] == len(forced),
            "the objective or lower bound is miscounted")
    require(c["objective"] == c["lower_bound"], "the objective does not attain the lower bound")
    return x, support


def check_block_quotient(J, S, P, v, charged, c):
    """Replay a block quotient: J = W B, B S = 0, J S = 0, span S = ker B, rank W and the class minima."""
    minimum_keys = ("active_blocks", "forced_charged_blocks", "solution", "support", "charged_support",
                    "objective", "lower_bound")
    exact_keys(c, ("version", "section_indices", "W_sha256", "span_proof", "W_rank_proof", "quotient",
                   "fixed_class", "nonzero_class"), "a block-quotient certificate")
    require(type(c["version"]) is int and c["version"] == 1, "unsupported block-quotient version")
    n, b, charged = J.columns, P.count, set(charged)
    require(S.rows == n, "S needs one row per column of J")
    section = c["section_indices"]
    require(len(naturals(section, "section indices")) == b
            and all(P.block_of[index(i, n)] == k for k, i in enumerate(section)),
            "each section index must be a slot of its block")
    require(section == [members[0] for members in P.members], "the section must use the first slot of each block")
    columns = by_column(J)
    w_entries = sorted((r, k, x / P.weights[i]) for k, i in enumerate(section) for r, x in columns.get(i, []))
    W = Matrix({"rows": J.rows, "columns": b, "entries": [[r, k, text(x)] for r, k, x in w_entries]})
    require(c["W_sha256"] == W.digest(), "W_sha256 differs from W = J E")
    w_columns = by_column(W)
    for i in range(n):
        k = P.block_of[i]
        require(sorted(columns.get(i, [])) == sorted((r, x * P.weights[i]) for r, x in w_columns.get(k, [])),
                f"column {i} of J is not its weight times column {k} of W")
    for move, entries in by_column(S).items():
        total = [Fraction(0)] * b
        for i, x in entries:
            total[P.block_of[i]] += P.weights[i] * x
        require(not any(total), f"move {move} has a nonzero block total")
    require(product_is_zero(J, S), "J S is not zero")
    span = c["span_proof"]
    require(isinstance(span, dict) and span.get("kind") in ("rank", "all_differences"),
            "the span proof is rank or all_differences")
    if span["kind"] == "rank":
        exact_keys(span, ("kind", "rank"), "a rank span proof")
        rank_s = check_rank(S, span["rank"])[0]
    else:
        exact_keys(span, ("kind", "coefficients"), "a difference span proof")
        anchors = set(section)
        others = [i for i in range(n) if i not in anchors]
        require(isinstance(span["coefficients"], list) and len(span["coefficients"]) == len(others),
                "one difference is needed for every non-section slot")
        for z, i in zip(span["coefficients"], others):
            want = [Fraction(0)] * n
            sigma = section[P.block_of[i]]
            want[i], want[sigma] = Fraction(1), -P.weights[i] / P.weights[sigma]
            require(S.apply(sparse(z, S.columns)) == want, f"the moves do not give the difference at slot {i}")
        rank_s = n - b
    require(rank_s == n - b, f"the moves have rank {rank_s}, so they do not span the {n - b} block differences")
    require(isinstance(c["W_rank_proof"], dict), "the rank proof of W is an object")
    require(b == 0 or c["W_rank_proof"].get("kernel") is not None, "the rank of W needs its complete kernel basis")
    rank_w, kernel = check_rank(W, c["W_rank_proof"])
    gap = b - rank_w
    quotient = exact_keys(c["quotient"], ("gap", "representatives", "functionals"), "the quotient")
    require(index(quotient["gap"]) == gap == len(kernel or []) == len(quotient["representatives"]),
            "the quotient needs one representative per kernel vector of W")
    check_part(J, S, quotient)
    fixed = c["fixed_class"]
    if v is None:
        require(fixed is None, "a fixed class was claimed without a representative")
        fixed_summary = {"status": "not_requested"}
    else:
        require(fixed is not None, "the fixed class of the representative is missing")
        require(not any(J.apply(v)), "the representative is not a cycle")
        exact_keys(fixed, minimum_keys + ("totals", "move_coefficients", "is_zero_class"), "the fixed class")
        totals = P.totals(v)
        x, support = check_class_minimum(P, charged, fixed, totals, "totals", J)
        zero = not any(totals)
        require(fixed["is_zero_class"] is zero, "the zero-class flag is wrong")
        require(not zero or not any(x), "a zero class needs the zero representative")
        z = sparse(fixed["move_coefficients"], S.columns)
        require(S.apply(z) == [a - y for a, y in zip(v, x)], "S z differs from v - x")
        fixed_summary = {"status": "optimal", "objective": fixed["objective"], "support": support,
                         "is_zero_class": zero}
    nonzero = c["nonzero_class"]
    require(isinstance(nonzero, dict), "the nonzero class is an object")
    status = nonzero.get("status")
    if status == "no_nonzero_class":
        exact_keys(nonzero, ("status",), "the nonzero class")
        require(gap == 0, "a nonzero class exists when the gap is positive")
        nonzero_summary = {"status": status}
    elif status == "open":
        exact_keys(nonzero, ("status", "reason"), "the nonzero class")
        require(gap >= 1 and isinstance(nonzero["reason"], str), "an open nonzero class needs a positive gap")
        nonzero_summary = {"status": status}
    else:
        require(status == "optimal" and gap == 1, "the nonzero-class status does not match the quotient dimension")
        exact_keys(nonzero, minimum_keys + ("status", "kernel_vector"), "the nonzero class")
        u = sparse(nonzero["kernel_vector"], b)
        require(any(u) and not any(W.apply(u)), "the nonzero class needs a nonzero kernel vector of W")
        _, support = check_class_minimum(P, charged, nonzero, u, "kernel_vector", J)
        nonzero_summary = {"status": status, "objective": nonzero["objective"], "support": support}
    return {"field": "Q", "scope": BLOCK_SCOPE, "rank_J": rank_w, "rank_S": rank_s, "blocks": b,
            "rank_W": rank_w, "gap": gap, "fixed_class": fixed_summary, "nonzero_class": nonzero_summary}


def check_exactness(m, s, body):
    """Two sparse minor lower bounds meet at the dimension of the middle space."""
    require(set(body) == {"M", "S", "r"}, "wrong exactness fields")
    r = index(body["r"], m.columns + 1)
    require(product_is_zero(m, s), "nonzero composite")
    for a, record, size in ((m, body["M"], r), (s, body["S"], m.columns - r)):
        require(set(record) == {"rows", "columns", "prime"}, "minor fields")
        p = index(record["prime"], 1 << 63)
        require(is_prime(p), "bad prime")
        rows, cols = record["rows"], record["columns"]
        for ids, bound in ((rows, a.rows), (cols, a.columns)):
            require(isinstance(ids, list) and len(ids) == size and
                    len({index(i, bound) for i in ids}) == size, "bad minor indices")
        # Work only in selected columns and eliminate from sparse rows.
        selected, basis, fill, work = set(cols), {}, 0, 0
        for i in rows:
            v = {j: t for j, q in a.by_row[i] if j in selected and (t := residue(q, p))}
            while v:
                k = max(v)
                c = v.pop(k)
                if k not in basis:
                    inv = pow(c, -1, p)
                    fill += len(v) + 1
                    if fill > 4_000_000:
                        raise Refused("minor fill limit")
                    basis[k] = {j: n * inv % p for j, n in v.items()}
                    break
                work += len(basis[k]) + 1
                if work > 100_000_000:
                    raise Refused("minor replay work limit")
                for j, n in basis[k].items():
                    t = (v.get(j, 0) - c*n) % p
                    if t:
                        v[j] = t
                    else:
                        v.pop(j, None)
            else:
                raise Rejected("singular minor")
    return {"field": "Q", "rank_M": r, "rank_S": m.columns - r, "gap": 0}


def affine_window(matrix, rhs, charged_columns, reduction):
    """Build the homogenized support problem after checked free-column removal."""
    m = Matrix(matrix)
    b = vector(rhs, m.rows)
    charges = charge_list(charged_columns, m.columns)
    n = len(charges)
    free = sorted(set(range(m.columns)) - set(charges))
    if free:
        t = m.select(charges)
        entries = [[i, j, text(v)] for i, j, v in t.entries] + [[i, n, v] for i, v in sparse_text(b)]
        targets = Matrix({"rows": m.rows, "columns": n + 1, "entries": sorted(entries)})
        check_reduction(m.select(free), targets, reduction)
        coordinates = Matrix(reduction["C"])
        entries = [[i, j, text(-v if j == n else v)] for i, j, v in coordinates.entries]
        height = coordinates.rows
    else:
        require(reduction is None, "unexpected reduction")
        entries = [[i, j, text(v)] for i, j, v in m.entries] + [
            [i, n, text(-v)] for i, v in enumerate(b) if v
        ]
        height = m.rows
    D = {"rows": height, "columns": n + 1, "entries": sorted(entries)}
    return D, [0] * n + [1], charges, free


AFFINE_EXCLUSION_FORMAT = "encabulator/affine-exclusion-v1"
AFFINE_CANDIDATES = 4_000_000
AFFINE_LEAVES = 4096


def affine_incidence_allowed(m):
    """Bounds for the exact-size search on [charged columns | -rhs]."""
    if not (1 <= m.columns <= 4097 and m.rows <= 1024 and len(m.entries) <= 40000):
        return False
    widths = [0] * m.columns
    for _, j, v in m.entries:
        widths[j] += 1
        if max(v.numerator.bit_length(), v.denominator.bit_length()) > 256:
            return False
    return max(widths[:-1], default=0) <= 32


def _outside_span(columns, path):
    """Does the final column survive exact elimination by the selected columns?"""
    pivots = {}
    for j in (*path, len(columns) - 1):
        col = columns[j].copy()
        while col:
            row = min(col)
            if row not in pivots:
                pivots[row] = col
                break
            pivot = pivots[row]
            factor = col[row] / pivot[row]
            for i, value in pivot.items():
                col[i] = col.get(i, 0) - factor * value
                if not col[i]:
                    del col[i]
    return bool(col)


def check_affine_exclusion(m, z, body):
    """Regenerate the entire exclusion tree. The transcript supplies no pruning decisions.

    A minimal dependence detecting the final column uses only live columns and
    has no row with just one nonzero entry. Branch on a singleton row, trying
    each incident unused column as the first eligible choice in the completion.
    Excluding earlier siblings partitions the possible final sets. At a leaf,
    exact rational elimination rules out even a dependence using a subset.
    The homogenizing column counts towards every size, including size one.
    """
    exact_keys(body, ("format", "through_size", "levels"), "affine exclusion")
    require(body["format"] == AFFINE_EXCLUSION_FORMAT, "unknown affine exclusion format")
    require(m.columns and z[-1] == 1 and not any(z[:-1]), "expected the final coordinate")
    if not affine_incidence_allowed(m):
        raise Refused("affine incidence replay exceeds matrix limits")
    through = index(body["through_size"], 7)
    levels = body["levels"]
    require(isinstance(levels, list) and len(levels) == through, "missing or extra levels")
    columns = [{} for _ in range(m.columns)]
    rows = [0] * m.rows
    for i, j, v in m.entries:
        columns[j][i] = v
        if j != m.columns - 1:
            rows[i] |= 1 << j
    live = sum(1 << j for j, col in enumerate(columns[:-1]) if col)
    width = max((len(col) for col in columns[:-1]), default=0)
    supports_by_column = [set(col) for col in columns]
    visits = leaves = attempts = 0

    def replay(path, available, remaining):
        nonlocal visits, leaves, attempts
        # Reconstruct row multiplicities directly from the selected columns.
        seen = supports_by_column[-1]
        repeated = set()
        for j in path:
            support = supports_by_column[j]
            repeated.update(seen & support)
            seen = seen | support
        single = seen - repeated
        if len(single) > width * remaining:
            return
        visits += 1
        if visits > EXCLUSION_VISITS:
            raise Refused("affine incidence visit limit")
        if not remaining:
            leaves += 1
            if leaves > AFFINE_LEAVES:
                raise Refused("affine incidence leaf limit")
            require(_outside_span(columns, path), "a claimed exclusion contains a solution")
            return
        pool = available
        if remaining == 1:
            for i in single:
                pool &= rows[i]
        elif single:
            row = min(single, key=lambda i: ((rows[i] & available).bit_count(), i))
            pool &= rows[row]
        while pool:
            bit = pool & -pool
            pool ^= bit
            available ^= bit
            attempts += 1
            if attempts > AFFINE_CANDIDATES:
                raise Refused("affine incidence candidate limit")
            replay((*path, bit.bit_length() - 1), available, remaining - 1)

    for size, level in enumerate(levels, 1):
        exact_keys(level, ("size", "visits", "leaves"), "affine level")
        require(index(level["size"]) == size, "noncontiguous affine levels")
        expected = index(level["visits"]), index(level["leaves"])
        before = visits, leaves
        replay((), live, size - 1)
        require((visits - before[0], leaves - before[1]) == expected, "affine level counts differ")
    return {"excluded_through": through, "visits": visits, "leaves": leaves}


def check_affine_window(matrix, rhs, charged_columns, certificate):
    """Combine a checked incumbent, R1 quotient and bounded U5 exclusion."""
    exact_keys(certificate, ("incumbent", "reduction", "exclusion", "hit"), "affine window")
    point = certificate["incumbent"]
    require(
        point["kind"] == "affine_support"
        and check(point, matrix=matrix, rhs=rhs, charged_columns=charged_columns)["status"] == "feasible",
        "expected a feasible affine incumbent",
    )
    m = Matrix(matrix)
    x = sparse(point["certificate"]["solution"], m.columns)
    D, z, C, F = affine_window(matrix, rhs, charged_columns, certificate["reduction"])
    exclusion = certificate["exclusion"]
    require(exclusion["kind"] in ("exclusion", "affine_exclusion"), "affine exclusion expected")
    lower = check(exclusion, matrix=D, target=z)["excluded_through"]
    if certificate["hit"] is not None:
        v = sparse(certificate["hit"], len(z))
        require(v[-1] and not any(Matrix(D).apply(v)), "invalid homogenized hit")
        a = [value / v[-1] for value in v[:-1]]
        if F:
            y = reduction_combination(certificate["reduction"], [-u for u in a] + [1])
            require(y is not None, "invalid lift")
            for i, t in zip(F, y):
                x[i] = t
        for i, t in zip(C, a):
            x[i] = t
    require(m.apply(x) == vector(rhs, m.rows), "invalid original lift")
    upper = sum(bool(x[i]) for i in C)
    require(lower <= upper, "inconsistent bounds")
    return {
        "lower_bound": lower,
        "upper_bound": upper,
        "solution": sparse_text(x),
        "status": "optimal" if lower == upper else "feasible",
    }


def arrangement_bound(x, directions, method):
    """Lower bound by parallel classes or all intersections in affine dimension two."""
    from collections import Counter, defaultdict
    from itertools import combinations

    require(len(directions) <= 2 and all(len(d) == len(x) for d in directions), "bad directions")
    if method == "unique":
        require(not directions, "a unique solution needs a trivial kernel")
        return sum(bool(q) for q in x)
    require(directions and method in ("histogram", "plane"), "invalid arrangement method")
    h = defaultdict(Counter)
    fixed = 0
    for value, *row in zip(x, *directions, strict=True):
        scale = next((r for r in row if r), None)
        if scale is None:
            fixed += bool(value)
        else:
            h[tuple(r / scale for r in row)][-value / scale] += 1
    total = fixed + sum(sum(v.values()) for v in h.values())
    if method == "histogram":
        return total - sum(max(v.values()) for v in h.values())
    require(len(directions) == 2, "plane requires two directions")
    line_count = sum(map(len, h.values()))
    pairs = (line_count**2 - sum(len(v) ** 2 for v in h.values())) // 2
    if (pairs + line_count) * len(h) > 5_000_000:
        raise Refused("plane intersection budget exceeded")

    def candidates():
        yield 0, 0
        for (u, _), offsets in h.items():
            for a in offsets:
                yield (a, 0) if u else (0, a)
        for ((u, v), left), ((s, t), right) in combinations(h.items(), 2):
            det = u * t - s * v
            for a in left:
                for b in right:
                    yield (t * a - v * b) / det, (u * b - s * a) / det

    return total - max(sum(offsets[u * i + v * j] for (u, v), offsets in h.items()) for i, j in candidates())


def check_affine_support(m, b, charged, c):
    """Replay the R1 lift, a rank witness and the charged zero arrangement."""

    def read(raw, n):
        value = sparse(raw, n)
        require(raw == sparse_text(value), "affine certificate values must be reduced strings")
        return value

    result = {"field": "Q", "status": c["status"]}
    if c["status"] == "inconsistent":
        exact_keys(c, ("status", "witness"), "inconsistency")
        w = read(c["witness"], m.rows)
        require(not any(m.apply_left(w)) and dot(w, b), "invalid original-row obstruction")
        return result
    common = ("solution", "status", "support", "charged_support", "objective")
    x = read(c["solution"], m.columns)
    require(m.apply(x) == b, "affine solution fails an original row")
    support = [i for i, v in enumerate(x) if v]
    counted = [i for i in charged if x[i]]
    require(
        charge_list(c["support"], m.columns) == support
        and c["support"] is not None
        and charge_list(c["charged_support"], m.columns) == counted
        and c["charged_support"] is not None
        and index(c["objective"]) == len(counted),
        "wrong support or cost",
    )
    result.update(objective=len(counted), support_size=len(support))
    if c["status"] == "feasible":
        exact_keys(c, common + ("reason",), "feasible point")
        require(c["reason"] == "dimension_or_work_limit", "wrong reason")
        return dict(result, reason=c["reason"])
    method = c["method"]
    require(c["status"] == "optimal" and index(c["lower_bound"]) == len(counted), "wrong bound")
    common += ("method", "lower_bound")
    result.update(method=method, lower_bound=len(counted))
    if method == "zero_cost":
        exact_keys(c, common, "zero-cost point")
        require(not counted, "positive cost")
        return result
    exact_keys(
        c,
        common + ("reduction", "particular", "kernel_certificate", "directions", "parameters"),
        "affine minimum",
    )
    n = len(charged)
    free = sorted(set(range(m.columns)) - set(charged))
    r = c["reduction"]
    if free:
        t = m.select(charged)
        entries = [[i, j, text(v)] for i, j, v in t.entries] + [[i, n, v] for i, v in sparse_text(b)]
        targets = Matrix({"rows": m.rows, "columns": n + 1, "entries": sorted(entries)})
        check_reduction(m.select(free), targets, r)
        coordinates = Matrix(r["C"])
        A = coordinates.select(range(n))
        rhs = coordinates.apply([0] * n + [1])
        y = Matrix(r["X"]).apply([-x[i] for i in charged] + [1])
        require(y == [x[i] for i in free], "wrong free lift")
    else:
        require(r is None, "unexpected reduction")
        A, rhs = m, b
    particular = read(c["particular"], n)
    require(A.apply(particular) == rhs, "bad particular point")
    rank = exact_keys(c["kernel_certificate"], ("rank", "minor", "prime", "kernel"), "affine rank")
    exact_keys(rank["minor"], ("rows", "columns"), "affine minor")
    ker = exact_keys(rank["kernel"], ("free_columns", "vectors"), "affine kernel")
    require(
        type(rank["rank"]) is int
        and type(rank["prime"]) is int
        and len(ker["vectors"]) == n - rank["rank"] <= 2,
        "wrong dimension",
    )
    _, basis = check_rank(A, rank)
    require(ker["vectors"] == list(map(sparse_text, basis)), "noncanonical kernel")
    params = read(c["parameters"], len(basis))
    expected = sorted([i, j, text(v)] for j, d in enumerate(basis) for i, v in enumerate(d) if v)
    require(
        canonical(c["directions"]) == canonical({"rows": n, "columns": len(basis), "entries": expected}),
        "wrong directions",
    )
    require(
        all(
            x[i] == particular[j] + sum(t * d[j] for t, d in zip(params, basis))
            for j, i in enumerate(charged)
        ),
        "wrong affine point",
    )
    require(arrangement_bound(particular, basis, method) == len(counted), "minimum not proved")
    return result


def check(cert, matrix=None, second=None, rhs=None, old_columns=None, basis=None, target=None, objective=None,
          blocks=None, representative=None, charged_columns=None):
    """Replay a certificate. Returns the replay summary or raises Rejected."""
    require(cert.get("format") == CERTIFICATE_FORMAT, "unsupported certificate format")
    kind, body = cert["kind"], cert["certificate"]
    if kind == "affine_exclusion":
        exact_keys(cert, ("format", "kind", "certificate", "matrix_sha256", "target_sha256"),
                   "affine exclusion envelope")
        require((blocks, representative, second, old_columns, basis, rhs, objective, charged_columns)
                == (None,)*8, "affine exclusion takes just matrix and target")
        if (index(matrix["columns"]) > 4097 or index(matrix["rows"]) > 1024
                or len(matrix["entries"]) > 40000):
            raise Refused("affine incidence replay exceeds matrix limits")
        m = Matrix(matrix)
        z = vector(target, m.columns)
        require(cert["matrix_sha256"] == m.digest() and cert["target_sha256"] == sha256(sparse_text(z)),
                "affine exclusion digest mismatch")
        return check_affine_exclusion(m, z, body)
    if kind == "affine_support":
        require((blocks, representative, second, old_columns, basis, target, objective) == (None,)*7,
                "affine support takes a matrix, rhs and optional charges")
        require(index(matrix["columns"]) <= 1 << 20 and index(matrix["rows"]) <= 1 << 20,
                "affine input exceeds dimension limit")
        m = Matrix(matrix)
        b = vector(rhs, m.rows)
        if isinstance(rhs, dict):
            require(sparse(rhs["entries"], m.rows) == b, "invalid sparse RHS")
        charged = charge_list(charged_columns, m.columns)
        digests = {"matrix_sha256": m.digest(), "rhs_sha256": sha256(sparse_text(b)),
                   "charged_columns_sha256": sha256({"field":"Q","length":m.columns,"charged_columns":charged})}
        exact_keys(cert, ("format", "kind", "certificate", *digests), "affine certificate")
        require(all(cert[k] == v for k,v in digests.items()), "affine input mismatch")
        return check_affine_support(m, b, charged, body)
    block_inputs = (blocks, representative, charged_columns)
    require(kind == "block_quotient" or block_inputs == (None, None, None),
            "blocks, representative and charged columns belong to block-quotient certificates")
    if kind == "block_quotient":
        require((rhs, old_columns, basis, target, objective) == (None,) * 5,
                "a block quotient takes J, S, blocks, an optional representative and charged columns")
        J, S = Matrix(matrix), Matrix(second)
        P = Partition(blocks, J.columns)
        charged = charge_list(charged_columns, J.columns)
        v = None if representative is None else vector(representative, J.columns)
        expected = {
            "J_sha256": J.digest(), "S_sha256": S.digest(), "blocks_sha256": sha256(P.doc),
            "charged_columns_sha256": sha256({"field": "Q", "length": J.columns, "charged_columns": charged}),
            "representative_sha256": None if v is None else sha256(sparse_text(v)),
        }
        for key, value in expected.items():
            require(key in cert and cert[key] == value, f"{key} does not match the supplied input")
        return check_block_quotient(J, S, P, v, charged, body)
    if kind == "gap":
        J, S = Matrix(matrix), Matrix(second)
        require(cert.get("J_sha256") == J.digest() and cert.get("S_sha256") == S.digest(), "digest mismatch")
        require(cert.get("old_columns") == old_columns, "old columns differ from the certificate")
        return check_gap(J, S, old_columns, body)
    if kind == "exactness":
        require((rhs, old_columns, basis, target, objective) == (None,) * 5, "exactness takes only M and S")
        for doc in (matrix, second):
            require(isinstance(doc, dict) and isinstance(doc.get("entries"), list), "matrix entries")
            if max(index(doc["rows"]), index(doc["columns"]), len(doc["entries"])) > 4_000_000:
                raise Refused("exactness matrix capacity exceeded")
        M, S = Matrix(matrix), Matrix(second)
        for operand in (M, S):
            if any(max(q.numerator.bit_length(), q.denominator.bit_length()) > 16384
                   for _, _, q in operand.entries):
                raise Refused("exactness coefficient capacity exceeded")
        require(cert.get("M_sha256") == M.digest() and cert.get("S_sha256") == S.digest(), "digest mismatch")
        return check_exactness(M, S, body)
    if kind == "reduce":
        S, T = Matrix(matrix), Matrix(second)
        require(cert.get("S_sha256") == S.digest() and cert.get("T_sha256") == T.digest(), "digest mismatch")
        return check_reduction(S, T, body)
    if kind == "lll":
        rows = integers(basis)
        require(cert.get("basis_sha256") == sha256([[str(x) for x in r] for r in rows]), "digest mismatch")
        return check_lll(rows, body)
    m = Matrix(matrix)
    require(cert.get("matrix_sha256") == m.digest(), "digest mismatch")
    if kind == "support":
        z = vector(target, m.columns)
        require(cert.get("target_sha256") == sha256(sparse_text(z)), "digest mismatch")
        return check_support(m, z, body)
    if kind == "exclusion":
        z = vector(target, m.columns)
        require(cert.get("target_sha256") == sha256(sparse_text(z)), "digest mismatch")
        return check_exclusion(m, z, body)
    if kind == "lp":
        exact_keys(cert, ("format", "kind", "certificate", "matrix_sha256", "objective_sha256", "rhs_sha256"),
                   "linear program")
        cost, b = vector(objective, m.columns), vector(rhs, m.rows)
        require(cert.get("objective_sha256") == sha256(sparse_text(cost))
                and cert.get("rhs_sha256") == sha256(sparse_text(b)), "digest mismatch")
        return check_lp(m, cost, b, body)
    if kind in ("rank", "kernel"):
        if "free_columns" in body:
            return {"rank": check_modular(m, body), "field": f"F_{body['prime']}"}
        require(kind == "rank" or body.get("kernel") is not None, "a kernel certificate needs the basis")
        return {"rank": check_rank(m, body)[0], "field": "Q"}
    if kind == "smith":
        return check_smith(m, body)
    if kind == "solve":
        b = vector(rhs, m.rows)
        require(cert.get("rhs_sha256") == sha256(sparse_text(b)), "digest mismatch")
        # Both keys are present and exactly one is null, as every producer writes them.
        require(isinstance(body, dict) and set(body) == {"solution", "witness"},
                "a solve certificate has exactly the keys solution and witness")
        x, y = body["solution"], body["witness"]
        require((x is None) != (y is None), "give exactly one of solution and witness")
        if x is not None:
            require(m.apply(sparse(x, m.columns)) == b, "A x differs from b")
            return {"verdict": "solution"}
        w = sparse(y, m.rows)
        require(not any(m.apply_left(w)) and dot(w, b) != 0, "the inconsistency witness fails")
        return {"verdict": "inconsistent"}
    raise Rejected("unknown certificate kind")


def main(argv):
    args, options = list(argv), {}
    load = lambda path: json.loads(open(path, "rb").read())  # noqa: E731
    for flag, name in (("--old-columns", "old_columns"), ("--representative", "representative"),
                       ("--charged-columns", "charged_columns")):
        if flag in args:
            k = args.index(flag)
            if k + 1 >= len(args):
                print(__doc__, file=sys.stderr)
                return 2
            options[name] = load(args[k + 1])
            del args[k:k + 2]
    if not args:
        print(__doc__, file=sys.stderr)
        return 2
    cert, inputs = load(args[0]), [load(p) for p in args[1:]]
    kind = cert.get("kind")
    named = {"gap": ("matrix", "second"), "exactness": ("matrix", "second"), "reduce": ("matrix", "second"), "solve": ("matrix", "rhs"), "affine_support": ("matrix", "rhs"), "lll": ("basis",),
             "affine_exclusion": ("matrix", "target"),
             "support": ("matrix", "target"), "exclusion": ("matrix", "target"), "lp": ("matrix", "rhs", "objective"),
             "block_quotient": ("matrix", "second", "blocks")}.get(kind, ("matrix",))
    try:
        require(len(inputs) == len(named), f"{kind} takes {len(named)} input(s)")
        result = check(cert, **options, **dict(zip(named, inputs)))
    except (Rejected, KeyError, TypeError, AttributeError) as error:
        print(json.dumps({"error": f"certificate rejected: {error}", "kind": "certificate_rejected"}))
        return 1
    except Refused as error:
        print(json.dumps({"error": f"not checked: {error}", "kind": "refused"}))
        return 3
    print(json.dumps({"kind": kind, "checked": True, "replay": result,
                      "certificate_sha256": sha256(cert)}, separators=(",", ":"), sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
