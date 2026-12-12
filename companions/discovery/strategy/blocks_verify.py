"""Independent exact admission checks for rational reducing-block certificates.

No import from the block finder or a search-provided commutant basis is used.
"""

from fractions import Fraction
from math import isqrt
import re

MAX_ORDER = 24
MAX_CERTIFIED_COMMUTANT_ORDER = 12
MAX_BITS = 16_384
MAX_WORK = 10_000_000
INPUT_DIGITS = 256
CERT_DIGITS = 4096
PRIMES = frozenset((2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43))
RATIONAL = re.compile(r"(?:0|-?[1-9][0-9]*)(?:/[1-9][0-9]*)?", re.ASCII)


class InvalidBlockCertificate(ValueError):
    """The input or purported proof failed a check."""


class BlockCheckCapacity(InvalidBlockCertificate):
    """The configured exact replay bound was reached."""


def need(condition, reason):
    if not condition:
        raise InvalidBlockCertificate(reason)


def parse_rational(token, digits, checker=None):
    need(type(token) is str and RATIONAL.fullmatch(token),
         "expected a canonical rational string")
    if any(len(part.lstrip("-")) > digits for part in token.split("/")):
        raise BlockCheckCapacity("rational digit limit")
    result = Fraction(token)
    need(str(result) == token, "noncanonical rational")
    if checker is not None:
        checker.intermediate(result)
    return result


def parse_matrix(value, n, digits, checker=None):
    need(type(value) is list and len(value) == n, "incorrect matrix height")
    result = []
    for row in value:
        need(type(row) is list and len(row) == n, "incorrect matrix width")
        result.append([parse_rational(token, digits, checker) for token in row])
    return result


def parse_problem(problem, *, check_metric=True, checker=None):
    expected = {"kind", "dimension", "operators", "metric"}
    need(type(problem) is dict and problem.keys() == expected
         and problem["kind"] == "block_decomposition", "invalid block problem")
    n = problem["dimension"]
    need(type(n) is int and 1 <= n <= MAX_ORDER, "unsupported matrix dimension")
    family = problem["operators"]
    need(type(family) is list and len(family) <= 6, "unsupported operator count")
    metric = parse_matrix(problem["metric"], n, INPUT_DIGITS, checker)
    operators = [parse_matrix(a, n, INPUT_DIGITS, checker) for a in family]
    if check_metric:
        positive_definite(metric, checker if checker is not None else Checker())
    return operators, metric


class Checker:
    def __init__(self, max_work=MAX_WORK, max_bits=MAX_BITS):
        need(type(max_work) is int and 0 <= max_work <= MAX_WORK
             and type(max_bits) is int and 1 <= max_bits <= MAX_BITS,
             "block replay caps outside supported bounds")
        self.max_work = max_work
        self.max_bits = max_bits
        self.arithmetic = 0
        self.peak_bits = 0

    def tick(self, units=1):
        if self.arithmetic + units > self.max_work:
            raise BlockCheckCapacity("block replay work limit")
        self.arithmetic += units

    def observe(self, f):
        width = max(abs(f.numerator).bit_length(), f.denominator.bit_length())
        self.peak_bits = max(self.peak_bits, width)
        if width > self.max_bits:
            raise BlockCheckCapacity("block replay bit limit")
        return f

    def intermediate(self, f):
        self.tick()
        return self.observe(f)

    def dot(self, x, y):
        value = Fraction(0)
        for a, b in zip(x, y, strict=True):
            self.tick()
            if a and b:
                value = self.intermediate(value + self.intermediate(a * b))
        return value

    def product(self, left, right):
        columns = list(zip(*right, strict=True))
        return [[self.dot(row, column) for column in columns] for row in left]


def positive_definite(metric, checker):
    """Exact Schur complement test. Zero pivots reject strict positivity."""
    n = len(metric)
    need(all(metric[i][j] == metric[j][i] for i in range(n) for j in range(i)),
         "metric is not symmetric")
    reduced = [row[:] for row in metric]
    for pivot in range(n):
        diag = reduced[pivot][pivot]
        need(diag > 0, "metric is not positive definite")
        for i in range(pivot + 1, n):
            if reduced[i][pivot]:
                scale = checker.intermediate(reduced[i][pivot] / diag)
                for j in range(pivot + 1, n):
                    if reduced[pivot][j]:
                        correction = checker.intermediate(scale * reduced[pivot][j])
                        reduced[i][j] = checker.intermediate(reduced[i][j] - correction)


def metric_commutant_dimension(operators, metric, checker):
    """Compute the rank of the constraint map a standard-unit image at a time."""
    n = len(metric)
    if n > MAX_CERTIFIED_COMMUTANT_ORDER:
        raise BlockCheckCapacity("commutant replay order limit")
    zero = Fraction(0)
    pivots = {}
    for a in range(n):
        for b in range(n):
            column = {}
            offset = 0
            for matrix in operators:
                checker.tick(2 * n)
                for j, value in enumerate(matrix[b]):
                    if value:
                        column[offset + a * n + j] = value
                for i, row in enumerate(matrix):
                    if row[a]:
                        index = offset + i * n + b
                        value = checker.intermediate(column.get(index, zero) - row[a])
                        if value:
                            column[index] = value
                        else:
                            column.pop(index, None)
                offset += n * n
            checker.tick(n - 1)
            for i in range(b + 1, n):
                if metric[i][a]:
                    column[offset + i * (i - 1) // 2 + b] = metric[i][a]
            for j in range(b):
                if metric[j][a]:
                    column[offset + b * (b - 1) // 2 + j] = -metric[j][a]

            while column:
                lead = min(column)
                witness = pivots.get(lead)
                if witness is None:
                    pivots[lead] = column
                    break
                scale = checker.intermediate(column.pop(lead) / witness[lead])
                for index, value in witness.items():
                    if index != lead:
                        term = checker.intermediate(scale * value)
                        result = checker.intermediate(column.get(index, zero) - term)
                        if result:
                            column[index] = result
                        else:
                            column.pop(index, None)
    return n * n - len(pivots)


def polynomial_value(poly, generator, checker):
    n = len(generator)
    result = [[Fraction(0)] * n for _ in range(n)]
    for coefficient in reversed(poly):
        result = checker.product(generator, result)
        for j in range(n):
            if coefficient:
                result[j][j] = checker.intermediate(result[j][j] + coefficient)
    return result


def strip_mod(poly):
    values = list(poly)
    while values and values[-1] == 0:
        values.pop()
    return values


def irreducible_mod_prime(poly, prime, check):
    """Verify using x^(p^d) = x and the prime divisors of d.

    Q-irreducibility follows for this monic polynomial: this prime does
    not divide its coefficient denominators, and degree is preserved.
    """
    if any(coefficient.denominator % prime == 0 for coefficient in poly):
        return False
    f = [(x.numerator * pow(x.denominator, -1, prime)) % prime for x in poly]
    dimension = len(poly) - 1

    def remainder(a, b):
        a = list(a)
        while len(a) >= len(b) and a:
            shift = len(a) - len(b)
            scale = a[-1] * pow(b[-1], -1, prime) % prime
            for i, z in enumerate(b):
                check.tick()
                a[shift + i] = (a[shift + i] - scale * z) % prime
            a = strip_mod(a)
        return a

    def multiply(left, right):
        if not left or not right:
            return []
        temp = [0] * (len(left) + len(right) - 1)
        for i, a in enumerate(left):
            for j, b in enumerate(right):
                check.tick()
                temp[i + j] = (temp[i + j] + a * b) % prime
        return remainder(strip_mod(temp), f)

    def power(base, exponent):
        result = [1]
        for bit in bin(exponent)[2:]:
            result = multiply(result, result)
            if bit == "1":
                result = multiply(result, base)
        return result

    # Using every proper divisor avoids needing a factorization of the degree.
    for d in range(1, dimension + 1):
        if dimension % d:
            continue
        monom = power([0, 1], prime ** d)
        monom += [0] * max(0, 2 - len(monom))
        monom[1] = (monom[1] - 1) % prime
        differ = strip_mod(monom)
        if d == dimension:
            return not differ
        a, b = f, differ
        while b:
            a, b = b, remainder(a, b)
        if len(a) != 1:
            return False
    return False


def verify_leaf(disposition, operators, metric, checker):
    need(type(disposition) is dict, "malformed leaf certificate")
    kind = disposition.get("kind")
    if kind == "open":
        need(disposition.keys() == {"kind"}, "malformed open leaf")
        return False
    if kind == "scalar_commutant":
        need(disposition.keys() == {"kind"}, "malformed scalar-commutant leaf")
        need(metric_commutant_dimension(operators, metric, checker) == 1,
             "metric-adjoint commutant contains more than the scalars")
        return True
    need(kind == "irreducible_extension" and disposition.keys() ==
         {"kind", "prime", "generator", "minpoly"}, "unrecognized leaf kind")
    n = len(metric)
    raw_polynomial = disposition["minpoly"]
    need(type(raw_polynomial) is list and 3 <= len(raw_polynomial) <= n + 1,
         "incorrect candidate minimal polynomial degree")
    f = [parse_rational(v, CERT_DIGITS, checker) for v in raw_polynomial]
    need(f[-1] == 1, "minimal polynomial is not monic")
    prime = disposition["prime"]
    if prime is None:
        need(len(f) == 3, "a quadratic is required for the discriminant proof")
        discriminant = checker.intermediate(f[1] ** 2 - 4 * f[0])
        square = (discriminant >= 0
                  and isqrt(discriminant.numerator) ** 2 == discriminant.numerator
                  and isqrt(discriminant.denominator) ** 2 == discriminant.denominator)
        need(not square, "the claimed irreducible quadratic splits over Q")
    else:
        need(type(prime) is int and prime in PRIMES, "unsupported prime")
        need(irreducible_mod_prime(f, prime, checker), "no irreducibility at supplied prime")
    generator = parse_matrix(disposition["generator"], n, CERT_DIGITS, checker)
    adjoint_product = checker.product(metric, generator)
    need(adjoint_product == list(map(list, zip(*adjoint_product, strict=True))),
         "generator is not metric-self-adjoint")
    for a in operators:
        need(checker.product(generator, a) == checker.product(a, generator),
             "generator does not commute with the supplied operators")
    need(not any(any(row) for row in polynomial_value(f, generator, checker)),
         "generator is not annihilated by the supplied polynomial")
    need(metric_commutant_dimension(operators, metric, checker) == len(f) - 1,
         "powers do not account for the whole metric-adjoint commutant")
    return True


def verify(problem, cert, *, max_work=MAX_WORK, max_bits=MAX_BITS, track=None):
    """Verify a reducing basis and return only independently justified claims."""
    checker = Checker(max_work, max_bits)
    if track is not None:
        track(lambda: (checker.arithmetic, checker.peak_bits))
    operators, metric = parse_problem(problem, checker=checker)
    n = problem["dimension"]
    need(type(cert) is dict and cert.keys() ==
         {"basis", "inverse", "sizes", "reduced", "leaf_dispositions"},
         "invalid block certificate fields")
    basis = parse_matrix(cert["basis"], n, CERT_DIGITS, checker)
    inverse = parse_matrix(cert["inverse"], n, CERT_DIGITS, checker)
    sizes = cert["sizes"]
    need(type(sizes) is list and 1 <= len(sizes) <= n
         and all(type(k) is int and 1 <= k <= n for k in sizes)
         and sum(sizes) == n, "invalid block sizes")
    groups = [i for i, size in enumerate(sizes) for _ in range(size)]
    dispositions = cert["leaf_dispositions"]
    need(type(dispositions) is list and len(dispositions) in (0, len(sizes)),
         "leaf proofs must be absent or present for each block")
    reduced = cert["reduced"]
    need(type(reduced) is list and len(reduced) == len(operators),
         "operator count mismatch")
    reduced = [parse_matrix(r, n, CERT_DIGITS, checker) for r in reduced]
    identity = [[Fraction(i == j) for j in range(n)] for i in range(n)]
    need(checker.product(inverse, basis) == identity
         and checker.product(basis, inverse) == identity, "basis inverse does not match")

    def has_cross_entries(matrix):
        return any(matrix[i][j] for i in range(n) for j in range(n)
                   if groups[i] != groups[j])

    # The metric transforms by congruence, not similarity.
    gram = checker.product(list(map(list, zip(*basis, strict=True))),
                           checker.product(metric, basis))
    need(not has_cross_entries(gram), "blocks are not metric-orthogonal")
    for original, transformed in zip(operators, reduced, strict=True):
        need(not has_cross_entries(transformed), "claimed reducing sectors interact")
        need(checker.product(original, basis) == checker.product(basis, transformed),
             "original operator is not reconstructed by its blocks")
    offset = 0
    proven_leaves = []
    for i, proof in enumerate(dispositions):
        end = offset + sizes[i]

        def block(matrix):
            return [row[offset:end] for row in matrix[offset:end]]

        if verify_leaf(proof, [block(r) for r in reduced], block(gram), checker):
            proven_leaves.append(i)
        offset = end
    return {"rank": n, "block_count": len(sizes), "sizes": list(sizes),
            "irreducible_leaves": proven_leaves,
            "closed": len(proven_leaves) == len(sizes),
            "proper_reduction": len(sizes) > 1,
            "metric_orthogonally_irreducible_over_Q": len(sizes) == 1 and proven_leaves == [0],
            "check_operations": checker.arithmetic, "verify_work": checker.arithmetic,
            "verify_peak_bits": checker.peak_bits}
