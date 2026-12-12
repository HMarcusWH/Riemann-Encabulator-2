"""Discover common rational reducing blocks by the metric-adjoint commutant."""

from fractions import Fraction
from itertools import product
from math import gcd, isqrt, lcm

from discover import Span

from . import blocks_verify

ZERO = Fraction(0)
ONE = Fraction(1)

# Explicit search bounds. An unsuccessful bounded search is not an obstruction.
COMMUTANT_LIMIT = 12
DIVISOR_VALUE_LIMIT = 40_000
INTERPOLATION_TRIAL_LIMIT = 2_500
SAMPLE_POINTS = (0, 1, -1, 2, -2, 3, -3, 4, -4, 5, -5, 6, -6)
PRIMES = (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43)


def identity(dimension):
    return [[ONE if i == j else ZERO for j in range(dimension)]
            for i in range(dimension)]


def transpose(matrix):
    return [list(column) for column in zip(*matrix, strict=True)]


def dot(left, right, budget):
    value = ZERO
    for a, b in zip(left, right, strict=True):
        if a and b:
            value = budget.add(value, budget.mul(a, b))
    return value


def multiply(left, right, budget):
    columns = transpose(right)
    return [[dot(row, column, budget) for column in columns] for row in left]


def independent_rows(rows, width, budget):
    """Streaming echelon basis with ascending pivots and normalized pivots."""
    pivots = []
    basis = []
    for row in rows:
        budget.tick()
        current = list(row)
        for pivot, witness in sorted(zip(pivots, basis, strict=True)):
            scalar = current[pivot]
            if scalar:
                for j in range(pivot, width):
                    if witness[j]:
                        current[j] = budget.sub(current[j], budget.mul(scalar, witness[j]))
        pivot = next((j for j, value in enumerate(current) if value), None)
        if pivot is None:
            continue
        lead = current[pivot]
        current = [budget.div(x, lead) if x else ZERO for x in current]
        pivots.append(pivot)
        basis.append(current)
        if len(pivots) == width:
            break
    return sorted(zip(pivots, basis, strict=True))


def inverse(matrix, budget):
    n = len(matrix)
    rows = [a + b for a, b in zip(matrix, identity(n), strict=True)]
    echelon = independent_rows(rows, 2 * n, budget)
    if [pivot for pivot, _ in echelon] != list(range(n)):
        raise ValueError("basis is singular")
    result = [None] * n
    for pivot, row in reversed(echelon):
        right = row[n:]
        for j in range(pivot + 1, n):
            if row[j]:
                right = [budget.sub(v, budget.mul(row[j], w))
                         for v, w in zip(right, result[j], strict=True)]
        result[pivot] = right
    return result


class SparseEchelon:
    """Pivot-indexed elimination with compact storage for actual fill-in."""

    def __init__(self, budget, width):
        self.budget = budget
        self.width = width
        self.rows = {}

    @staticmethod
    def entries(pivot, row):
        if type(row) is dict:
            return row.items()
        return ((pivot + i, value) for i, value in enumerate(row) if value)

    def add(self, row):
        work = self.budget
        work.tick()
        current = dict(row)
        while current:
            pivot = min(current)
            lead = current[pivot]
            witness = self.rows.get(pivot)
            if witness is None:
                normalized = {j: work.div(value, lead) for j, value in sorted(current.items())}
                # A densely occupied tail is smaller as indexed slots than as
                # a dictionary. Sparse rows keep only their nonzeros.
                trailing = self.width - pivot
                if len(normalized) >= 8 and 2 * len(normalized) >= trailing:
                    work.tick(trailing)
                    self.rows[pivot] = tuple(normalized.get(j, ZERO) for j in range(pivot, self.width))
                else:
                    self.rows[pivot] = normalized
                return True
            for j, value in self.entries(pivot, witness):
                changed = work.sub(current.get(j, ZERO), work.mul(lead, value))
                if changed:
                    current[j] = changed
                else:
                    current.pop(j, None)
        return False

    def null_basis(self):
        vectors = []
        echelon = sorted(self.rows.items(), reverse=True)
        for free in range(self.width):
            if free in self.rows:
                continue
            vector = [ZERO] * self.width
            vector[free] = ONE
            for pivot, row in echelon:
                pairing = ZERO
                for j, value in self.entries(pivot, row):
                    if vector[j]:
                        pairing = self.budget.add(pairing, self.budget.mul(value, vector[j]))
                vector[pivot] = -pairing
            vectors.append(vector)
        return vectors


def commute_rows(operators, metric, budget):
    """Stream sparse scalar equations for XA = AX and GX = (GX)^T."""
    n = len(metric)

    def store(row, index, value):
        if not value:
            return
        if index in row:
            value = budget.add(row[index], value)
        if value:
            row[index] = value
        else:
            del row[index]

    for operator in operators:
        for i in range(n):
            for j in range(n):
                budget.tick(2 * n)
                row = {}
                for k in range(n):
                    store(row, n * i + k, operator[k][j])
                    store(row, n * k + j, -operator[i][k])
                if row:
                    yield row
    for i in range(n):
        for j in range(i):
            budget.tick(2 * n)
            row = {}
            for k in range(n):
                store(row, n * k + j, metric[i][k])
                store(row, n * k + i, -metric[j][k])
            if row:
                yield row


def flatten(matrix):
    return [entry for row in matrix for entry in row]


def reshape(vector, width):
    return [vector[i:i + width] for i in range(0, len(vector), width)]


def minimal_polynomial(matrix, budget):
    """The first linear relation among I, X, ..., X^n."""
    n = len(matrix)
    current = identity(n)
    powers = [current]
    span = Span(n * n, budget)
    span.insert(flatten(current))
    for _ in range(n):
        current = multiply(current, matrix, budget)
        independent, coordinates = span.insert_with_coordinates(flatten(current))
        if not independent:
            return [-x for x in coordinates] + [ONE], powers
        powers.append(current)
    raise ArithmeticError("Cayley-Hamilton bound contradicted")


def trim(poly):
    size = len(poly)
    while size and not poly[size - 1]:
        size -= 1
    return poly[:size]


def poly_sub(left, right, budget):
    result = list(left) + [ZERO] * max(0, len(right) - len(left))
    for k, value in enumerate(right):
        if value:
            result[k] = budget.sub(result[k], value)
    return trim(result)


def poly_multiply(left, right, budget):
    if not left or not right:
        return []
    result = [ZERO] * (len(left) + len(right) - 1)
    for i, a in enumerate(left):
        for j, b in enumerate(right):
            if a and b:
                result[i + j] = budget.add(result[i + j], budget.mul(a, b))
    return trim(result)


def poly_divmod(dividend, divisor, budget):
    result = [ZERO] * max(0, len(dividend) - len(divisor) + 1)
    remainder = list(dividend)
    while len(remainder) >= len(divisor):
        j = len(remainder) - len(divisor)
        ratio = budget.div(remainder[-1], divisor[-1])
        result[j] = ratio
        for k, value in enumerate(divisor):
            if value:
                remainder[k + j] = budget.sub(remainder[k + j], budget.mul(ratio, value))
        remainder = trim(remainder)
    return trim(result), remainder


def bezout_projector(left, right, budget):
    """Produce e with e = 1 mod left and e = 0 mod right."""
    a, b = left, right
    before, after = [], [ONE]
    while b:
        quotient, remain = poly_divmod(a, b, budget)
        a, b = b, remain
        before, after = after, poly_sub(before, poly_multiply(after, quotient, budget), budget)
    if len(a) != 1:
        return None
    scale = [budget.div(x, a[0]) for x in before]
    return poly_multiply(scale, right, budget)


def value(poly, point, budget):
    result = ZERO
    for coefficient in reversed(poly):
        result = budget.add(budget.mul(result, point), coefficient)
    return result


def signed_divisors(value, budget):
    positive = []
    for i in range(1, isqrt(value) + 1):
        budget.tick()
        if value % i == 0:
            positive.append(i)
            if i * i != value:
                positive.append(value // i)
    return tuple(Fraction(v) for i in sorted(positive) for v in (i, -i))


def lagrange_weights(points, budget):
    weights = []
    for p in points:
        polynomial = [ONE]
        denominator = ONE
        for q in points:
            if p != q:
                polynomial = poly_multiply(polynomial, [-q, ONE], budget)
                denominator = budget.mul(denominator, budget.sub(p, q))
        weights.append([budget.div(x, denominator) for x in polynomial])
    return transpose(weights)


def primitive(poly, budget):
    denominator = 1
    for x in poly:
        budget.tick()
        denominator = lcm(denominator, x.denominator)
        budget.observe(Fraction(denominator))
    coefficients = [budget.mul(x, Fraction(denominator)) for x in poly]
    content = gcd(*(int(x) for x in coefficients))
    return [budget.div(x, Fraction(content)) for x in coefficients]


def proper_factor(poly, budget):
    """Find a proper Q-factor through bounded exact Kronecker interpolation.

    A primitive Z[x] divisor has integer values dividing those of the input.
    Enumerate small value tuples, interpolate, and confirm actual divisibility.
    A miss is explicitly inconclusive.
    """
    if len(poly) <= 2:
        return None
    if len(poly) == 3:
        root = square_root_discriminant(poly, budget)
        if root is None:
            return None
        top = budget.add(poly[1], root)
        bottom = budget.sub(poly[1], root)
        return ([budget.div(top, Fraction(2)), ONE],
                [budget.div(bottom, Fraction(2)), ONE])
    whole = primitive(poly, budget)
    samples = []
    for point in map(Fraction, SAMPLE_POINTS):
        sample = value(whole, point, budget)
        if not sample:
            factor = [-point, ONE]
            quotient, remainder = poly_divmod(poly, factor, budget)
            if not remainder and len(quotient) > 1:
                return factor, quotient
        elif abs(sample) <= DIVISOR_VALUE_LIMIT:
            samples.append((point, signed_divisors(abs(int(sample)), budget)))

    samples.sort(key=lambda t: len(t[1]))
    for degree in range(1, (len(poly) - 1) // 2 + 1):
        if len(samples) < degree + 1:
            break
        chosen = samples[:degree + 1]
        weights = lagrange_weights([t[0] for t in chosen], budget)
        attempted = set()
        # A divisor and its negative have identical monic normal forms.
        positive = tuple(v for v in chosen[0][1] if v > 0)
        for values in product(positive, *(t[1] for t in chosen[1:])):
            if len(attempted) >= INTERPOLATION_TRIAL_LIMIT:
                break
            budget.tick()
            candidate = [dot(row, values, budget) for row in weights]
            if not candidate[-1] or any(x.denominator != 1 for x in candidate):
                continue
            normalized = tuple(budget.div(x, candidate[-1]) for x in candidate)
            if normalized in attempted:
                continue
            attempted.add(normalized)
            quotient, remainder = poly_divmod(poly, normalized, budget)
            if not remainder and len(quotient) > 1:
                return list(normalized), quotient
    return None


def square_root_discriminant(poly, budget):
    b2 = budget.mul(poly[1], poly[1])
    ac4 = budget.mul(Fraction(4), poly[0])
    discriminant = budget.sub(b2, ac4)
    if discriminant < 0:
        return None
    budget.tick()
    numerator = isqrt(discriminant.numerator)
    denominator = isqrt(discriminant.denominator)
    if numerator ** 2 != discriminant.numerator or denominator ** 2 != discriminant.denominator:
        return None
    return budget.observe(Fraction(numerator, denominator))


def finite_factor_test(poly, prime, budget):
    """Bounded generator screen by square-free Frobenius divisibility."""
    if any(x.denominator % prime == 0 for x in poly):
        return False

    def reduce_polys(a, b):
        a = list(a)
        while len(a) >= len(b) and a:
            lead = a[-1] * pow(b[-1], -1, prime) % prime
            offset = len(a) - len(b)
            for i, x in enumerate(b):
                budget.tick()
                a[offset + i] = (a[offset + i] - lead * x) % prime
            a = trim(a)
        return a

    def modular_product(a, b):
        temp = [0] * max(0, len(a) + len(b) - 1)
        for i, x in enumerate(a):
            for j, y in enumerate(b):
                budget.tick()
                temp[i + j] = (temp[i + j] + x * y) % prime
        return reduce_polys(trim(temp), f)

    f = [(x.numerator * pow(x.denominator, -1, prime)) % prime for x in poly]
    xpoly = [0, 1]
    power = xpoly
    degree = len(poly) - 1
    for period in range(1, degree + 1):
        accum = [1]
        base = power
        exponent = prime
        while exponent:
            if exponent & 1:
                accum = modular_product(accum, base)
            exponent >>= 1
            if exponent:
                base = modular_product(base, base)
        power = accum
        difference = trim([((power[i] if i < len(power) else 0) - (i == 1)) % prime
                           for i in range(max(2, len(power)))])
        if period <= degree // 2:
            a, b = f, difference
            while b:
                a, b = b, reduce_polys(a, b)
            if len(a) > 1:
                return False
    return not difference


def operator_candidates(basis, n, budget):
    for vector in basis:
        if any(value for k, value in enumerate(vector) if k % (n + 1)):
            yield reshape(vector, n)
        elif any(vector[i * (n + 1)] != vector[0] for i in range(1, n)):
            yield reshape(vector, n)
    if len(basis) > 2:
        for phase in (1, 2):
            weights = [Fraction((i + 1) ** phase) for i in range(len(basis))]
            summed = [dot(weights, column, budget) for column in transpose(basis)]
            yield reshape(summed, n)


def evaluate_matrix_poly(polynomial, powers, budget):
    flat_columns = transpose([flatten(q) for q in powers[:len(polynomial)]])
    return reshape([dot(polynomial, column, budget) for column in flat_columns],
                   len(powers[0]))


def block_diagonal_frame(projector, budget):
    """Build coordinates of both projector images without an algebraic root."""
    n = len(projector)
    complement = [[budget.sub(ONE if i == j else ZERO, entry)
                   for j, entry in enumerate(row)] for i, row in enumerate(projector)]
    keep = [pivot for pivot, _ in independent_rows(projector, n, budget)]
    drop = [pivot for pivot, _ in independent_rows(complement, n, budget)]
    if not keep or not drop or len(keep) + len(drop) != n:
        raise ArithmeticError("projector is not a proper direct sum")
    basis = [[left[i] for i in keep] + [right[j] for j in drop]
             for left, right in zip(projector, complement, strict=True)]
    return basis, len(keep)


def find_split(operators, metric, budget):
    n = len(metric)
    commutant = SparseEchelon(budget, n * n)
    for row in commute_rows(operators, metric, budget):
        commutant.add(row)
    vectors = commutant.null_basis()
    if len(vectors) == 1:
        return None, {"kind": "scalar_commutant"}
    for candidate in operator_candidates(vectors, n, budget):
        poly, powers = minimal_polynomial(candidate, budget)
        if len(poly) < 3:
            continue
        if len(poly) - 1 == len(vectors):
            if len(poly) == 3:
                prime = None
                obstruction = square_root_discriminant(poly, budget) is None
            else:
                prime = next((p for p in PRIMES if finite_factor_test(poly, p, budget)), None)
                obstruction = prime is not None
            if obstruction:
                return None, {"kind": "irreducible_extension", "prime": prime,
                              "generator": encode_matrix(candidate),
                              "minpoly": [str(x) for x in poly]}
        factor_pair = proper_factor(poly, budget)
        if factor_pair is not None:
            lift = bezout_projector(*factor_pair, budget)
            if lift is not None:
                projector = evaluate_matrix_poly(lift, powers, budget)
                return block_diagonal_frame(projector, budget), None
    return None, {"kind": "open"}


def recursively_discover(operators, metric, budget):
    n = len(metric)
    split, disposition = find_split(operators, metric, budget)
    if split is None:
        return identity(n), [n], [disposition]
    frame, selected = split
    left = list(range(selected))
    right = list(range(selected, n))
    to_frame = inverse(frame, budget)
    transformed = [multiply(multiply(to_frame, a, budget), frame, budget)
                   for a in operators]
    gram = multiply(multiply(transpose(frame), metric, budget), frame, budget)

    def cut(matrix, indices):
        return [[matrix[i][j] for j in indices] for i in indices]

    bases = []
    sizes = []
    dispositions = []
    for indices in (left, right):
        smaller = [cut(a, indices) for a in transformed]
        metric_block = cut(gram, indices)
        subbasis, dims, leaves = recursively_discover(smaller, metric_block, budget)
        section = [[row[i] for i in indices] for row in frame]
        bases.append(multiply(section, subbasis, budget))
        sizes.extend(dims)
        dispositions.extend(leaves)
    return [a + b for a, b in zip(*bases, strict=True)], sizes, dispositions


def encode_matrix(matrix):
    return [[str(entry) for entry in row] for row in matrix]


def check_positive_metric(metric, budget):
    """Meter the SPD applicability check used by the search."""
    n = len(metric)
    if metric != transpose(metric):
        raise ValueError("metric is not symmetric")
    remainder = [row[:] for row in metric]
    for k in range(n):
        budget.tick()
        diagonal = remainder[k][k]
        if diagonal <= 0:
            raise ValueError("metric is not positive definite")
        for i in range(k + 1, n):
            if remainder[i][k]:
                ratio = budget.div(remainder[i][k], diagonal)
                for j in range(k + 1, n):
                    if remainder[k][j]:
                        term = budget.mul(ratio, remainder[k][j])
                        remainder[i][j] = budget.sub(remainder[i][j], term)


def propose(problem, budget):
    """Return a candidate evidence object for the caller's original problem."""
    operators, metric = blocks_verify.parse_problem(problem, check_metric=False)
    n = problem["dimension"]
    if n > COMMUTANT_LIMIT:
        raise ValueError(f"commutant construction supports dimension at most {COMMUTANT_LIMIT}")
    for matrix in [metric, *operators]:
        for row in matrix:
            for entry in row:
                budget.observe(entry)
    check_positive_metric(metric, budget)
    basis, sizes, leaves = recursively_discover(operators, metric, budget)
    to_basis = inverse(basis, budget)
    reduced = [encode_matrix(multiply(multiply(to_basis, a, budget), basis, budget))
               for a in operators]
    return {"basis": encode_matrix(basis), "inverse": encode_matrix(to_basis),
            "sizes": sizes, "reduced": reduced, "leaf_dispositions": leaves}
