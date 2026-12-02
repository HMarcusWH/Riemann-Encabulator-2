"""Replay the P16b.2 scalar proposal against independent exact fractions."""

from fractions import Fraction
from hashlib import sha256
from math import gcd
from pathlib import Path
import operator
import random
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parent
MINIMUM = -(1 << 127)
MAXIMUM = (1 << 127) - 1
ZERO = (0, 1)


def cases():
    # The last column specifies the expected checked stage when the algorithm
    # reaches a capacity boundary. Mathematical expectations use Fraction.
    boundaries = [
        ("normalize", "new", (-15, 21), ZERO, None),
        ("zero-canonical", "new", (0, MAXIMUM), ZERO, None),
        ("minimum-canonical", "new", (MINIMUM, 1), ZERO, None),
        ("minimum-reduced", "new", (MINIMUM, 2), ZERO, None),
        ("zero-denominator", "new", (1, 0), ZERO, "NonPositiveDenominator"),
        ("negative-denominator", "new", (1, MINIMUM), ZERO, "NonPositiveDenominator"),
        ("zero-divisor", "div", ZERO, ZERO, "DivisionByZero"),
        ("minimum-self-divide", "div", (MINIMUM, 1), (MINIMUM, 1), None),
        ("minimum-negative-divide", "div", (MINIMUM, 1), (-1, 1), "Capacity(Product)"),
        ("minimum-result-divide", "div", (MINIMUM, 1), (1, 1), None),
        ("minimum-denominator-capacity", "div", (1, 1), (MINIMUM, 1), "Capacity(Product)"),
        ("minimum-divisor-cancel", "div", (2, 1), (MINIMUM, 1), None),
        ("negative-divisor", "div", (-3, 5), (-9, 10), None),
        ("zero-numerator", "div", ZERO, (MINIMUM, 1), None),
        ("minimum-self-subtract", "sub", (MINIMUM, 1), (MINIMUM, 1), None),
        ("minimum-subtract-positive", "sub", (MINIMUM, 1), (1, 1), "Capacity(Difference)"),
        ("maximum-add-one", "add", (MAXIMUM, 1), (1, 1), "Capacity(Sum)"),
        ("cap-intermediate-with-fittable-result", "add", (MAXIMUM, 2), (MAXIMUM, 2), "Capacity(Sum)"),
        ("minimum-times-half", "mul", (MINIMUM, 1), (1, 2), None),
        ("minimum-times-negative", "mul", (MINIMUM, 1), (-1, 1), "Capacity(Product)"),
        ("gcd-add", "add", (MAXIMUM - 1, MAXIMUM), (1, MAXIMUM), None),
        ("cross-cancel", "mul", (MAXIMUM, MAXIMUM - 1), (MAXIMUM - 1, MAXIMUM), None),
        ("minimum-negate", "neg", (MINIMUM, 1), ZERO, "Capacity(Negate)"),
        ("maximum-negate", "neg", (MAXIMUM, 1), ZERO, None),
        ("same-ratio", "cmp", (13, 21), (26, 42), None),
        ("negative-order", "cmp", (-13, 21), (-21, 34), None),
        ("signed-order-extremes", "cmp", (MINIMUM, 1), (MAXIMUM, 1), None),
        ("minimum-quotient-order", "cmp", (MINIMUM, MAXIMUM), (-1, 1), None),
        ("one-cross-product-too-wide", "cmp", (MAXIMUM, 1), (1, MAXIMUM), None),
        ("positive-quotient-fallback", "cmp", (MAXIMUM - 2, MAXIMUM - 1),
         (MAXIMUM - 1, MAXIMUM), None),
        ("negative-quotient-fallback", "cmp", (2 - MAXIMUM, MAXIMUM - 1),
         (1 - MAXIMUM, MAXIMUM), None),
    ]
    yield from boundaries
    rng = random.Random(162)
    for index in range(128):
        a = (rng.randrange(-(1 << 59), 1 << 59), rng.randrange(1, 1 << 56))
        b = (rng.choice((-1, 1)) * rng.randrange(1, 1 << 59), rng.randrange(1, 1 << 56))
        for op in ("add", "sub", "mul", "div", "cmp"):
            yield (f"seed-{index}-{op}", op, a, b, None)


OPERATORS = {"add": operator.add, "sub": operator.sub, "mul": operator.mul, "div": operator.truediv}


def oracle(case):
    _, operation, a, b, error = case
    if operation == "new":
        if a[1] <= 0:
            return "error:NonPositiveDenominator", 0, 0
        value = Fraction(*a)
        scratch = gcd(*a).bit_length()
    else:
        a = Fraction(*a)
        b = Fraction(*b)
        if operation == "cmp":
            order = "Less" if a < b else "Greater" if a > b else "Equal"
            if (a < 0) != (b < 0):
                scratch = 0
            else:
                crosses = (abs(a.numerator) * b.denominator, abs(b.numerator) * a.denominator)
                scratch = max((part.bit_length() for part in crosses if part <= MAXIMUM), default=0)
            return f"order:{order}", 0, scratch
        if operation == "div" and not b:
            return "error:DivisionByZero", 0, 0
        value = -a if operation == "neg" else OPERATORS[operation](a, b)
        scratch = None
    representable = MINIMUM <= value.numerator <= MAXIMUM and 0 < value.denominator <= MAXIMUM
    if error is not None:
        if representable != (case[0] == "cap-intermediate-with-fittable-result"):
            raise ValueError(f"wrong capacity control: {case[0]}")
        return f"error:{error}", 0, None
    if not representable:
        raise ValueError(f"unrepresentable reference result: {case[0]}")
    if case[0] == "minimum-self-divide":
        scratch = 128
    return (f"exact:{value.numerator}/{value.denominator}",
            max(abs(value.numerator).bit_length(), value.denominator.bit_length()), scratch)


def main():
    fixtures = tuple(cases())
    stream = "".join(
        f"{name}\t{op}\t{n}\t{d}\t{c}\t{e}\n" for name, op, (n, d), (c, e), _ in fixtures
    ).encode("ascii")
    reference = tuple(map(oracle, fixtures))
    rust = ("rustc", "+1.85.1")
    reports = []
    with tempfile.TemporaryDirectory(prefix="encabulator-p16b2-rational-") as temp:
        binary = Path(temp) / "scalar-replay.exe"
        for flags in ((), ("-O",)):
            subprocess.run([*rust, "--edition=2021", "-D", "warnings", *flags,
                            str(ROOT / "replay.rs"), "-o", str(binary)], check=True)
            report = subprocess.check_output([binary], input=stream)
            for line, case, expected in zip(report.decode().splitlines(), fixtures, reference, strict=True):
                name, result, retained, scratch = line.split("\t")
                retained, scratch = int(retained), int(scratch)
                output, width, expected_scratch = expected
                if (name, result, retained) != (case[0], output, width):
                    raise ValueError(f"exact oracle mismatch: {case[0]}")
                if not 0 <= scratch <= 128 or expected_scratch not in (None, scratch):
                    raise ValueError(f"unexpected scratch width: {name}")
            reports.append(report)
    if reports[0] != reports[1]:
        raise ValueError("Rust profiles disagreed")
    print(f"P16b.2 scalar replay passed {len(fixtures)} exact cases in debug and release")
    print(f"Fixture SHA-256 {sha256(stream).hexdigest()}")
    print(f"Result SHA-256 {sha256(reports[0]).hexdigest()}")


if __name__ == "__main__":
    main()
