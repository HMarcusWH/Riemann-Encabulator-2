"""Exact X12 fixture oracle using permutation expansions and polynomial division."""

from fractions import Fraction
from itertools import permutations
from pathlib import Path
import sys


FIXTURE = Path(__file__).resolve().parents[1] / "tests/fixtures/x12_characteristic.tsv"
IDENTITY_CASES = (
    (0, (), (), (8,)),
    (1, (2,), (), (2, 0)),
    (3, (1, 0, 0, 0, 1, 0, 0, 0, 2), (), (1, 2, 0, 3)),
    (2, (0, 1, 1, 0), (), (1, -1, 0)),
    (2, (0, 1, 1, 1), (), (-1, 0, 3)),
    (2, ("1/2", 1, "-1/3", "2/3"), (), ("-1/2", "1/3", "4/3")),
    (3, (0, 1, -1, 2, 0, 1, -2, 0, 1), (), (-2, -1, 0, 2)),
)
PHYSICAL_CASES = (
    (1, (2,), (1,), (2, 0)),
    (1, (2,), (2,), (1, 0)),
    (2, (0, 1, 1, 1), (2, 0, 0, 3), (-2, 0, 3)),
    (2, (1, -1, -1, 0), (2, 1, 1, 2), ("-1/2", 1, 2)),
)
MAX_I128 = (1 << 127) - 1
REGULAR_ONLY = ((2, (f"1/{MAX_I128}", 0, 0, f"1/{MAX_I128}"), (), (0, 1, 2)),)


def encode(items):
    return ",".join(map(str, items)) or "-"


def spec(data):
    order, form, metric, samples = data
    return ";".join((str(order), encode(form), encode(metric), encode(samples)))


def trim(poly):
    while poly and poly[-1] == 0:
        poly.pop()
    return poly


def add(left, right, right_scale=1):
    out = [Fraction(0)] * max(len(left), len(right))
    for k, value in enumerate(left):
        out[k] += value
    for k, value in enumerate(right):
        out[k] += right_scale * value
    return out


def multiply(left, right):
    if not left or not right:
        return []
    out = [Fraction(0)] * (len(left) + len(right) - 1)
    for i, a in enumerate(left):
        for j, b in enumerate(right):
            out[i + j] += a * b
    return out


def signed_products(order):
    for p in permutations(range(order)):
        odd = sum(a > b for i, a in enumerate(p) for b in p[i + 1:]) % 2
        yield p, -1 if odd else 1


def pencil(data):
    order, form, metric, _ = data
    a = tuple(map(Fraction, form))
    g = tuple(map(Fraction, metric)) or tuple(
        Fraction(i == j) for i in range(order) for j in range(order)
    )
    return order, a, g


def characteristic(data):
    order, a, g = pencil(data)
    coefficients = [Fraction(0)] * (order + 1)
    for p, sign in signed_products(order):
        product = [sign]
        for i, j in enumerate(p):
            cell = i * order + j
            product = multiply(product, (a[cell], -g[cell]))
        coefficients = add(coefficients, product)
    return coefficients


def regular_at(data, sample):
    order, a, g = pencil(data)
    shifted = [x - sample * y for x, y in zip(a, g, strict=True)]
    determinant = Fraction(0)
    for p, sign in signed_products(order):
        product = sign
        for i, j in enumerate(p):
            product *= shifted[i * order + j]
        determinant += product
    return determinant != 0


def divide(numerator, denominator):
    remainder = trim(list(numerator))
    quotient = [Fraction(0)] * max(0, len(remainder) - len(denominator) + 1)
    while len(remainder) >= len(denominator):
        offset = len(remainder) - len(denominator)
        coefficient = remainder[-1] / denominator[-1]
        quotient[offset] = coefficient
        for j, value in enumerate(denominator, offset):
            remainder[j] -= coefficient * value
        trim(remainder)
    return trim(quotient), remainder


def bezout_multipliers(p, q):
    previous, current = trim(list(p)), trim(list(q))
    a, next_a = [Fraction(1)], []
    b, next_b = [], [Fraction(1)]
    while current:
        quotient, remainder = divide(previous, current)
        previous, current = current, remainder
        a, next_a = next_a, trim(add(a, multiply(quotient, next_a), -1))
        b, next_b = next_b, trim(add(b, multiply(quotient, next_b), -1))
    if len(previous) != 1:
        raise ArithmeticError("test characteristic polynomials share a root")
    factor = previous[0]
    return [x / factor for x in a], [x / factor for x in b]


def rows():
    cases = IDENTITY_CASES + PHYSICAL_CASES
    for i, data in enumerate(cases + REGULAR_ONLY, 1):
        points = tuple(map(Fraction, data[3]))
        outcomes = [regular_at(data, point) for point in points]
        first = outcomes.index(True)
        mask = "".join("1" if result else "0" for result in outcomes[:first + 1])
        yield f"REF-X12-SHIFT-{i:02}", "shift", spec(data), encode((first, points[first], mask))
    for i, data in enumerate(cases, 1):
        output = characteristic(data)
        yield f"REF-X12-POLYNOMIAL-{i:02}", "polynomial", spec(data), encode(output)

    bezout_cases = (
        (PHYSICAL_CASES[0], PHYSICAL_CASES[1], "valid"),
        (IDENTITY_CASES[0], IDENTITY_CASES[3], "valid"),
        (IDENTITY_CASES[3], IDENTITY_CASES[4], "valid"),
        (PHYSICAL_CASES[2], PHYSICAL_CASES[3], "valid"),
        (PHYSICAL_CASES[0], PHYSICAL_CASES[1], "wrong-constant"),
        (IDENTITY_CASES[4], IDENTITY_CASES[4], "shared-root"),
        (IDENTITY_CASES[3], IDENTITY_CASES[3], "zero-constant"),
    )
    for i, (left, right, family) in enumerate(bezout_cases, 1):
        p, q = characteristic(left), characteristic(right)
        if family in ("shared-root", "zero-constant"):
            a, b = [Fraction(1)], [Fraction(-1)]
        else:
            a, b = bezout_multipliers(p, q)
        constant = {"wrong-constant": 2, "zero-constant": 0}.get(family, 1)
        got = trim(add(multiply(a, p), multiply(b, q)))
        accepted = constant != 0 and got == [constant]
        if accepted != (family == "valid"):
            raise ArithmeticError(f"unexpected independent Bezout result for {family}")
        yield (f"REF-X12-BEZOUT-{i:02}", "bezout", spec(left), spec(right), encode(a), encode(b),
               str(constant), str(accepted).lower())


def run(write=False):
    data = list(rows())
    expected = "".join("|".join(row) + "\n" for row in data).encode()
    if write:
        FIXTURE.write_bytes(expected)
    if FIXTURE.read_bytes() != expected:
        raise ArithmeticError("X12 fixture differs from independent determinant and Bezout oracle")
    for identity, *_ in data:
        print(f"REFERENCE_CASE {identity}: PASS")


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["--write"]):
        raise SystemExit("usage: x12_characteristic_reference.py [--write]")
    run(sys.argv[1:] == ["--write"])
