"""Exact symmetric polynomial pencils and whole-complement certificates.

Polynomials use ascending powers of t. A characteristic row k is the
coefficient of lambda**(n-k). All wire rationals are canonical strings.
"""

import hashlib
import json
import math
import re
from fractions import Fraction as Q
from functools import lru_cache
from itertools import combinations


MAX_N = 6
MAX_DEGREE = 16
MAX_TOTAL = 24
MAX_DEPTH = 96
MAX_BITS = 12_288
ZERO, ONE = Q(0), Q(1)
RATIONAL = re.compile(r"(?:0|-?[1-9][0-9]*)(?:/[1-9][0-9]*)?")


class RationalWidthLimit(ArithmeticError):
    """The configured arithmetic budget cannot complete this calculation."""

    def __init__(self, stage, limit, observed):
        super().__init__("unresolved: rational width cap")
        self.stage = stage
        self.limit = limit
        self.observed = observed
        self.attempts = []

    def report(self):
        return {"status": "open", "reason": str(self), "capacity": {
            "kind": "rational-width", "stage": self.stage,
            "limit_bits": self.limit, "observed_bits": self.observed,
        }}


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _fields(obj, names):
    _require(type(obj) is dict and set(obj) == set(names), "unexpected spectral fields")


def _wire(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False)


def _source(goal):
    return hashlib.sha256(_wire(goal).encode("utf-8")).hexdigest()


def _within(x, bits=None, *, stage="exact-arithmetic"):
    limit = MAX_BITS if bits is None else bits
    observed = max(x.numerator.bit_length(), x.denominator.bit_length())
    if observed > limit:
        raise RationalWidthLimit(stage, limit, observed)
    return x


def _read(x, bits=96):
    _require(type(x) is str and len(x) <= 3000 and RATIONAL.fullmatch(x),
             "expected a bounded canonical rational string")
    q = Q(x)
    _require(str(q) == x, "unreduced rational")
    return _within(q, bits, stage="rational-input")


def _array(data, count):
    _require(type(data) is list and len(data) == count, "spectral shape mismatch")
    return data


def _matrix(data, n, m):
    return [[_read(x) for x in _array(row, m)] for row in _array(data, n)]


def _square(data, n=None):
    _require(type(data) is list and 1 <= len(data) <= MAX_N, "unsupported matrix size")
    if n is None:
        n = len(data)
    a = _matrix(data, n, n)
    _require(all(a[i][j] == a[j][i] for i in range(n) for j in range(i)),
             "expected exact symmetry")
    return a


def _pencil(goal):
    _fields(goal, ("kind", "interval", "coefficients"))
    lo, hi = map(_read, _array(goal["interval"], 2))
    _require(lo < hi, "a nondegenerate compact interval is required")
    return lo, hi, _coefficients(goal["coefficients"])


def _coefficients(rows):
    _require(type(rows) is list and 1 <= len(rows) <= MAX_DEGREE + 1,
             "unsupported polynomial degree")
    constant = _square(rows[0])
    n = len(constant)
    _require(n * (len(rows) - 1) <= MAX_TOTAL, "unresolved: total degree cap")
    return [constant] + [_square(row, n) for row in rows[1:]]


def _evaluate(p, t):
    value = ZERO
    for a in reversed(p):
        value = _within(t * value + a)
    return value


def _at(coeff, t):
    n = len(coeff[0])
    return [[_evaluate([a[i][j] for a in coeff], t) for j in range(n)] for i in range(n)]


def _product(a, b):
    columns = list(zip(*b))
    return [[_within(sum((x * y for x, y in zip(row, col, strict=True)), ZERO))
             for col in columns] for row in a]


def _trim(p):
    while len(p) > 1 and not p[-1]:
        p.pop()
    return tuple(p)


def _convolve(p, q):
    out = [ZERO] * (len(p) + len(q) - 1)
    for i, x in enumerate(p):
        for j, y in enumerate(q):
            out[i + j] = _within(out[i + j] + x * y)
    return _trim(out)


def _derivative(p):
    return tuple(i * p[i] for i in range(1, len(p))) or (ZERO,)


def _divide(p, q):
    _require(any(q), "zero polynomial divisor")
    residual = list(p)
    quotient = [ZERO] * max(1, len(p) - len(q) + 1)
    for i in reversed(range(len(p) - len(q) + 1)):
        factor = _within(residual[i + len(q) - 1] / q[-1])
        quotient[i] = factor
        for j, x in enumerate(q):
            residual[i + j] = _within(residual[i + j] - x * factor)
    return _trim(quotient), _trim(residual)


def _primitive(p):
    # Only positive rescalings preserve the signed Sturm variations.
    denominator = math.lcm(*(x.denominator for x in p))
    whole = [x.numerator * (denominator // x.denominator) for x in p]
    divisor = math.gcd(*whole) or 1
    return tuple(_within(Q(x // divisor)) for x in whole)


def _signed_chain(p, q):
    seq = [_primitive(p)]
    while any(q):
        seq.append(_primitive(q))
        _, rem = _divide(seq[-2], seq[-1])
        q = tuple(-x for x in rem)
    return seq


def _interior_factor(rank_polynomial, lo, hi):
    gcd = _signed_chain(rank_polynomial, _derivative(rank_polynomial))[-1]
    p, rem = _divide(rank_polynomial, gcd)
    _require(not any(rem), "failed square-free decomposition")
    for x in (lo, hi):
        if _evaluate(p, x) == 0:
            p, rem = _divide(p, (-x, ONE))
            _require(not any(rem), "failed endpoint extraction")
    return _primitive(p)


def _variations(values):
    last = 0
    count = 0
    for value in values:
        if value:
            sign = 1 if value > 0 else -1
            if last and sign != last:
                count += 1
            last = sign
    return count


def _count(chain, a, b):
    return (_variations(_evaluate(p, a) for p in chain)
            - _variations(_evaluate(p, b) for p in chain))


def _isolators(p, lo, hi):
    """Bisect until each strict interior box isolates one distinct zero."""
    chain = _signed_chain(p, _derivative(p))
    def variations(x):
        return _variations(_evaluate(row, x) for row in chain)

    todo = [(lo, hi, variations(lo), variations(hi), 0)]
    found = []
    while todo:
        a, b, va, vb, depth = todo.pop()
        count = va - vb
        if count == 0:
            continue
        if depth >= MAX_DEPTH:
            raise ValueError("unresolved: root isolation depth cap")
        mid = (a + b) / 2
        if count == 1:
            approximate = mid.limit_denominator(4096)
            if a < approximate < b and _evaluate(p, approximate) == 0:
                found.append((approximate, approximate))
                continue
            if lo < a and b < hi and (b - a) * 1024 <= hi - lo:
                found.append((a, b))
                continue
        # Keep all Sturm endpoints off the zero set, including exact midpoints.
        if _evaluate(p, mid) == 0:
            mid = next(x for k in range(4, 4 + len(p))
                       if _evaluate(p, x := (a + b) / 2 + (b - a) / k))
        vm = variations(mid)
        todo.extend([(mid, b, vm, vb, depth + 1), (a, mid, va, vm, depth + 1)])
    return found


def _root_queries(p):
    """One algebraic sign query per polynomial and isolating box."""
    @lru_cache(maxsize=256)
    def sequence(q):
        _, second = _divide(_convolve(_derivative(p), q), p)
        return _signed_chain(p, second)

    def sign(q, box):
        a, b = box
        if a == b:
            x = _evaluate(q, a)
            return (x > 0) - (x < 0)
        answer = _count(sequence(q), a, b)
        _require(-1 <= answer <= 1, "Sturmâ€“Tarski query needs an isolated root")
        return answer

    return sign


def _characteristic(a):
    """Proposal by Faddeevâ€“LeVerrier at one rational parameter."""
    n = len(a)
    coeffs = [ONE]
    power = [row[:] for row in a]
    for k in range(1, n + 1):
        value = -sum(power[i][i] for i in range(n)) / k
        coeffs.append(_within(value))
        if k < n:
            for i in range(n):
                power[i][i] += value
            power = _product(a, power)
    return coeffs


def _interpolate(values):
    result = [ZERO] * len(values)
    basis = (ONE,)
    for j in range(len(values)):
        for i, x in enumerate(basis):
            result[i] = _within(result[i] + x * values[0])
        values = [(y - x) / (j + 1) for x, y in zip(values, values[1:])]
        basis = _convolve(basis, (Q(-j), ONE))
    return _trim(result)


def _propose_rows(coeff):
    degree = len(coeff) - 1
    values = [_characteristic(_at(coeff, Q(t))) for t in range(len(coeff[0]) * degree + 1)]
    return [_interpolate(v[:k * degree + 1]) for k, v in enumerate(zip(*values))]


def _det(a):
    """Rational elimination with row swaps, independent of the proposer."""
    a = [row[:] for row in a]
    det = ONE
    for i in range(len(a)):
        pivot = next((j for j in range(i, len(a)) if a[j][i]), None)
        if pivot is None:
            return ZERO
        if pivot != i:
            a[pivot], a[i] = a[i], a[pivot]
            det = -det
        det = _within(det * a[i][i])
        for j in range(i + 1, len(a)):
            scale = a[j][i] / a[i][i]
            for k in range(i + 1, len(a)):
                a[j][k] = _within(a[j][k] - scale * a[i][k])
    return det


def _read_rows(coeff, rows):
    n, degree = len(coeff[0]), len(coeff) - 1
    out = []
    for k, p in enumerate(_array(rows, n + 1)):
        _require(type(p) is list and 1 <= len(p) <= 1 + k * degree,
                 "characteristic degree bound")
        q = tuple(_read(x, 4096) for x in p)
        _require(len(q) == 1 or q[-1] != 0, "untrimmed characteristic row")
        out.append(q)
    _require(out[0] == (ONE,), "characteristic polynomial must be monic")
    return tuple(out)


def _check_characteristic(coeff, rows):
    n, degree = len(coeff[0]), len(coeff) - 1
    # At t=j, a coefficient of degree less than j already vanishes
    # identically by the preceding j evaluations. The surviving discrepancy
    # in z has degree at most one less than the number of surviving rows.
    for t in range(n * degree + 1):
        first = max(1, (t + degree - 1) // degree) if degree else 1
        a = _at(coeff, Q(t))
        char = [_evaluate(p, Q(t)) for p in reversed(rows)]
        for z in range(n - first + 1):
            matrix = [[(z if i == j else 0) - a[i][j] for j in range(n)] for i in range(n)]
            _require(_evaluate(char, Q(z)) == _det(matrix), "wrong characteristic polynomial")


def _verify_rows(coeff, raw, checked=None):
    rows = _read_rows(coeff, raw)
    if checked is None or rows not in checked:
        _check_characteristic(coeff, rows)
        if checked is not None:
            checked.add(rows)
    return rows


def _inertia(signs):
    positive = _variations(signs)
    negative = _variations((-s if i % 2 else s) for i, s in enumerate(signs))
    zero = len(signs) - 1 - positive - negative
    _require(zero >= 0, "invalid symmetric characteristic signs")
    return [positive, negative, zero]


def _point(rows, sign, box):
    signs = [sign(p, box) for p in rows]
    hull = []
    for k, p in enumerate(rows):
        if not any(p):
            continue
        order = 0
        value = signs[k]
        while value == 0:
            p = _derivative(p)
            order += 1
            value = sign(p, box)
        while len(hull) >= 2:
            i, x = hull[-2]
            j, y = hull[-1]
            if (y - x) * (k - j) < (order - y) * (j - i):
                break
            hull.pop()
        hull.append((k, order))
    orders = []
    for (i, x), (j, y) in zip(hull, hull[1:]):
        _require((y - x) % (j - i) == 0, "nonintegral contact order")
        if y > x:
            orders.extend([(y - x) // (j - i)] * (j - i))
    return {"inertia": _inertia(signs), "contactOrders": orders}


def _profile(rows, lo, hi, boxes):
    rank = max(k for k, p in enumerate(rows) if any(p))
    p = _interior_factor(rows[rank], lo, hi)
    sturm = _signed_chain(p, _derivative(p))

    @lru_cache(maxsize=2 * MAX_TOTAL + 2)
    def variations(t):
        return _variations(_evaluate(row, t) for row in sturm)

    _require(len(boxes) == variations(lo) - variations(hi), "omitted or extra exceptional point")
    sign = _root_queries(p)
    end_points = [_point(rows, sign, (t, t)) for t in (lo, hi)]
    points, cells = [], []
    previous = lo
    for a, b in boxes:
        _require(lo < a <= b < hi and previous <= a, "badly placed root box")
        if a == b:
            _require(_evaluate(p, a) == 0 and previous < a, "invalid rational root")
        else:
            _require(_evaluate(p, a) and _evaluate(p, b) and variations(a) - variations(b) == 1,
                     "root box needs exactly one interior root")
        points.append(_point(rows, sign, (a, b)))
        cells.append((previous + a) / 2)
        previous = b
    cells.append((previous + hi) / 2)
    regular = [{"at": str(t), "inertia": _inertia([_evaluate(q, t) for q in rows])}
               for t in cells]
    return {"genericRank": rank, "endpoints": end_points, "exceptional": points,
            "openCells": regular}


def _restricted_strata(profile, boxes, parent_interval, requested, rank_polynomials):
    """Select intersecting strata, conservatively including any by width exhaustion."""
    left, right = parent_interval
    lo, hi = requested

    @lru_cache(maxsize=None)
    def square_free(p):
        return _interior_factor(p, left, right)

    def relative_to_root(t, a, b):
        if a == b:
            return (t > a) - (t < a)
        if t <= a:
            return -1
        if t >= b:
            return 1
        # A checked isolator contains one root in the union of rank-factor
        # zero sets. A square-free factor containing it changes sign there,
        # even at an even-order eigenvalue contact.
        try:
            for rank_poly in rank_polynomials:
                p = square_free(rank_poly)
                before = _evaluate(p, a) > 0
                if before != (_evaluate(p, b) > 0):
                    value = _evaluate(p, t)
                    if not value:
                        return 0
                    return -1 if (value > 0) == before else 1
        except RationalWidthLimit:
            return None
        raise ValueError("checked isolator has no changing rank factor")

    for t, point in zip((left, right), profile["endpoints"], strict=True):
        if lo <= t <= hi:
            yield point
    positions = []
    for raw, point in zip(boxes, profile["exceptional"], strict=True):
        a, b = (_read(x, 1024) for x in raw)
        low_order = relative_to_root(lo, a, b)
        high_order = relative_to_root(hi, a, b)
        positions.append((low_order, high_order))
        if low_order in (None, -1, 0) and high_order in (None, 0, 1):
            yield point
    for i, cell in enumerate(profile["openCells"]):
        after_lower = i == 0 or positions[i - 1][1] in (None, 1)
        before_upper = i == len(positions) or positions[i][0] in (None, -1)
        if after_lower and before_upper:
            yield cell


def _budget_matrices(goal):
    _fields(goal, ("kind", "core", "coupling", "shift", "perturbation",
                   "residualSquared", "gamma"))
    a = _square(goal["core"])
    v = _square(goal["shift"])
    n, m = len(a), len(v)
    b = _matrix(goal["coupling"], n, m)
    c = _square(goal["perturbation"], m)
    r2 = _square(goal["residualSquared"], m)
    gamma = _read(goal["gamma"])
    _require(gamma > 0, "strictly positive gamma required")
    bt_b = _product(list(zip(*b)), b)
    cc = _product(c, c)
    return [
        [[a[i][j] - (gamma if i == j else 0) for j in range(n)] for i in range(n)],
        [[r2[i][j] - bt_b[i][j] - cc[i][j] for j in range(m)] for i in range(m)],
        [[gamma * v[i][j] - (gamma * gamma / 4 if i == j else 0) - r2[i][j]
          for j in range(m)] for i in range(m)],
    ]


def _minors(matrix):
    n = len(matrix)
    return [_det([[matrix[i][j] for j in axes] for i in axes])
            for size in range(1, n + 1) for axes in combinations(range(n), size)]


def _psd_factor(matrix):
    remaining = [row[:] for row in matrix]
    n = len(remaining)
    order = list(range(n))
    lower = [[Q(i == j) for j in range(n)] for i in range(n)]
    pivots = [ZERO] * n
    for k in range(n):
        i = next((i for i in range(k, n) if remaining[i][i] > 0), None)
        if i is None:
            _require(not any(value for row in remaining[k:] for value in row[k:]),
                     "unresolved: whole-complement sufficient inequality failed")
            break
        order[k], order[i] = order[i], order[k]
        remaining[k], remaining[i] = remaining[i], remaining[k]
        for row in remaining:
            row[k], row[i] = row[i], row[k]
        lower[k][:k], lower[i][:k] = lower[i][:k], lower[k][:k]
        pivots[k] = pivot = remaining[k][k]
        for i in range(k + 1, n):
            lower[i][k] = _within(remaining[i][k] / pivot)
        for i in range(k + 1, n):
            for j in range(k + 1, i + 1):
                value = _within(remaining[i][j] - lower[i][k] * remaining[k][j])
                remaining[i][j] = remaining[j][i] = value
    return {"permutation": order,
            "lower": [[str(_within(x, 4096)) for x in row[:i]] for i, row in enumerate(lower)],
            "pivots": [str(_within(x, 4096)) for x in pivots]}


def _verify_psd_factor(matrix, witness):
    _fields(witness, ("permutation", "lower", "pivots"))
    n = len(matrix)
    order = _array(witness["permutation"], n)
    _require(all(type(i) is int for i in order) and sorted(order) == list(range(n)),
             "invalid semidefinite permutation")
    pivots = [_read(x, 4096) for x in _array(witness["pivots"], n)]
    _require(all(x >= 0 for x in pivots), "semidefinite pivots must be nonnegative")
    raw = _array(witness["lower"], n)
    lower = [[_read(x, 4096) for x in _array(row, i)] + [ONE] for i, row in enumerate(raw)]
    for i, a in enumerate(order):
        for j, b in enumerate(order[:i + 1]):
            restored = _within(sum((lower[i][k] * pivots[k] * lower[j][k]
                                    for k in range(j + 1)), ZERO))
            _require(matrix[a][b] == restored, "semidefinite factor does not reconstruct the matrix")


def _complement_minors(matrices):
    minors = [_minors(a) for a in matrices]
    _require(all(x >= 0 for row in minors for x in row),
             "unresolved: whole-complement sufficient inequality failed")
    return {"kind": "psd", "principalMinors": [[str(x) for x in row] for row in minors]}


def _complement(goal, result=None):
    matrices = _budget_matrices(goal)
    if result is None:
        if max(map(len, matrices)) >= 4:
            try:
                return {"kind": "psd", "format": "permuted-ldl/1",
                        "factors": [_psd_factor(matrix) for matrix in matrices]}
            except RationalWidthLimit:
                pass
        return _complement_minors(matrices)
    if type(result) is dict and "format" in result:
        _fields(result, ("kind", "format", "factors"))
        _require(result["format"] == "permuted-ldl/1" and result["kind"] == "psd",
                 "unsupported semidefinite factor format")
        for matrix, witness in zip(matrices, _array(result["factors"], len(matrices)), strict=True):
            _verify_psd_factor(matrix, witness)
        return result
    return _complement_minors(matrices)


def _germ_data(goal):
    _fields(goal, ("kind", "base", "coefficients"))
    coeff = _coefficients(goal["coefficients"])
    _require(len(coeff[0]) >= 2, "Schur response needs a nonempty predecessor")
    return _read(goal["base"]), coeff


def _cramer_values(h):
    """Return det(A), vector numerators, and det(H) for H = [[A,b],[b*,d]]."""
    a = [row[:-1] for row in h[:-1]]
    values = [_det(a)]
    for j in range(len(a)):
        replaced = [row[:j] + [row[-1]] + row[j+1:-1] for row in h[:-1]]
        values.append(_det(replaced))
    return values + [_det(h)]


def _factored_cramer_values(h):
    """Propose determinant data from one elimination when the block is nonsingular."""
    rows = [row[:] for row in h[:-1]]
    n = len(rows)
    det = ONE
    for k in range(n):
        pivot = next((i for i in range(k, n) if rows[i][k]), None)
        if pivot is None:
            return _cramer_values(h)
        if pivot != k:
            rows[k], rows[pivot] = rows[pivot], rows[k]
            det = -det
        pivot = rows[k][k]
        det = _within(det * pivot)
        for i in range(k + 1, n):
            ratio = _within(rows[i][k] / pivot)
            for j in range(k + 1, n + 1):
                rows[i][j] = _within(rows[i][j] - ratio * rows[k][j])
    solved = [ZERO] * n
    for k in range(n - 1, -1, -1):
        correction = sum((rows[k][j] * solved[j] for j in range(k + 1, n)), ZERO)
        solved[k] = _within((rows[k][-1] - correction) / rows[k][k])
    schur = _within(h[-1][-1] - sum((h[i][-1] * x for i, x in enumerate(solved)), ZERO))
    return [det, *(_within(det * x) for x in solved), _within(det * schur)]


def _solve_at_base(h):
    """A^2 y = b gives x = A y, or a left-kernel obstruction."""
    n = len(h) - 1
    a = [row[:-1] for row in h[:-1]]
    matrix = [row + [h[i][-1]] + [Q(i == j) for j in range(n)]
              for i, row in enumerate(_product(a, a))]
    pivots = []
    for j in range(n):
        k = len(pivots)
        pivot = next((i for i in range(k, n) if matrix[i][j]), None)
        if pivot is None:
            continue
        matrix[k], matrix[pivot] = matrix[pivot], matrix[k]
        matrix[k] = [_within(x / matrix[k][j]) for x in matrix[k]]
        for i in range(n):
            if i != k:
                matrix[i] = [_within(x - matrix[i][j] * y)
                             for x, y in zip(matrix[i], matrix[k])]
        pivots.append(j)
    for row in matrix[len(pivots):]:
        if row[n]:
            return {"kernel": [str(_within(x, 4096)) for x in row[n + 1:]]}
    y = [ZERO] * n
    for i, j in enumerate(pivots):
        y[j] = matrix[i][n]
    return {"preimage": [str(_within(x, 4096)) for x in y]}


def _at_base(h, witness):
    n = len(h) - 1
    a = [row[:-1] for row in h[:-1]]
    b = [row[-1] for row in h[:-1]]

    def dot(u, v):
        return _within(sum((x * y for x, y in zip(u, v, strict=True)), ZERO))

    if type(witness) is dict and "kernel" in witness:
        _fields(witness, ("kernel",))
        w = [_read(x, 4096) for x in _array(witness["kernel"], n)]
        _require(not any(dot(row, w) for row in a) and dot(b, w) != 0,
                 "invalid kernel obstruction")
        return {"range": "incompatible"}
    _fields(witness, ("preimage",))
    y = [_read(x, 4096) for x in _array(witness["preimage"], n)]
    x = [dot(row, y) for row in a]
    _require([dot(row, x) for row in a] == b, "response fails original system")
    return {"range": "compatible", "vector": [str(u) for u in x],
            "scalar": str(dot(b, x)), "schur": str(_within(h[-1][-1] - dot(b, x)))}


def _shift(p, base):
    """Taylor coefficients in powers of t-base, including factorial scaling."""
    return [_within(sum((p[i] * math.comb(i, j) * base ** (i-j)
                         for i in range(j, len(p))), ZERO)) for j in range(len(p))]


def _quotient_germ(p, denominator, base):
    if not any(p):
        return {"zero": True}
    a = _shift(p, base)
    i = next(i for i, x in enumerate(a) if x)
    j, b = denominator()
    a = a[i:] + [ZERO] * 4
    series = []
    for k in range(4):
        correction = sum((b[r] * series[k-r] for r in range(1, k + 1)), ZERO)
        series.append(_within((a[k] - correction) / b[0]))
    return {"order": i - j, "series": [str(v) for v in series]}


def _germ_profile(base, coeff, polynomials, witness):
    denominator = polynomials[0]
    _require(any(denominator), "unresolved: identically singular predecessor")
    @lru_cache(maxsize=1)
    def denominator_jet():
        shifted = _shift(denominator, base)
        first = next(i for i, value in enumerate(shifted) if value)
        return first, shifted[first:first + 4] + [ZERO] * 4

    full_det = polynomials[-1]
    scalar = list(_convolve(tuple(row[-1][-1] for row in coeff), denominator))
    scalar += [ZERO] * max(0, len(full_det) - len(scalar))
    for i, x in enumerate(full_det):
        scalar[i] -= x
    return {
        "point": _at_base(_at(coeff, base), witness),
        "vector": [_quotient_germ(p, denominator_jet, base) for p in polynomials[1:-1]],
        "scalar": _quotient_germ(scalar, denominator_jet, base),
        "schur": _quotient_germ(full_det, denominator_jet, base),
    }


def _germ_propose(goal):
    base, coeff = _germ_data(goal)
    degree = (len(coeff) - 1) * len(coeff[0])
    grid = []
    for t in range(degree + 1):
        matrix = _at(coeff, Q(t))
        try:
            grid.append(_factored_cramer_values(matrix))
        except RationalWidthLimit:
            grid.append(_cramer_values(matrix))
    rows = [_interpolate(list(values)) for values in zip(*grid)]
    witness = _solve_at_base(_at(coeff, base))
    return {"source": _source(goal), "witness": witness,
            "polynomials": [[str(_within(x, 4096)) for x in p] for p in rows],
            "result": _germ_profile(base, coeff, rows, witness)}


def _germ_verify(goal, cert):
    _fields(cert, ("source", "witness", "polynomials", "result"))
    base, coeff = _germ_data(goal)
    degree = (len(coeff) - 1) * len(coeff[0])
    rows = []
    for p in _array(cert["polynomials"], len(coeff[0]) + 1):
        _require(type(p) is list and 1 <= len(p) <= degree + 1, "wrong determinant degree")
        q = tuple(_read(x, 4096) for x in p)
        _require(len(q) == 1 or q[-1] != 0, "untrimmed determinant")
        rows.append(q)
    # A second exact interpolation grid, disjoint from the construction grid.
    for i in range(1, degree + 2):
        t = Q(-i)
        _require([_evaluate(p, t) for p in rows] == _cramer_values(_at(coeff, t)),
                 "incorrect determinant or Cramer response")
    return _germ_profile(base, coeff, rows, cert["witness"])


def propose(goal):
    """Construct a candidate. A failed sufficient condition leaves the goal open."""
    _require(type(goal) is dict, "invalid spectral target")
    if goal.get("kind") == "spectral-schur-germ":
        return _germ_propose(goal)
    if goal.get("kind") == "spectral-complement":
        return {"source": _source(goal), "result": _complement(goal)}
    _require(goal.get("kind") == "spectral-inertia", "unknown spectral goal")
    return _propose_inertia(goal, *_pencil(goal))


def _propose_inertia(goal, lo, hi, coeff):
    return _inertia_receipt(goal, lo, hi, _propose_rows(coeff))


def _inertia_receipt(goal, lo, hi, rows):
    """Finish a proposal. All proposed rows still require exact replay."""
    for p in rows:
        for x in p:
            _within(x, 4096)
    rank_poly = next(p for p in reversed(rows) if any(p))
    boxes = _isolators(_interior_factor(rank_poly, lo, hi), lo, hi)
    return {"source": _source(goal), "charpoly": [[str(x) for x in p] for p in rows],
            "boxes": [[str(a), str(b)] for a, b in boxes],
            "result": _profile(rows, lo, hi, boxes)}


def verify(goal, cert):
    """Replay exact algebra and coverage against the caller's original matrix."""
    _require(type(goal) is dict and type(cert) is dict, "invalid spectral request")
    if goal.get("kind") == "spectral-schur-germ":
        result = _germ_verify(goal, cert)
    elif goal.get("kind") == "spectral-complement":
        _fields(cert, ("source", "result"))
        result = _complement(goal, cert["result"])
    else:
        _require(goal.get("kind") == "spectral-inertia", "unknown spectral goal")
        return _verify_inertia(goal, cert, *_pencil(goal))
    return _verify_conclusion(goal, cert, result)


def _verify_inertia(goal, cert, lo, hi, coeff, checked_rows=None):
    _fields(cert, ("source", "charpoly", "boxes", "result"))
    rows = _verify_rows(coeff, cert["charpoly"], checked_rows)
    raw_boxes = cert["boxes"]
    _require(type(raw_boxes) is list and len(raw_boxes) <= MAX_TOTAL, "root box count")
    boxes = [tuple(_read(x, 1024) for x in _array(box, 2)) for box in raw_boxes]
    return _verify_conclusion(goal, cert, _profile(rows, lo, hi, boxes))


def _verify_conclusion(goal, cert, result):
    _require(cert["source"] == _source(goal), "spectral source mismatch")
    _require(_wire(cert["result"]) == _wire(result), "wrong spectral conclusion")
    return result


def samples():
    return [
        {"kind": "spectral-inertia", "interval": ["-2", "2"],
         "coefficients": [
             [["0", "0", "0"], ["0", "1", "0"], ["0", "0", "-2"]],
             [["0", "1", "0"], ["1", "0", "0"], ["0", "0", "0"]],
             [["1", "0", "0"], ["0", "0", "0"], ["0", "0", "1"]]]},
        {"kind": "spectral-inertia", "interval": ["-1", "1"],
         "coefficients": [
             [["0", "0"], ["0", "0"]], [["0", "0"], ["0", "0"]],
             [["1", "1"], ["1", "1"]], [["0", "0"], ["0", "-1"]]]},
        {"kind": "spectral-complement", "gamma": "1/4", "core": [["1/4"]],
         "coupling": [["1/8", "1/4"]], "shift": [["1", "0"], ["0", "4"]],
         "perturbation": [["0", "1/8"], ["1/8", "0"]],
         "residualSquared": [["1/16", "0"], ["0", "9/16"]]},
        {"kind": "spectral-schur-germ", "base": "0",
         "coefficients": [
             [["0", "0"], ["0", "1"]], [["0", "1"], ["1", "0"]],
             [["1", "0"], ["0", "0"]]]},
    ]
