"""Independent Fraction reference for finite signed Laurent operations."""

from fractions import Fraction
from math import factorial
from pathlib import Path
from random import Random
import sys


def encoded(values):
    return ",".join(map(str, values)) or "-"


def coefficients(poly, start, end):
    return encoded(poly.get(index, 0) for index in range(start, end))


def as_dict(series):
    lower, _, values = series
    return {lower + i: value for i, value in enumerate(values) if value}


def as_text(series):
    lower, exact, values = series
    return f"{lower}:{'E' if exact else 'T'}:{encoded(values)}"


def completions(series):
    lower, exact, values = series
    known = as_dict(series)
    yield known
    if not exact:
        cutoff = lower + len(values)
        yield {**known, cutoff: Fraction(2)}
        yield {**known, cutoff: Fraction(-1), cutoff + 1: Fraction(3)}


def add(left, right, sign=1):
    return {i: left.get(i, 0) + sign * right.get(i, 0) for i in left.keys() | right.keys()}


def multiply(left, right, cutoff=None):
    result = {}
    for i, a in left.items():
        for j, b in right.items():
            shift = i + j
            if cutoff is None or shift < cutoff:
                result[shift] = result.get(shift, 0) + a * b
    return result


def common_prefix(polynomials, start, end):
    """Observe the first coefficient affected by independently varied tails."""
    known = polynomials[0]
    for i in range(start, end):
        if any(other.get(i, 0) != known.get(i, 0) for other in polynomials[1:]):
            return i, known
    return end, known


def invert(poly, terms):
    """Use the finite geometric-series identity in a shifted coordinate."""
    v = min(poly)
    leading = poly[v]
    remainder = {index - v: -value / leading for index, value in poly.items() if index > v}
    out = {}
    power = {0: Fraction(1)}
    for _ in range(terms):
        out = add(out, power)
        power = multiply(power, remainder, terms)
    return {index - v: value / leading for index, value in out.items()}


def fixtures():
    random = Random(501364)

    def scalar(nonzero=False):
        return Fraction(random.choice([-3, -2, -1, 1, 2, 3]) if nonzero else
                        random.randrange(-3, 4), random.randrange(1, 5))

    def series(exact=None):
        return (random.randrange(-4, 5), random.choice([False, True]) if exact is None else exact,
                [scalar() for _ in range(random.randrange(6))])

    for family, operation in (("A", add), ("S", lambda a, b: add(a, b, -1)), ("M", multiply)):
        for i in range(32):
            left, right = series(), series()
            start = left[0] + right[0] if family == "M" else min(left[0], right[0])
            end = (i % 5) + 10
            products = [operation(a, b) for a in completions(left) for b in completions(right)]
            fixed_cutoff, known = common_prefix(products, start, end)
            cutoff = max(start, fixed_cutoff - i % 3)
            yield (family, as_text(left), as_text(right), cutoff, start, coefficients(known, start, cutoff))

    for i in range(22):
        value = series()
        shift = random.randrange(-5, 6)
        start = value[0] + shift
        cutoff = start + len(value[2])
        known = {index + shift: coefficient for index, coefficient in as_dict(value).items()}
        yield ("H", as_text(value), shift, cutoff, start, coefficients(known, start, cutoff))

    for i in range(35):
        leading_zeros = [Fraction(0)] * (i % 3)
        value = (random.randrange(-4, 5), i % 2 == 0,
                 leading_zeros + [scalar(True)] + [scalar() for _ in range(i % 5)])
        terms = i % 8 + 1 if value[1] else len(value[2]) - len(leading_zeros)
        known = invert(as_dict(value), terms)
        start = -(value[0] + len(leading_zeros))
        cutoff = start + terms
        yield ("I", as_text(value), cutoff, start, coefficients(known, start, cutoff))

    for i in range(26):
        raw, correction, factor, translation = [series(True) for _ in range(4)]
        t = as_dict(translation)
        r = add(multiply(as_dict(raw), as_dict(factor)), t)
        c = add(multiply(as_dict(correction), as_dict(factor)), t)
        corrected = multiply(add(as_dict(raw), as_dict(correction), -1), as_dict(factor))
        start = min(raw[0] + factor[0], correction[0] + factor[0], translation[0])
        cutoff = min(start + 24, 4 + (i % 10))
        yield ("F", *map(as_text, (raw, correction, factor, translation)), cutoff, start,
               coefficients(r, start, cutoff), coefficients(c, start, cutoff),
               coefficients(corrected, start, cutoff))

    for i in range(20):
        m, p = (i % 4) + 1, i % 5
        origin, completion, word = [scalar(True) for _ in range(3)]
        order = m * p - 1
        coefficient = origin * completion ** p * word
        observed = coefficient if p == 0 else coefficient * factorial(order)
        yield ("W", m, p, origin, completion, word, order, coefficient, observed)

    for i in range(31):
        index = (i % 13) - 6
        radius = abs(scalar(True))
        errors = [abs(scalar()) for _ in range(3)]
        expected = sum(errors) * radius ** (-index)
        yield ("C", index, radius, *errors, expected)


def run(root, write=False):
    counts = {}
    rows = []
    for family, *fields in fixtures():
        counts[family] = counts.get(family, 0) + 1
        case = f"REF-X05-{family}{counts[family]:02d}"
        rows.append("|".join(map(str, (case, family, *fields))))
    expected = ("\n".join(rows) + "\n").encode()
    path = root / "tests" / "data" / "x05.tsv"
    if write:
        path.write_bytes(expected)
    if path.read_bytes() != expected:
        raise ArithmeticError("X05 fixtures differ from independent Fraction polynomials")
    for row in rows:
        print(f"REFERENCE_CASE {row.split('|')[0]}: PASS")


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["--write"]):
        raise SystemExit("usage: x05_reference.py [--write]")
    run(Path(__file__).resolve().parents[1], sys.argv[1:] == ["--write"])
