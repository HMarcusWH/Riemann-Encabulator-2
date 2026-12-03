"""Reproduce the exact periodic cell and Abel-tail reference fixtures."""

import argparse
from fractions import Fraction
from math import floor, lcm
from random import Random

from p23c_reference import ROOT, encode, require


FIXTURES = ROOT / "tests/fixtures/x17.tsv"


def fractional_cell(terms, n):
    # Evaluate an interior point in the reciprocal-coordinate floor cell.
    y = Fraction(2 * n + 1, 2)
    fractional_parts = [y / j - floor(y / j) for j, _ in terms]
    return Fraction(1) + sum(a * part for (_, a), part in zip(terms, fractional_parts))


def record(case, terms, start, period_limit):
    moduli = [j for j, _ in terms]
    coefficients = [a for _, a in terms]
    args = ";".join([encode(moduli), encode(coefficients), str(start), str(period_limit)])
    if any(j <= 0 for j in moduli):
        return case, "periodic", args, "InvalidDomain"
    period = lcm(*moduli)
    if period > period_limit:
        return case, "periodic", args, "PeriodLimit"
    if sum(Fraction(a, j) for j, a in terms) != 0:
        return case, "periodic", args, "InvalidDomain"
    cells = [fractional_cell(terms, n + period) for n in range(period)]
    squares = [cell**2 for cell in cells]
    mean = sum(squares) / period
    phase = start % period
    rotated = squares[phase:] + squares[:phase]
    upper = max(sum(rotated[:i]) - i * mean for i in range(period + 1))
    require(rotated == [fractional_cell(terms, start + j)**2 for j in range(period)], case)
    prefix = sum(fractional_cell(terms, n)**2 * (Fraction(1, n) - Fraction(1, n + 1))
                 for n in range(1, start))
    tail = mean / start + upper / (start * (start + 1))
    for stop in (start, start + period, start + 5 * period):
        partial = sum(fractional_cell(terms, n)**2 * (Fraction(1, n) - Fraction(1, n + 1))
                      for n in range(start, stop))
        require(partial <= tail, case)
    return case, "periodic", args, ";".join([encode(cells), encode((
        period, start, phase, mean, upper, prefix, tail, prefix + tail
    ))])


def records():
    q = Fraction
    baseline = [(1, 1), (2, -1), (3, -1), (4, q(-2, 3))]
    result = record("X17-PAPER-XV-FOUR-COLUMNS", baseline, 48, 12)
    require(result[3].endswith("315384568453197375401/4648566756368995059600"),
            "Paper XV exact four-column bound")
    yield result
    for start in range(1, 13):
        yield record(f"X17-BASELINE-PHASE-{start:02}", baseline, start, 24)
    yield record("X17-EMPTY-EXACT", [], 10, 1)
    yield record("X17-SIGNED-PHASE-EVEN", [(1, 3), (2, -6)], 2, 2)
    yield record("X17-SIGNED-PHASE-ODD", [(1, 3), (2, -6)], 3, 2)
    yield record("X17-UNCANCELLED-POLE", [(1, 1), (2, -1)], 3, 2)
    yield record("X17-INVALID-MODULUS", [(0, 0), (1, 0)], 2, 2)
    yield record("X17-CAPPED-LCM", [(2, 2), (3, -3)], 3, 5)
    rng = Random(230017)
    for n in range(1, 7):
        moduli = rng.sample(range(2, 7), 2)
        terms = [(j, Fraction(rng.randrange(-4, 5), (j % 3) + 1)) for j in moduli]
        terms.append((1, -sum(value / j for j, value in terms)))
        yield record(f"X17-SIGNED-{n:02}", terms, rng.randrange(1, 24), 30)


def observable_rows():
    for index, value in enumerate(map(Fraction, ("-3/2", "-1/6", "-2", "7/3", "999/1000")), 1):
        u = value - floor(value)
        values = (u, u - Fraction(1, 2), u**2 - u + Fraction(1, 6),
                  u**3 - Fraction(3, 2) * u**2 + Fraction(1, 2) * u)
        yield f"REF-X17-BERNOULLI-{index:02}", "bernoulli", str(value), encode(values)
    for index, value in enumerate(map(Fraction, ("1", "3", "7/2", "12/5", "1/2")), 1):
        integer = floor(value)
        u = value - integer
        expected = "InvalidDomain" if value < 1 else encode(
            (integer, u, u - u**2, integer - integer * u)
        )
        yield f"REF-X17-FEJER-{index:02}", "fejer", str(value), expected


def run(write=False):
    cases = [(f"REF-{case}", *fields) for case, *fields in records()]
    cases.extend(observable_rows())
    require(len({case[0] for case in cases}) == len(cases), "repeated fixture ID")
    fixture = "# case\toperation\targuments\texpected\n" + "".join(
        "\t".join(row) + "\n" for row in cases
    )
    if write:
        FIXTURES.write_bytes(fixture.encode("utf-8"))
    require(FIXTURES.read_bytes() == fixture.encode("utf-8"), "X17 fixture mismatch")
    for case, *_ in cases:
        print(f"REFERENCE_CASE {case}: PASS")
    print(f"PASS: {len(cases)} independent X17 exact fixtures")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="regenerate the checked-in fixtures")
    run(parser.parse_args().write)


if __name__ == "__main__":
    main()
