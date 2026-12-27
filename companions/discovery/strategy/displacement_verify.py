"""Independent exact replay for structured and plain rational solves."""

from fractions import Fraction
from math import isqrt
import re

MAX_ORDER = 64
MAX_BITS = 16384
MAX_REPLAY_WORK = 2_000_000
MAX_INPUT_DIGITS = 256
MAX_PROOF_DIGITS = 4096
ZERO, ONE = Fraction(0), Fraction(1)
RATIONAL = re.compile(r"(?:0|-?[1-9][0-9]*)(?:/[1-9][0-9]*)?\Z")


class VerificationCapacity(ValueError):
    """The verifier exhausted its own capacity. No proof was admitted."""


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def fields(obj, *expected):
    need(type(obj) is dict and obj.keys() == set(expected), "unexpected proof fields")


def number(text, digits, *, meter=None):
    if type(text) is str and digits >= 1 and text in ("0", "1"):
        q = ONE if text == "1" else ZERO
        if meter is not None:
            meter.tick()
            meter.observe(q)
        return q
    need(type(text) is str and len(text) <= 2 * digits + 2 and
         RATIONAL.fullmatch(text) is not None, "expected a bounded rational string")
    need(all(len(part.lstrip("-")) <= digits for part in text.split("/")),
         "rational has too many digits")
    q = Fraction(text)
    need(str(q) == text, "noncanonical rational")
    if meter is not None:
        meter.tick()
        meter.observe(q)
    return q


def vector(values, size, digits=MAX_PROOF_DIGITS, *, meter=None):
    need(type(values) is list and len(values) == size, "wrong vector extent")
    return [number(v, digits, meter=meter) for v in values]


def parse_problem(problem, *, meter=None):
    fields(problem, "kind", "dimension", "matrix", "rhs")
    need(problem["kind"] == "linear_solve", "unsupported problem kind")
    n = problem["dimension"]
    need(type(n) is int and 1 <= n <= MAX_ORDER, "order outside displacement profile")
    if meter is not None:
        meter.tick()
        meter.observe(n)
    matrix = problem["matrix"]
    need(type(matrix) is list and len(matrix) == n, "wrong matrix extent")
    a = [vector(row, n, MAX_INPUT_DIGITS, meter=meter) for row in matrix]
    return a, vector(problem["rhs"], n, MAX_INPUT_DIGITS, meter=meter)


class Replay:
    def __init__(self, max_work, max_bits):
        need(type(max_work) is int and 0 <= max_work <= MAX_REPLAY_WORK and
             type(max_bits) is int and 1 <= max_bits <= MAX_BITS,
             "displacement verifier budget outside supported bounds")
        self.max_work = max_work
        self.max_bits = max_bits
        self.work = 0
        self.peak_bits = 0

    def tick(self, count=1):
        if self.work + count > self.max_work:
            raise VerificationCapacity("displacement verifier operation limit")
        self.work += count

    def observe(self, a):
        if type(a) is int:
            bits = abs(a).bit_length()
        else:
            bits = max(abs(a.numerator).bit_length(), a.denominator.bit_length())
        self.peak_bits = max(self.peak_bits, bits)
        if bits > self.max_bits:
            raise VerificationCapacity("displacement verifier rational width")
        return a

    def add(self, a, b):
        self.tick()
        return self.observe(a + b if a and b else a or b)

    def sub(self, a, b):
        self.tick()
        return self.observe(a - b if b else a)

    def mul(self, a, b):
        self.tick()
        return self.observe(a * b if a and b else ZERO)

    def div(self, a, b):
        self.tick()
        return self.observe(a / b)

    def dot(self, row, values):
        total = ZERO
        for a, b in zip(row, values, strict=True):
            if a and b:
                total = self.add(total, self.mul(a, b))
            else:
                # Both factors have already passed the vector width check.
                # The product is zero and the partial sum is unchanged.
                self.tick()
                self.tick()
        return total


def modular_nonzero(matrix, p, meter):
    need(type(p) is int and 2 <= p <= 1_000_003, "bad or unsupported certificate prime")
    meter.observe(p)
    for divisor in range(2, isqrt(p) + 1):
        meter.tick()
        need(p % divisor != 0, "bad or unsupported certificate prime")
    n = len(matrix)
    mod = []
    for row in matrix:
        out = []
        for v in row:
            need(v.denominator % p != 0, "denominator vanishes modulo prime")
            meter.tick(3)
            product = meter.observe((v.numerator % p) * pow(v.denominator, -1, p))
            out.append(product % p)
        mod.append(out)
    meter.observe(p - 1)
    for k in range(n):
        pivot = next((i for i in range(k, n) if mod[i][k]), None)
        need(pivot is not None, "modular uniqueness witness is singular")
        mod[k], mod[pivot] = mod[pivot], mod[k]
        inv = pow(mod[k][k], -1, p)
        meter.tick()
        for i in range(k + 1, n):
            if not mod[i][k]:
                continue
            ratio = meter.observe(mod[i][k] * inv) % p
            meter.tick(2)
            for j in range(k + 1, n):
                product = meter.observe(ratio * mod[k][j])
                mod[i][j] = meter.observe(mod[i][j] - product) % p
                meter.tick(3)


def determinant(matrix, budget):
    m = [row[:] for row in matrix]
    n = len(m)
    value = Fraction(1)
    for j in range(n):
        pivot = next((i for i in range(j, n) if m[i][j]), None)
        if pivot is None:
            return Fraction(0)
        if pivot != j:
            m[j], m[pivot] = m[pivot], m[j]
            value = -value
        a = m[j][j]
        value = budget.mul(value, a)
        for i in range(j + 1, n):
            if not m[i][j]:
                continue
            ratio = budget.div(m[i][j], a)
            for k in range(j + 1, n):
                m[i][k] = budget.sub(m[i][k], budget.mul(ratio, m[j][k]))
    return value


def check_uniqueness(matrix, cert, meter):
    need(type(cert) is dict, "malformed uniqueness evidence")
    kind = cert.get("kind")
    if kind == "strict-diagonal-dominance":
        fields(cert, "kind")
        for i, row in enumerate(matrix):
            off = Fraction(0)
            for j, q in enumerate(row):
                if i != j:
                    off = meter.add(off, abs(q))
            need(abs(row[i]) > off, "matrix is not strictly row diagonally dominant")
    elif kind == "prime":
        fields(cert, "kind", "prime")
        modular_nonzero(matrix, cert["prime"], meter)
    elif kind == "determinant":
        fields(cert, "kind", "value")
        witness = number(cert["value"], MAX_PROOF_DIGITS, meter=meter)
        need(witness != 0 and determinant(matrix, meter) == witness,
             "wrong nonzero determinant witness")
    else:
        raise ValueError("unsupported uniqueness mode")
    return kind


def permutation(values, size, meter):
    need(type(values) is list and len(values) == size and
         all(type(i) is int and 0 <= i < size for i in values) and
         len(set(values)) == size, "invalid coordinate order")
    for i in values:
        meter.tick()
        meter.observe(i)
    return values


def two_generators(values, n, meter):
    need(type(values) is list and len(values) == 2, "expected two shift displacement columns")
    return [vector(col, n, meter=meter) for col in values]


def check_shift(a, cert, meter):
    """Check a Sylvester identity for Z_0 T - T Z_1, T=A after coordinate reorder."""
    fields(cert, "family", "solution", "row_order", "column_order", "diagonals",
           "u", "v", "uniqueness")
    n = len(a)
    row = permutation(cert["row_order"], n, meter)
    col = permutation(cert["column_order"], n, meter)
    if cert["family"] == "toeplitz":
        need(row == list(range(n)) and col == row, "direct Toeplitz order was changed")
    elif cert["family"] == "hankel":
        need(row == list(range(n)) and col == row[::-1], "Hankel reversal was changed")
    t = [[a[i][j] for j in col] for i in row]
    diagonals = vector(cert["diagonals"], 2 * n - 1, meter=meter)
    u = two_generators(cert["u"], n, meter)
    v = two_generators(cert["v"], n, meter)
    for i in range(n):
        for j in range(n):
            need(t[i][j] == diagonals[i - j + n - 1], "reordered matrix is not Toeplitz")
            shift_product = meter.sub(t[i - 1][j] if i else ZERO,
                                      t[i][(j + 1) % n])
            product = meter.add(meter.mul(u[0][i], v[0][j]), meter.mul(u[1][i], v[1][j]))
            need(product == shift_product, "shift displacement identity fails")
    return check_uniqueness(t, cert["uniqueness"], meter)


def check_cauchy(a, cert, meter):
    fields(cert, "family", "solution", "row_nodes", "column_nodes", "row_weights", "column_weights")
    n = len(a)
    x = vector(cert["row_nodes"], n, meter=meter)
    y = vector(cert["column_nodes"], n, meter=meter)
    u = vector(cert["row_weights"], n, meter=meter)
    v = vector(cert["column_weights"], n, meter=meter)
    need(len(set(x)) == n and len(set(y)) == n and not (set(x) & set(y)),
         "Cauchy axes must be separately distinct and disjoint")
    need(all(u) and all(v), "Cauchy weights must be nonzero")
    for i, row in enumerate(a):
        for j, q in enumerate(row):
            aij = meter.mul(meter.sub(x[i], y[j]), q)
            need(aij == meter.mul(u[i], v[j]), "diagonal displacement identity fails")


def verify(problem, cert, *, max_work=MAX_REPLAY_WORK, max_bits=MAX_BITS, track=None):
    """Replay the unique solve against the original rational system."""
    meter = Replay(max_work, max_bits)
    if track is not None:
        track(lambda: (meter.work, meter.peak_bits))
    a, b = parse_problem(problem, meter=meter)
    need(type(cert) is dict, "certificate must be an object")
    family = cert.get("family")
    solution = vector(cert.get("solution"), len(a), meter=meter)
    if family == "scaled-cauchy":
        check_cauchy(a, cert, meter)
        uniqueness = "distinct axes and nonzero weights"
    elif family in ("toeplitz", "hankel", "permuted-toeplitz"):
        uniqueness = check_shift(a, cert, meter)
    elif family in ("fraction-free", "dixon"):
        fields(cert, "family", "solution", "uniqueness")
        uniqueness = check_uniqueness(a, cert["uniqueness"], meter)
    else:
        raise ValueError("unsupported solve certificate family")
    need(all(meter.dot(row, solution) == q for row, q in zip(a, b, strict=True)),
         "solution fails the original equations")
    return {"family": family, "unique": True, "solution": [str(q) for q in solution],
            "uniqueness": uniqueness, "work": meter.work, "peak_bits": meter.peak_bits}
