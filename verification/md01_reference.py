"""Regenerate or verify MD01 fixtures using Python integers and Fraction."""

import argparse
from fractions import Fraction
from math import gcd
from pathlib import Path
from random import Random


ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "profiles/arbitrary-precision/tests/fixtures/md01.tsv"


def rational_text(value):
    return f"{value.numerator}/{value.denominator}"


def integer_results(left, right):
    division = "division-by-zero"
    if right:
        quotient, remainder = divmod(left, abs(right))
        if right < 0:
            quotient = -quotient
        division = f"{quotient},{remainder}"
    return ";".join(map(str, (left + right, left - right, left * right, division, gcd(left, right))))


def rational_results(left_parts, right_parts):
    left = Fraction(*left_parts)
    right = Fraction(*right_parts)
    division = rational_text(left / right) if right else "division-by-zero"
    order = "less" if left < right else "greater" if left > right else "equal"
    values = (left, right, left + right, left - right, left * right)
    return ";".join((*map(rational_text, values), division, order))


def cases():
    random = Random(1701)
    integer_pairs = [(0, 0), (0, -4), (9, -4), (-9, 4), (-9, -4), (-12, -4)]
    integer_pairs.extend(
        (random.randrange(-(1 << 30), 1 << 30), random.randrange(-(1 << 30), 1 << 30))
        for _ in range(24)
    )
    for index, (left, right) in enumerate(integer_pairs):
        yield f"REF-MD01-CI-{index:02d}", "integers", 80, left, right, integer_results(left, right)

    rational_pairs = [
        ((-6, -8), (9, 12)),
        ((0, -11), (-6, 9)),
        ((-6, 9), (0, 11)),
        ((-6, 9), (-7, 11)),
        ((-2, 5), (3, -7)),
        ((7, 15), (-11, 25)),
    ]
    rational_pairs.extend(
        ((random.randrange(-100000, 100000), random.randrange(1, 100000)),
         (random.randrange(-100000, 100000), -random.randrange(1, 100000)))
        for _ in range(24)
    )
    for index, (left, right) in enumerate(rational_pairs):
        yield (f"REF-MD01-CQ-{index:02d}", "rationals", 80, rational_text_parts(left),
               rational_text_parts(right), rational_results(left, right))

    signed_min = -(1 << 127)
    signed_max = (1 << 127) - 1
    large = (1 << 257) + 35
    for index, (left, right) in enumerate(((signed_min, -1), (signed_max, signed_min),
                                           (large, -19), (-large, 19), (-large, -19))):
        yield f"REF-MD01-WI-{index:02d}", "integers", 300, left, right, integer_results(left, right)

    for index, (left, right) in enumerate((((signed_min, -9), (signed_max, 13)),
                                           ((large, 19), (-19, large)),
                                           ((large, -27), (large, 27)))):
        yield (f"REF-MD01-WQ-{index:02d}", "rationals", 600, rational_text_parts(left),
               rational_text_parts(right), rational_results(left, right))

    # Each capacity control names a boundary of the public policy. Expected
    # successful rational values are independently reduced by Fraction.
    controls = (
        ("parse", 7, "+000127", "-", 127),
        ("parse", 8, "-000128", "-", -128),
        ("parse", 1, "-0000", "-", 0),
        ("parse", 7, "127", "-", 127),
        ("parse", 7, "128", "-", "capacity"),
        ("parse", 7, "-128", "-", "capacity"),
        ("parse", 7, "+", "-", "invalid-integer"),
        ("parse", 7, "1_2", "-", "invalid-integer"),
        ("parse", 7, "10000000", "-", "capacity"),
        ("parse", 128, str(signed_min), "-", signed_min),
        ("parse", 127, str(signed_min), "-", "capacity"),
        ("iadd", 7, 127, 1, "capacity"),
        ("iadd", 7, 128, -128, "capacity"),
        ("isub", 8, -255, 1, "capacity"),
        ("imul", 7, 127, 2, "capacity"),
        ("imul", 7, 12, 12, "capacity"),
        ("construct", 7, "64/-96", "-", rational_text(Fraction(64, -96))),
        ("construct", 7, "0/-127", "-", rational_text(Fraction(0, -127))),
        ("construct", 8, "-128/-256", "-", "capacity"),
        ("construct", 7, "0/0", "-", "division-by-zero"),
        ("qmul", 7, "127/63", "-63/127", rational_text(Fraction(127, 63) * Fraction(-63, 127))),
        ("qmul", 7, "127/1", "127/1", "capacity"),
        ("qdiv", 7, "127/63", "127/63", rational_text(Fraction(127, 63) / Fraction(127, 63))),
        ("qdiv", 7, "127/63", "0/1", "division-by-zero"),
        ("qadd", 7, "1/127", "-1/125", "capacity"),
        ("qadd", 7, "63/126", "-17/34", rational_text(Fraction(63, 126) + Fraction(-17, 34))),
        ("qcmp", 7, "126/127", "124/125", "capacity"),
        ("qcmp", 7, "126/127", "124/127", "greater"),
    )
    for index, control in enumerate(controls):
        yield f"REF-MD01-L-{index:02d}", *control


def rational_text_parts(parts):
    numerator, denominator = parts
    return f"{numerator}/{denominator}"


def run(write=False):
    rows = tuple(cases())
    header = ("id", "operation", "bits", "left", "right", "expected")
    expected = ("\n".join("\t".join(map(str, row)) for row in (header, *rows)) + "\n").encode("ascii")
    if write:
        FIXTURE.write_bytes(expected)
    if FIXTURE.read_bytes() != expected:
        raise ValueError(f"MD01 exact fixture mismatch: {FIXTURE}")
    for case, *_ in rows:
        print(f"REFERENCE_CASE {case}: PASS")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--write", action="store_true", help="regenerate the committed fixture")
    mode.add_argument("--check", action="store_true", help="verify the committed fixture (default)")
    run(parser.parse_args().write)
