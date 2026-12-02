"""Reproduce finite rational inverse and prime-log coefficients independently."""

import argparse
from collections import defaultdict
from fractions import Fraction
from math import isqrt
from random import Random

from p23c_reference import ROOT, encode, mobius, require


FIXTURES = ROOT / "tests/fixtures/s04.tsv"


def divisors(n):
    return [d for d in range(1, n + 1) if n % d == 0]


def factor(n):
    factors = []
    for candidate in range(2, n + 1):
        while n % candidate == 0:
            n //= candidate
            factors.append(candidate)
    return factors


def mangoldt(n):
    factors = set(factor(n))
    return next(iter(factors)) if len(factors) == 1 else None


def symbolic(values):
    return encode(f"{p}={value}" for p, value in sorted(values.items()) if value)


def log_record(n):
    result = defaultdict(int)
    power = {}
    for p in factor(n):
        result[p] += 1
    for d in divisors(n):
        if (p := mangoldt(d)) is not None:
            power[p] = power.get(p, 0) + 1
    require(result == power, f"divisor logarithm at {n}")
    prime = mangoldt(n)
    one = {prime: Fraction(1)} if prime else {}
    return f"S04-LOG-{n:03}", "log", str(n), f"{symbolic(result)};{symbolic(one)}"


def inverse_record(case, values):
    result = []
    for n in range(1, len(values) + 1):
        partial = sum(values[d - 1] * result[n // d - 1] for d in divisors(n) if d > 1)
        result.append((int(n == 1) - partial) / values[0])
    for n in range(1, len(values) + 1):
        left = sum(values[d - 1] * result[n // d - 1] for d in divisors(n))
        right = sum(result[d - 1] * values[n // d - 1] for d in divisors(n))
        require(left == right == int(n == 1), f"{case} inverse at {n}")
    return case, "inverse", encode(values), encode(result)


def ramp_record(n, point):
    result = defaultdict(Fraction)
    for index in range(1, int(point) + 1):
        if (p := mangoldt(index)) is not None:
            result[p] += point / index - 1
    return f"S04-RAMP-{n:02}", "ramp", str(point), symbolic(result)


def hyperbola_record(n, weights):
    outer = n // 2
    cutoff = isqrt(outer)
    direct = defaultdict(Fraction)
    for index, value in enumerate(weights, 1):
        if (p := mangoldt(index)) is not None:
            direct[p] += value
    short = defaultdict(Fraction)
    triple = defaultdict(Fraction)
    for d in range(1, outer + 1):
        pairs = sum(mobius(a) * mobius(b)
                    for a in range(1, cutoff + 1) for b in range(1, cutoff + 1)
                    if d % (a * b) == 0)
        for c in range(2, n // d + 1):
            for p in factor(c):
                contribution = weights[d * c - 1]
                if d <= cutoff:
                    short[p] += mobius(d) * contribution
                triple[p] += pairs * contribution
    for p in direct.keys() | short.keys() | triple.keys():
        require(direct[p] == 2 * short[p] - triple[p], f"hyperbola n={n}, prime={p}")
    return f"S04-HYPERBOLA-{n:02}", "hyperbola", encode(weights), ";".join((
        str(outer), str(cutoff), symbolic(direct), symbolic(short), symbolic(triple),
    ))


def records():
    q = Fraction
    rng = Random(230004)
    yield inverse_record("S04-INVERSE-EMPTY", [])
    yield inverse_record("S04-INVERSE-ONES", [q(1)] * 16)
    for n in range(1, 17):
        values = [q((-1)**n, n + 1)] + [q(rng.randrange(-3, 4), 2) for _ in range(n - 1)]
        yield inverse_record(f"S04-INVERSE-{n:02}", values)
    for n in range(1, 65):
        yield log_record(n)
    for n, point in enumerate(map(q, ("0", "1/2", "1", "2", "5/2", "3", "7/2", "4", "5",
                                         "6", "7", "8", "17/2", "9", "12", "16", "20"))):
        yield ramp_record(n, point)
    for n in range(25):
        weights = [q((-1)**k, k + 1) for k in range(1, n + 1)]
        yield hyperbola_record(n, weights)


def run(write=False):
    cases = list(records())
    require(len({case[0] for case in cases}) == len(cases), "repeated fixture ID")
    fixture = "# case\toperation\targuments\texpected\n" + "".join(
        "\t".join(row) + "\n" for row in cases
    )
    if write:
        FIXTURES.write_bytes(fixture.encode("utf-8"))
    require(FIXTURES.read_bytes() == fixture.encode("utf-8"), "S04 fixture mismatch")
    for case, *_ in cases:
        print(f"REFERENCE_CASE REF-{case}: PASS")
    print(f"PASS: {len(cases)} independent S04 exact fixtures")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="regenerate the checked-in fixtures")
    run(parser.parse_args().write)


if __name__ == "__main__":
    main()
