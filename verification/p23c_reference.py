"""Replay deterministic finite P23c fixtures with unbounded Python Fraction."""

import argparse
from fractions import Fraction
from math import isqrt, prod
from pathlib import Path
from random import Random


ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests/fixtures/p23c.tsv"


def require(condition, detail):
    if not condition:
        raise ArithmeticError(detail)


def encode(items):
    return ",".join(map(str, items)) or "-"


def mobius(n):
    sign = 1
    for divisor in range(2, isqrt(n) + 1):
        if n % divisor == 0:
            n //= divisor
            sign = -sign
            if n % divisor == 0:
                return 0
    return -sign if n > 1 else sign


def convolution(left, right):
    return [
        sum(left[d - 1] * right[n // d - 1] for d in range(1, n + 1) if n % d == 0)
        for n in range(1, len(left) + 1)
    ]


def hyperbola(weights):
    limit = len(weights)
    cutoff = isqrt(limit)
    values = [mobius(n) for n in range(1, limit + 1)]
    u = sum(a * b for a, b in zip(values, weights))
    e = sum(a * b for a, b in zip(values[:cutoff], weights))
    # Refactor each supported n into ordered factors. The production loop
    # instead visits admissible triples by successive quotient bounds.
    coefficients = [
        sum(values[a - 1] * values[b - 1]
            for a in range(1, cutoff + 1) for b in range(1, cutoff + 1)
            if n % (a * b) == 0)
        for n in range(1, limit + 1)
    ]
    t = sum(a * b for a, b in zip(coefficients, weights))
    require(u == 2 * e - t, f"hyperbola identity at {limit}")
    return cutoff, u, e, t


def kernel_record(case, nodes, weights, polynomial, offsets, radius):
    order = len(nodes)
    dense = [sum(c * (x * y) ** k for k, c in enumerate(polynomial))
             for x in nodes for y in nodes]
    products = [a * b for a in weights for b in weights]
    energy = sum(a * b for a, b in zip(products, dense))
    require(len(dense) == len(offsets), case)
    kernel = [x + y for x, y in zip(dense, offsets)]
    if radius >= 0 and all(abs(x) <= radius for x in offsets):
        budget = radius * sum(map(abs, weights)) ** 2
        residual = sum(a * b for a, b in zip(products, kernel)) - energy
        require(abs(residual) <= budget, case)
    else:
        budget = "InvalidDomain" if radius < 0 else "None"
    require(len(kernel) == order ** 2, case)
    args = ";".join([encode(nodes), encode(weights), encode(polynomial), encode(kernel), str(radius)])
    return case, "kernel", args, f"{energy};{budget}"


def records():
    yield "P23C-MOBIUS-256", "mobius", "256", encode(mobius(n) for n in range(1, 257))
    for limit in range(51):
        weights = [Fraction((-1) ** n, n + 1) for n in range(1, limit + 1)]
        yield f"P23C-HYPERBOLA-{limit:02}", "hyperbola", str(limit), encode(hyperbola(weights))
    yield ("P23C-HYPERBOLA-ZEROS", "hyperbola",
           "8;0,2,0,-1/2,0,0,3,-2", encode(hyperbola([0, 2, 0, Fraction(-1, 2), 0, 0, 3, -2])))
    rng = Random(230037)
    for limit in (0, 1, 2, 4, 8, 9, 17):
        arrays = [[Fraction(rng.randrange(-4, 5), (i + lane) % 4 + 1) for i in range(limit)]
                  for lane in range(3)]
        left, right, weights = arrays
        output = convolution(left, right)
        total = sum(v * w for v, w in zip(output, weights))
        require(total == sum(a * b * weights[(i + 1)*(j + 1) - 1]
                             for i, a in enumerate(left) for j, b in enumerate(right)
                             if (i + 1)*(j + 1) <= limit), "weighted support")
        yield f"P23C-CONVOLUTION-{limit:02}", "convolution", ";".join(map(encode, arrays)), (
            f"{encode(output)};{total}")

    q = Fraction
    yield kernel_record("P23C-KERNEL-EMPTY", [], [], [2, -3], [], 1)
    yield kernel_record("P23C-KERNEL-ZERO", [-2, 0], [1, -3], [], [0] * 4, 0)
    yield kernel_record("P23C-KERNEL-TRAILING-ZERO", [-2, 0], [1, -3], [1, 0], [0] * 4, 0)
    yield kernel_record("P23C-KERNEL-CANCELLATION", [-1, 1], [1, -1], [2, 0, -3], [0] * 4, 0)
    yield kernel_record("P23C-KERNEL-NEGATIVE", [-1, 1], [1, -1], [2, -3], [0] * 4, 0)
    yield kernel_record("P23C-KERNEL-UNIFORM", [q(-2, 3), q(1, 3)], [q(2, 3), -1],
                        [1, -2, q(3, 5)], [q(1, 7), 0, q(-1, 7), 0], q(1, 7))
    yield kernel_record("P23C-KERNEL-UNDERSTATED", [q(-2, 3), q(1, 3)], [q(2, 3), -1],
                        [1, -2, q(3, 5)], [q(1, 7), 0, q(-1, 7), 0], q(1, 8))
    yield kernel_record("P23C-KERNEL-RADIUS", [0], [1], [1], [0], -1)
    # Model an explicitly supplied rank-one discrepancy r*r^T and a
    # corner contribution. Both enter the checked dense kernel.
    rank_one = [q(1, 5), q(-1, 10)]
    offsets = [prod((a, b)) for a in rank_one for b in rank_one]
    offsets[3] += q(1, 10)
    yield kernel_record("P23C-KERNEL-RANK-CORNER", [-1, 1], [1, -1], [0, -1], offsets, q(1, 8))
    yield kernel_record("P23C-KERNEL-OMITTED-CORNER", [-1, 1], [1, -1], [0, -1], offsets, q(1, 25))


def run(write=False):
    cases = list(records())
    require(len({case[0] for case in cases}) == len(cases), "repeated fixture ID")
    fixture = "# case\toperation\targuments\texpected\n" + "".join(
        "\t".join(row) + "\n" for row in cases
    )
    if write:
        FIXTURES.write_bytes(fixture.encode("utf-8"))
    require(FIXTURES.read_bytes() == fixture.encode("utf-8"), "P23c fixture mismatch")
    for case, *_ in cases:
        print(f"REFERENCE_CASE REF-{case}: PASS")
    print(f"PASS: {len(cases)} independent P23c exact fixtures")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="regenerate the checked-in fixtures")
    run(parser.parse_args().write)


if __name__ == "__main__":
    main()
