"""Finite signed atomic tables from a dictionary of exact rational sums."""

from fractions import Fraction
from pathlib import Path
from random import Random
import sys


def run(root, write=False):
    target = root / "tests" / "data" / "x19.tsv"
    random = Random(19019)
    points = [Fraction(-2), Fraction(-1, 2), Fraction(0), Fraction(1, 3), Fraction(2)]
    rows = []
    for case in range(72):
        supplied = [(random.choice(points), Fraction(random.randrange(-5, 6), random.randrange(1, 8)))
                    for _ in range(case % 13)]
        merged = {}
        for point, mass in supplied:
            merged[point] = merged.get(point, Fraction(0)) + mass
        canonical = sorted((point, mass) for point, mass in merged.items() if mass)
        positive = sum(max(mass, 0) for _, mass in canonical)
        negative = sum(max(-mass, 0) for _, mass in canonical)
        weights = [Fraction(random.randrange(-4, 5), random.randrange(1, 8)) for _ in canonical]
        weighted = [mass * weight for (_, mass), weight in zip(canonical, weights)]
        atoms = lambda table: ",".join(f"{point}:{mass}" for point, mass in table) or "-"
        numbers = lambda values: ",".join(map(str, values)) or "-"
        rows.append("|".join((f"REF-X19-{case:03d}", atoms(supplied), atoms(canonical),
                              numbers(weights), numbers([positive, negative, positive+negative,
                                                         sum(weighted), sum(map(abs, weighted))]))))
    expected = ("\n".join(rows) + "\n").encode()
    if write:
        target.write_bytes(expected)
    if target.read_bytes() != expected:
        raise ArithmeticError("X19 fixtures differ from exact positional coalescence")
    for row in rows:
        print(f"REFERENCE_CASE {row.split('|')[0]}: PASS")


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["--write"]):
        raise SystemExit("usage: x19_reference.py [--write]")
    run(Path(__file__).resolve().parents[1], sys.argv[1:] == ["--write"])
