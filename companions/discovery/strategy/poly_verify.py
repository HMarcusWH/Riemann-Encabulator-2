"""Independent replay for abstract rational polynomial lumping certificates."""

from fractions import Fraction
import re
from time import perf_counter_ns


ZERO = Fraction(0)
ONE = Fraction(1)
MAX_DIMENSION = 24
MAX_DEGREE = 12
MAX_INPUT_TERMS = 3_072
MAX_CERT_TERMS = 6_144
MAX_INTERMEDIATE_TERMS = 60_000
MAX_WORK = 6_000_000
MAX_WIDTH = 12_288
RATIONAL = re.compile(r"(?:0|-?[1-9][0-9]*)(?:/[1-9][0-9]*)?\Z", re.ASCII)


class VerificationCapacity(ValueError):
    """Replay exhausted its declared limits and did not decide the claim."""


def require(condition, message):
    if not condition:
        raise ValueError(message)


def is_int(value, lo, hi):
    return type(value) is int and lo <= value <= hi


def fraction(value, digits):
    require(type(value) is str and RATIONAL.fullmatch(value),
            "expected a canonical rational string")
    if any(len(part.lstrip("-")) > digits for part in value.split("/")):
        raise VerificationCapacity("rational digit cap")
    q = Fraction(value)
    require(str(q) == value, "noncanonical fraction")
    return q


def rows(value, height, width, digits):
    require(type(value) is list and len(value) == height, "wrong matrix height")
    out = []
    for row in value:
        require(type(row) is list and len(row) == width, "wrong matrix width")
        out.append([fraction(q, digits) for q in row])
    return out


def monomial(exponent, dimension, degree=MAX_DEGREE):
    require(type(exponent) is list and len(exponent) == dimension
            and all(is_int(k, 0, degree) for k in exponent)
            and sum(exponent) <= degree, "invalid or out-of-range exponent")
    return tuple(exponent)


def parse_polynomials(polynomials, count, dimension, digits, term_limit):
    require(type(polynomials) is list and len(polynomials) == count,
            "wrong number of polynomial coordinates")
    seen = 0
    result = []
    for terms in polynomials:
        require(type(terms) is list, "terms must be a list")
        seen += len(terms)
        if seen > term_limit:
            raise VerificationCapacity("input polynomial term cap")
        polynomial = {}
        for term in terms:
            require(type(term) is dict and term.keys() == {"exp", "coef"},
                    "invalid polynomial term")
            exponent = monomial(term["exp"], dimension)
            q = fraction(term["coef"], digits)
            require(q and exponent not in polynomial,
                    "zero or duplicate sparse polynomial term")
            polynomial[exponent] = q
        result.append(polynomial)
    return result


def parse_problem(problem):
    require(type(problem) is dict and problem.keys() ==
            {"kind", "dimension", "vector_field", "outputs"}
            and problem["kind"] == "polynomial", "invalid polynomial problem fields")
    n = problem["dimension"]
    require(is_int(n, 1, MAX_DIMENSION), "unsupported polynomial dimension")
    require(type(problem["outputs"]) is list and len(problem["outputs"]) <= MAX_DIMENSION,
            "too many output rows")
    fields = parse_polynomials(problem["vector_field"], n, n, 256, MAX_INPUT_TERMS)
    outputs = rows(problem["outputs"], len(problem["outputs"]), n, 256)
    return n, fields, outputs


class ReplayMeter:
    """Bound verification work independently of the discovery engine."""

    def __init__(self, maximum=MAX_WORK, bits=MAX_WIDTH):
        require(is_int(maximum, 0, MAX_WORK) and is_int(bits, 1, MAX_WIDTH),
                "replay resource limits outside supported bounds")
        self.ops = 0
        self.max_work = maximum
        self.max_width = bits
        self.peak_bits = 0
        self.max_terms = 0

    def step(self, units=1):
        if self.ops + units > self.max_work:
            raise VerificationCapacity("polynomial replay work cap")
        self.ops += units

    def record(self, value):
        width = max(value.numerator.bit_length(), value.denominator.bit_length())
        self.peak_bits = max(self.peak_bits, width)
        if width > self.max_width:
            raise VerificationCapacity("polynomial replay width cap")
        return value

    def multiply(self, a, b):
        self.step()
        return self.record(a * b)

    def add(self, a, b):
        self.step()
        return self.record(a + b)

    def insert(self, polynomial, mon, value):
        q = self.add(polynomial.get(mon, ZERO), value)
        if q:
            polynomial[mon] = q
            size = len(polynomial)
            if size > MAX_INTERMEDIATE_TERMS:
                raise VerificationCapacity("expanded polynomial term cap")
            self.max_terms = max(self.max_terms, size)
        else:
            polynomial.pop(mon, None)

    def dot(self, a, b):
        total = ZERO
        for ai, bi in zip(a, b, strict=True):
            self.step()
            if ai and bi:
                total = self.add(total, self.multiply(ai, bi))
        return total


def pullback(polynomial, linear_rows, dimension, meter):
    """Expand one term at a time by actual multiplication by linear forms.

    This path neither uses the constructor's memoized powers nor assumes its
    order of projecting and substituting.
    """
    linear_factors = [
        [(j, q) for j, q in enumerate(row) if q] for row in linear_rows
    ]
    zero_slots = [i for i, factor in enumerate(linear_factors) if not factor]
    result = {}
    for exponent, coefficient in polynomial.items():
        meter.step(len(zero_slots))
        if any(exponent[i] for i in zero_slots):
            continue
        term = {(0,) * dimension: coefficient}
        for power, factor in zip(exponent, linear_factors, strict=True):
            for _ in range(power):
                meter.step()
                next_term = {}
                for mon, q in term.items():
                    for j, c in factor:
                        increased = mon[:j] + (mon[j] + 1,) + mon[j + 1:]
                        meter.insert(next_term, increased, meter.multiply(q, c))
                term = next_term
        for mon, q in term.items():
            meter.insert(result, mon, q)
    return result


def projected_component(row, fields, meter):
    # Look up coefficients on the union of supports rather than accepting
    # a polynomial as a result of any discovery-stage operation.
    support = set()
    for factor, poly in zip(row, fields, strict=True):
        if factor:
            support.update(poly)
    answer = {}
    for mon in sorted(support):
        q = meter.dot(row, [p.get(mon, ZERO) for p in fields])
        if q:
            answer[mon] = q
    meter.max_terms = max(meter.max_terms, len(answer))
    return answer


def gradient_coefficient(row, fields, alpha, meter):
    result = []
    for j, a in enumerate(alpha):
        exponent = alpha[:j] + (a + 1,) + alpha[j + 1:]
        coefficient = meter.dot(row, [p.get(exponent, ZERO) for p in fields])
        result.append(meter.multiply(coefficient, Fraction(a + 1)))
    return result


def gradient_coefficient_rows(poly, n, meter):
    coefficient_rows = {}
    for exponent, coefficient in poly.items():
        for variable, power in enumerate(exponent):
            meter.step()
            if power:
                mon = exponent[:variable] + (power - 1,) + exponent[variable + 1:]
                if mon not in coefficient_rows:
                    meter.step(n)
                    coefficient_rows[mon] = [ZERO] * n
                coefficient_rows[mon][variable] = meter.multiply(coefficient, Fraction(power))
    return coefficient_rows.values()


def check_origin(row, index, proof, basis, outputs, fields, n, meter):
    require(type(proof) is list and proof, "missing row origin")
    if proof[0] == "output":
        require(len(proof) == 2 and is_int(proof[1], 0, len(outputs) - 1),
                "malformed output origin")
        expected = outputs[proof[1]]
    elif proof[0] == "gradient":
        require(len(proof) == 3 and is_int(proof[1], 0, index - 1),
                "gradient origin does not name an earlier row")
        exp = monomial(proof[2], n, MAX_DEGREE - 1)
        expected = gradient_coefficient(basis[proof[1]], fields, exp, meter)
    else:
        raise ValueError("unrecognized polynomial row origin")
    require(expected == row, "row does not follow from its claimed origin")


def verify(problem, cert, *, identity="section", max_work=MAX_WORK, max_bits=MAX_WIDTH, track=None):
    """Check all premises for minimal polynomial lumping against the raw input.

    Expanded mode checks Df=g(Dx) by full sparse expansion. Section mode
    checks an equivalent directional-derivative criterion and the identity
    restricted to the certified right inverse. Both check origins.
    """
    start = perf_counter_ns()
    require(identity in ("section", "expanded"), "unknown replay strategy")
    n, fields, outputs = parse_problem(problem)
    require(type(cert) is dict and cert.keys() ==
            {"basis", "section", "output_map", "reduced", "origins"}, "wrong certificate fields")
    require(type(cert["basis"]) is list and len(cert["basis"]) <= n, "invalid basis")
    r = len(cert["basis"])
    row_limit = 4096
    basis = rows(cert["basis"], r, n, row_limit)
    section = rows(cert["section"], n, r, row_limit)
    output_map = rows(cert["output_map"], len(outputs), r, row_limit)
    reduced = parse_polynomials(cert["reduced"], r, r, row_limit, MAX_CERT_TERMS)
    origins = cert["origins"]
    require(type(origins) is list and len(origins) == r, "invalid origins")
    meter = ReplayMeter(max_work, max_bits)
    if track is not None:
        track(lambda: (meter.ops, meter.peak_bits))
    for row in basis + section + output_map + outputs:
        for scalar in row:
            meter.record(scalar)
    for poly in fields + reduced:
        for scalar in poly.values():
            meter.record(scalar)

    section_columns = list(zip(*section, strict=True))
    basis_columns = list(zip(*basis, strict=True)) if basis else [()] * n
    for i, row in enumerate(basis):
        left = [meter.dot(row, column) for column in section_columns]
        require(left == [ONE if i == j else ZERO for j in range(r)], "D times S must be identity")
        check_origin(row, i, origins[i], basis, outputs, fields, n, meter)
    for row, weights in zip(outputs, output_map, strict=True):
        require([meter.dot(weights, column) for column in basis_columns] == row,
                "output is not reconstructed by its decoder")
    for d, g in zip(basis, reduced, strict=True):
        left = projected_component(d, fields, meter)
        if identity == "expanded":
            require(left == pullback(g, basis, n, meter), "original-coordinate polynomial identity fails")
            continue
        if r < n:
            for gradient in gradient_coefficient_rows(left, n, meter):
                coordinates = [meter.dot(gradient, c) for c in section_columns]
                require([meter.dot(coordinates, c) for c in basis_columns] == gradient,
                        "directional derivative changes along a discarded coordinate")
        require(pullback(left, section, r, meter) == g,
                "reduced vector field disagrees on the section")
    return {
        "rank": r, "ambient": n, "identity_check": identity,
        "verify_work": meter.ops, "verify_peak_bits": meter.peak_bits,
        "verify_max_terms": meter.max_terms, "verify_wall_ns": perf_counter_ns() - start,
    }
