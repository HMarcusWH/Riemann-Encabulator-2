"""Reproduce the exact shared cases for public checked-wide operations."""

import argparse
from fractions import Fraction
from math import lcm
from pathlib import Path


FIXTURES = Path(__file__).resolve().parents[1] / "tests/fixtures/p16b2-production.tsv"


def require(condition, detail):
    if not condition:
        raise ArithmeticError(detail)


def encode(items):
    return ",".join(map(str, items)) or "-"


def certificate(case, a, r, tau):
    n, m = len(a), len(r[0])
    a_flat = [x for row in a for x in row]
    r_flat = [x for row in r for x in row]
    scale = lcm(*(Fraction(x).denominator for x in [*a_flat, *r_flat, tau]))
    scaled_a = [x * scale**2 for x in a_flat]
    scaled_r = [x * scale for x in r_flat]
    scaled_tau = tau * scale**2
    gram = [[sum(x * y for x, y in zip(left, right)) for right in r] for left in r]
    norm = sum((a[i][j] - tau * (i == j) - gram[i][j])**2 for i in range(n) for j in range(n))
    require(all(Fraction(x).denominator == 1 for x in [*scaled_a, *scaled_r, scaled_tau]), case)
    scaled_norm = sum((scaled_a[i*n+j] - scaled_tau * (i == j) -
                       sum(scaled_r[i*m+k]*scaled_r[j*m+k] for k in range(m)))**2
                      for i in range(n) for j in range(n))
    require(scaled_norm == scale**4 * norm, case)
    verdict = "Certified" if norm < tau**2 else "Inconclusive"
    args = ";".join((str(n), str(m), encode(a_flat), encode(r_flat), str(tau), str(scale),
                     encode(scaled_a), encode(scaled_r), str(scaled_tau)))
    return f"REF-P16B2-{case}", "certificate", args, verdict


def records():
    q = Fraction
    largest = 2**127 - 1
    operations = {
        "add": (q(largest - 1, largest), q(1, largest)),
        "sub": (q(-2**127), q(-2**127)),
        "mul": (q(largest, largest - 1), q(largest - 1, largest)),
        "div": (q(-3, 5), q(-9, 10)),
        "cmp": (q(largest, largest - 1), q(largest - 1, largest - 2)),
    }
    for mode, (a, b) in operations.items():
        expected = {"add": lambda: a + b, "sub": lambda: a - b, "mul": lambda: a*b,
                    "div": lambda: a/b, "cmp": lambda: (a > b) - (a < b)}[mode]()
        yield f"REF-P16B2-SCALAR-{mode.upper()}", "scalar", f"{mode};{a};{b}", str(expected)
    for identifier, fixed, terms in (
        ("ADAPTIVE", None, [q(1, 6), q(-1, 10), q(1, 15)]),
        ("FIXED", 60, [q(1, 6), q(-1, 10), q(1, 15)]),
        ("ZERO", None, [q(-1, 9), q(1, 9)]),
    ):
        denominator = fixed if fixed is not None else lcm(*(term.denominator for term in terms))
        require(all(denominator % term.denominator == 0 for term in terms), identifier)
        yield (f"REF-P16B2-ACCUMULATOR-{identifier}", "accumulator",
               f"{fixed if fixed is not None else '-'};{encode(terms)}",
               f"{denominator};{sum(terms)}")

    for case, values, vector in (
        ("SIGNED", [[q(1, 2), q(-1, 4)], [q(-1, 4), q(2, 3)]], [q(2), q(-1)]),
        ("ZERO", [], []),
    ):
        order = len(vector)
        energy = sum(x*y*values[i][j] for i,x in enumerate(vector) for j,y in enumerate(vector))
        args = f"{order};{encode(x for row in values for x in row)};{encode(vector)}"
        yield f"REF-P16B2-MATRIX-{case}", "matrix", args, str(energy)

    yield certificate("CERTIFICATE-FRACTION", [[q(5, 4)]], [[q(1, 2)]], q(1))
    yield certificate("CERTIFICATE-STRICT-EDGE", [[q(2)]], [[q(1)]], q(1, 2))
    yield certificate("CERTIFICATE-ZERO-COLUMN", [[q(1), q(0)], [q(0), q(1)]], [[], []], q(1))
    yield certificate("CERTIFICATE-SIGNED", [[q(5, 4),q(-1,4)],[q(-1,4),q(5,4)]],
                      [[q(1,2)],[q(-1,2)]], q(1))
    yield certificate("CERTIFICATE-UNIFORM-TRAP", [[q(5, 2)]], [[q(1)]], q(1, 2))


def run(write=False):
    cases = list(records())
    require(len({case[0] for case in cases}) == len(cases), "repeated fixture ID")
    raw = "# case\toperation\targuments\texpected\n" + "".join(
        "\t".join(row) + "\n" for row in cases
    )
    if write:
        FIXTURES.write_bytes(raw.encode("utf-8"))
    require(FIXTURES.read_bytes() == raw.encode("utf-8"), "wide-production fixture mismatch")
    for case, *_ in cases:
        print(f"REFERENCE_CASE {case}: PASS")
    print(f"PASS: {len(cases)} independent public wide arithmetic fixtures")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="regenerate the checked-in fixtures")
    run(parser.parse_args().write)
