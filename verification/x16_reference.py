"""Replay finite divisor defect fixtures using unbounded exact rationals."""

import argparse
from fractions import Fraction
from random import Random

from p23c_reference import ROOT, encode, mobius, require


FIXTURES = ROOT / "tests/fixtures/x16.tsv"


def divisors(n):
    return [d for d in range(1, n + 1) if n % d == 0]


def defects(values):
    result = [int(n == 1) - sum(values[d - 1] for d in divisors(n))
              for n in range(1, len(values) + 1)]
    for n, value in enumerate(values, 1):
        require(sum(mobius(n // d) * result[d - 1] for d in divisors(n))
                == mobius(n) - value, f"inversion at {n}")
    return result


def energy(values, indices):
    return sum(Fraction(values[k - 1]) ** 2 / k for k in indices)


def defect_case(case, prefix, horizon, indices, scale):
    values = defects(prefix + [0] * (horizon - len(prefix)))
    result = energy(values, indices)
    args = f"{encode(prefix)};{horizon};{encode(indices)};{scale}"
    return case, "defects", args, f"{encode(values)};{result};{scale * result}"


def omission_case(case, prefix, horizon, index, indices):
    args = f"{encode(prefix)};{horizon};{index};{encode(indices)}"
    values = prefix + [0] * (horizon - len(prefix))
    if (index <= 0 or index > horizon or values[index - 1] != 0
            or mobius(index) == 0 or not set(divisors(index)).issubset(indices)
            or len(set(indices)) != len(indices)
            or any(k <= 0 or k > horizon for k in indices)):
        return case, "omission", args, "InvalidDomain"
    divisor_sum = sum(divisors(index))
    lower_bound = Fraction(1, divisor_sum)
    result = energy(defects(values), indices)
    require(result >= lower_bound, case)
    return case, "omission", args, f"{divisor_sum};{result};{lower_bound}"


def records():
    q = Fraction
    yield defect_case("X16-EMPTY", [], 0, [], 1)
    yield defect_case("X16-PAPER-XVI-FOUR-COLUMNS", [1, -1, -1, q(-2, 3)],
                      12, list(range(1, 13)), 102877888512)
    random = Random(230016)
    for n in range(1, 13):
        horizon = n * 2
        prefix = [q(random.randrange(-4, 5), (i % 3) + 1) for i in range(n)]
        indices = random.sample(range(1, horizon + 1), n)
        yield defect_case(f"X16-SIGNED-{n:02}", prefix, horizon, indices, q(n, 2))
    yield omission_case("X16-OMISSION-UNIT", [], 1, 1, [1])
    yield omission_case("X16-OMISSION-EQUALITY", [q(2, 3)], 2, 2, [2, 1])
    yield omission_case("X16-OMISSION-EXTRA-INDEX", [q(2, 3)], 4, 2, [2, 4, 1])
    yield omission_case("X16-OMISSION-2047", [1], 2047, 2047, [89, 2047, 1, 23])
    yield omission_case("X16-OMISSION-MISSING", [1], 6, 6, [1, 2, 6])
    yield omission_case("X16-OMISSION-DUPLICATE", [1], 2, 2, [1, 1, 2])
    yield omission_case("X16-OMISSION-NONZERO", [1, 2], 2, 2, [1, 2])
    yield omission_case("X16-OMISSION-ZERO-INDEX", [], 1, 0, [1])
    yield omission_case("X16-OMISSION-OUTSIDE-HORIZON", [], 1, 2, [1, 2])
    yield omission_case("X16-OMISSION-NONSQUAREFREE", [], 4, 4, [1, 2, 4])
    yield omission_case("X16-OMISSION-INCOMPLETE-SUPPORT", [], 2, 2, [1, 3, 2])


def run(write=False):
    cases = list(records())
    require(len({case[0] for case in cases}) == len(cases), "repeated fixture ID")
    fixture = "# case\toperation\targuments\texpected\n" + "".join(
        "\t".join(row) + "\n" for row in cases
    )
    if write:
        FIXTURES.write_bytes(fixture.encode("utf-8"))
    require(FIXTURES.read_bytes() == fixture.encode("utf-8"), "X16 fixture mismatch")
    for case, *_ in cases:
        print(f"REFERENCE_CASE REF-{case}: PASS")
    print(f"PASS: {len(cases)} independent X16 exact fixtures")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="regenerate the checked-in fixtures")
    run(parser.parse_args().write)


if __name__ == "__main__":
    main()
