"""Independent exact reference for the finite real signed Pick operations."""

from fractions import Fraction
from itertools import product
from pathlib import Path
import sys


FIXTURE = "tests/fixtures/x15.tsv"


def rows():
    poles, points = (-2, 1), (-3, 0, 2, 0)
    cauchy = [Fraction(1, pole - point) for pole, point in product(poles, points)]
    for a, b in product(range(-3, 4), repeat=2):
        # Form all entries through an independent direct rational-product
        # formula, and separately retain the complete evaluation matrix.
        gram = [sum(Fraction(weight, (pole - x) * (pole - y))
                    for pole, weight in zip(poles, (a, b), strict=True))
                for x, y in product(points, repeat=2)]
        yield f"REF-X15-SAMPLE-{a + 3}-{b + 3}", [*cauchy, *gram]

    # Distinct poles and three distinct samples give a congruence with the
    # residue diagonal. One repeated sample leaves only the scalar form.
    weighted_atoms = [(0, 3), (2, -2), (5, 0)]
    signs = [sum(weight > 0 for _, weight in weighted_atoms),
             sum(weight < 0 for _, weight in weighted_atoms)]
    yield "REF-X15-INERTIA-SURJECTIVE", [*signs, 3 - sum(signs), *signs, 1]
    energy = sum(Fraction(weight, (pole + 1) ** 2) for pole, weight in weighted_atoms)
    scalar_signs = [int(energy > 0), int(energy < 0)]
    yield "REF-X15-INERTIA-REPEATED", [*scalar_signs, 3 - sum(scalar_signs), *signs, 0]
    stieltjes = sum(Fraction(weight, pole - 3) for pole, weight in [(1, 0), (4, 3)])
    yield "REF-X15-SAMPLE-RETAINED-ZERO", [stieltjes]
    yield "REF-X15-SAMPLE-EMPTY", [0]


def run(root, write=False):
    data = list(rows())
    raw = "".join("|".join((case, *map(str, values))) + "\n" for case, values in data).encode()
    fixture = root / FIXTURE
    if write:
        fixture.write_bytes(raw)
    if fixture.read_bytes() != raw:
        raise ArithmeticError("X15 fixtures differ from independent rational products")
    for case, _ in data:
        print(f"REFERENCE_CASE {case}: PASS")


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["--write"]):
        raise SystemExit("usage: x15_reference.py [--write]")
    run(Path(__file__).resolve().parents[1], sys.argv[1:] == ["--write"])
