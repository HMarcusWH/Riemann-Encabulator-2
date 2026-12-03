"""Finite Laguerre oracles from binomial coefficients and factorial moments."""

from fractions import Fraction
from math import comb, factorial
from pathlib import Path
import sys


def run(root, write=False):
    target = root / "tests" / "data" / "x04.tsv"
    rows = []
    for n in range(13):
        coefficients = [(-1) ** (n - k) * comb(n, k) * (factorial(n) // factorial(k))
                        for k in range(n + 1)]
        moments = [sum(a * factorial(k + degree) for k, a in enumerate(coefficients))
                   for degree in range(n + 1)]
        if moments != [0] * n + [factorial(n)**2]:
            raise ArithmeticError("X04 factorial moment orthogonality")
        for d, delta in enumerate((Fraction(1, 2), Fraction(2, 3), Fraction(3, 5), Fraction(5, 2))):
            scaled = factorial(n)**2 / (2 * delta)**(2 * n + 1)
            rows.append("|".join(map(str, (f"REF-X04-{n:02d}-{d}", n, delta, scaled,
                                           ",".join(map(str, coefficients)), factorial(n)**2))))
    expected = ("\n".join(rows) + "\n").encode()
    if write:
        target.write_bytes(expected)
    if target.read_bytes() != expected:
        raise ArithmeticError("X04 fixtures differ from independent Laguerre calculation")
    for row in rows:
        print(f"REFERENCE_CASE {row.split('|')[0]}: PASS")


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["--write"]):
        raise SystemExit("usage: x04_reference.py [--write]")
    run(Path(__file__).resolve().parents[1], sys.argv[1:] == ["--write"])
