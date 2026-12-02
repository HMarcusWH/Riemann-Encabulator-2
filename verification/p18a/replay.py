#!/usr/bin/env python3
"""Replay P18a against an independent unbounded rational reference."""

from argparse import ArgumentParser
from fractions import Fraction
from hashlib import sha256
from itertools import product
from pathlib import Path
from subprocess import PIPE, run
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parents[2]
SOURCES = Path("verification/p18a")
TOOLCHAIN = "+1.85.1"
MIN_I64 = -(2**63)
MAX_I64 = 2**63 - 1


def pos(value):
    return max(value, 0)


def energy(polarity, weights, values):
    return sum(weight * pos(polarity * value) ** 2 for weight, value in zip(weights, values))


def opposed(polarity, even, odd):
    even, odd = (even, odd) if polarity == 1 else (odd, even)
    charge = even - odd
    discrepancy = even + odd
    cost = 4 * pos(even) * pos(-odd)
    residual = pos(charge) ** 2 - cost
    bound = discrepancy**2
    if cost != pos(pos(charge) ** 2 - bound) or not 0 <= residual <= bound:
        raise RuntimeError("Opposed identity failed in the exact reference")
    return charge, discrepancy, cost, residual, bound


def scalar_change(left, right, height):
    if max(abs(left), abs(right)) > height:
        return "Height"
    return pos(left) ** 2 - pos(right) ** 2, 2 * height * abs(left - right)


def compare(polarity, weights, left, right, heights):
    if len({len(weights), len(left), len(right), len(heights)}) != 1:
        return "Shape"
    if any(max(abs(u), abs(v)) > height for u, v, height in zip(left, right, heights)):
        return "Height"
    change = energy(polarity, weights, left) - energy(polarity, weights, right)
    budget = sum(abs(w) * 2 * h * abs(u - v) for w, u, v, h in zip(weights, left, right, heights))
    return change, budget


def distance(polarity, weights, left, right):
    if len({len(weights), len(left), len(right)}) != 1:
        return "Shape"
    if any(weight < 0 for weight in weights):
        return "NegativeWeight"
    selected = sum(
        weight * (pos(polarity * u) - pos(polarity * v)) ** 2
        for weight, u, v in zip(weights, left, right)
    )
    raw = sum(weight * (u - v) ** 2 for weight, u, v in zip(weights, left, right))
    return selected, raw


def remainder(polarity, weights, even, odd):
    if len({len(weights), len(even), len(odd)}) != 1:
        return "Shape"
    if any(weight < 0 for weight in weights):
        return "NegativeWeight"
    parts = [opposed(polarity, e, o) for e, o in zip(even, odd)]
    value = sum(weight * abs(row[3]) for weight, row in zip(weights, parts))
    budget = sum(weight * row[4] for weight, row in zip(weights, parts))
    return value, budget


def corpus():
    grid = (-2, Fraction(-1, 2), 0, Fraction(2, 3))
    for i, (left, right) in enumerate(product(grid, repeat=2)):
        height = max(abs(left), abs(right))
        yield f"s-grid-{i}", "S", left, right, height
        for polarity in (1, -1):
            yield f"o-grid-{polarity}-{i}", "O", polarity, left, right

    for polarity in (1, -1):
        yield f"c-empty-{polarity}", "C", polarity, (), (), (), ()
        yield f"d-empty-{polarity}", "D", polarity, (), (), ()
        yield f"r-empty-{polarity}", "R", polarity, (), (), ()
        yield f"o-balanced-{polarity}", "O", polarity, "3/2", "-3/2"
        yield f"o-unbalanced-{polarity}", "O", polarity, 2, -1
        for i, values in enumerate(product(grid, repeat=4)):
            left, right = values[:2], values[2:]
            heights = (
                max(abs(left[0]), abs(right[0])),
                max(abs(left[1]), abs(right[1])) + Fraction(1, 3),
            )
            yield f"c-grid-{polarity}-{i}", "C", polarity, ("-2/3", "5/4"), left, right, heights
            yield f"d-grid-{polarity}-{i}", "D", polarity, ("2/3", "5/4"), left, right
            yield f"r-grid-{polarity}-{i}", "R", polarity, ("2/3", "5/4"), left, right

    yield "s-zero", "S", 0, 0, 0
    yield "s-negative-height", "S", 0, 0, -1
    yield "s-short-height", "S", -2, 1, 1
    yield "s-min-outside-height", "S", MIN_I64, 0, MAX_I64
    yield "s-large-factored", "S", 3_100_000_001, 3_100_000_000, 3_100_000_001
    yield "s-large-equal", "S", 3_100_000_000, 3_100_000_000, 3_100_000_000
    yield "d-signed-counterexample", "D", 1, (-1,), (-1,), (1,)
    yield "d-validate-weight-on-equal", "D", 1, (-1,), (0,), (0,)
    yield "r-signed-counterexample", "R", 1, (-1,), (1,), (1,)
    yield "r-large-small-weight", "R", 1, ("1/1000000000",), (3_100_000_000,), (0,)
    yield "r-large-balanced", "R", 1, (1,), (3_100_000_000,), (-3_100_000_000,)
    yield "c-bounds-with-zero-weight", "C", 1, (0,), (2,), (1,), (1,)
    yield "c-zero-weight-wide-charge", "C", 1, (0,), (-MAX_I64,), (MAX_I64,), (MAX_I64,)
    yield "d-zero-weight-wide-charge", "D", -1, (0,), (MIN_I64,), (MAX_I64,)
    yield "r-zero-weight-wide-charge", "R", 1, (0,), (MAX_I64,), (MIN_I64,)
    yield "c-min-weight-unrepresentable-budget", "C", 1, (MIN_I64,), ("-1/2",), (0,), (1,)
    yield "c-min-weight-absolute-overflow", "C", 1, (MIN_I64,), (0,), ("-1/2",), (1,)
    yield "c-shape", "C", 1, (1,), (1,), (1,), ()
    yield "d-shape", "D", 1, (1,), (), (1,)
    yield "r-shape", "R", 1, (1,), (1,), ()
    yield "c-polarity", "C", 0, (), (), (), ()
    yield "d-polarity", "D", 0, (), (), ()
    yield "o-polarity", "O", 2, 1, -1
    yield "r-polarity", "R", -2, (), (), ()


def fraction_field(value):
    value = Fraction(value)
    return f"{value.numerator}/{value.denominator}"


def request(case):
    name, operation, *args = case
    return "\t".join((name, operation, *(
        (",".join(map(fraction_field, value)) or "-") if isinstance(value, tuple) else str(value)
        for value in args
    )))


def fractions(values):
    return tuple(map(Fraction, values)) if isinstance(values, tuple) else Fraction(values)


def reference(case):
    name, operation, *args = case
    if operation == "S":
        outcome = scalar_change(*map(fractions, args))
    else:
        polarity, *operands = args
        if polarity not in (1, -1):
            outcome = "Polarity"
        else:
            evaluate = {"C": compare, "D": distance, "O": opposed, "R": remainder}[operation]
            outcome = evaluate(polarity, *map(fractions, operands))
    if isinstance(outcome, str):
        return f"{name}\tERR\t{outcome}"

    result = tuple(map(Fraction, outcome))
    value, budget = result[-2:]
    if operation in ("S", "C"):
        within = abs(value) <= budget
    else:
        within = 0 <= value <= budget
    if not within:
        raise RuntimeError(f"{name}: reference violates its bound")
    if not all(MIN_I64 <= x.numerator <= MAX_I64 and x.denominator <= MAX_I64 for x in result):
        return f"{name}\tERR\tArithmetic(Overflow)"
    return "\t".join((name, "OK", *map(fraction_field, result), "true"))


def check_rows(expected, output, profile):
    actual = output.splitlines()
    if len(actual) != len(expected):
        raise RuntimeError(f"{profile}: emitted {len(actual)} of {len(expected)} expected rows")
    for index, (wanted, got) in enumerate(zip(expected, actual, strict=True), start=1):
        if wanted != got:
            raise RuntimeError(f"{profile} row {index}\nexpected {wanted}\nactual   {got}")


def replay(profile, target, fixture_input, expected):
    cargo = ["cargo", TOOLCHAIN, "build", "--offline", "--locked", "--lib",
             "--target-dir", str(target)]
    rustc = ["rustc", TOOLCHAIN, "--edition=2021", "-Dwarnings"]
    if profile == "release":
        cargo.append("--release")
        rustc.extend(("-C", "opt-level=3"))
    run(cargo, cwd=ROOT, check=True)

    build = target / profile
    package = build / "libriemann_encabulator.rlib"
    selector = build / "libp18a_selector.rlib"
    unit = build / "p18a-unit"
    driver = build / "p18a-driver"
    rustc.extend(("-L", f"dependency={build / 'deps'}", "--extern",
                  f"riemann_encabulator={package}"))
    run([*rustc, "--test", SOURCES / "selector.rs", "-o", unit], cwd=ROOT, check=True)
    run([unit], cwd=ROOT, check=True)
    run(
        [*rustc, "--crate-type", "rlib", "--crate-name", "p18a_selector",
         SOURCES / "selector.rs", "-o", selector],
        cwd=ROOT, check=True,
    )
    run(
        [*rustc, "-L", f"dependency={build}", "--extern", f"p18a_selector={selector}",
         SOURCES / "driver.rs", "-o", driver],
        cwd=ROOT, check=True,
    )
    result = run([driver], input=fixture_input, text=True, stdout=PIPE, cwd=ROOT, check=True)
    check_rows(expected, result.stdout, profile)
    print(f"{profile}: {len(expected)} exact fixture rows agree")


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--oracle-only", action="store_true", help="skip Rust compilation and replay")
    args = parser.parse_args()

    cases = list(corpus())
    expected = [reference(case) for case in cases]
    receipt = sha256(("\n".join(expected) + "\n").encode("ascii")).hexdigest()
    print(f"P18a Fraction oracle: {len(expected)} rows, SHA-256 {receipt}", flush=True)
    if args.oracle_only:
        return

    fixture_input = "\n".join(map(request, cases)) + "\n"
    with TemporaryDirectory(prefix="encabulator-p18a-") as temporary:
        for profile in ("debug", "release"):
            replay(profile, Path(temporary), fixture_input, expected)


if __name__ == "__main__":
    main()
