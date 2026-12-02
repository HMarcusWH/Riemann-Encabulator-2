"""Independent exact reference cases for canonical Schur response and inertia."""

from fractions import Fraction as Q
from itertools import combinations, permutations
from math import prod
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]


def encoded(values):
    return ",".join(map(str, values))


def square(matrix, vector):
    return sum(left * entry * right for left, row in zip(vector, matrix, strict=True)
               for entry, right in zip(row, vector, strict=True))


def determinant(matrix):
    indices = range(len(matrix))
    return sum((-1) ** sum(p[i] > p[j] for i, j in combinations(indices, 2))
               * prod(matrix[i][j] for i, j in enumerate(p))
               for p in permutations(indices))


def variations(coefficients):
    signs = [value > 0 for value in coefficients if value]
    return sum(left != right for left, right in zip(signs, signs[1:]))


def symmetric_inertia(matrix):
    order = len(matrix)
    coefficients = []
    for size in range(order + 1):
        coefficient = sum(determinant([[matrix[i][j] for j in minor] for i in minor])
                          for minor in combinations(range(order), size))
        coefficients.append((-1) ** size * coefficient)
    positive = variations(coefficients)
    negative = variations([(-1) ** k * value for k, value in enumerate(coefficients)])
    return positive, negative, order - positive - negative


def records():
    a = Q(2)
    b = Q(4)
    response = (b / a, Q(0))
    yield "p21a", "REF-P21A-KERNEL-ROW-RANGE", encoded(response)

    regular = ((a, 0, b), (0, 0, 0), (b, 0, 0))
    resonant = ((a, 0, b), (0, 0, 1), (b, 1, 0))
    yield "p21a", "REF-P21A-WITNESS-ENERGIES", str(square(regular, (-response[0], 0, 1))), str(square(resonant, (0, -1, 2)))

    target = ((5, 7), (7, 8))
    coupling = (2, 3)
    block = [target[i][j] - coupling[i] * coupling[j] for i in range(2) for j in range(2)]
    yield "p21a", "REF-P21A-BLOCK-COMPLEMENT", encoded(block)

    pair = ((0, 0, 2), (0, 0, 3), (2, 3, 0))
    yield "p21b", "REF-P21B-PAIR-AND-NULL", encoded(symmetric_inertia(pair))

    counts = [0, 0, 0, 0]
    for a in range(4):
        for b in range(-4, 5):
            for c in range(-4, 5):
                if a == 0 and b != 0:
                    counts[0] += 1
                else:
                    det = a * c - b * b
                    negative = c < 0 or det < 0
                    counts[1 if negative else 2] += 1
                    counts[3] += not negative and (det == 0 if a else c == 0)
    yield "p21c", "REF-P21C-SCALAR-CLASSIFICATION", encoded(counts)

    matrix = ((2, 4, 2), (4, 5, 1), (2, 1, -6))
    prefixes = [[row[:n] for row in matrix[:n]] for n in range(1, len(matrix) + 1)]
    determinants = [determinant(prefix) for prefix in prefixes]
    scalars = [Q(det, previous) for det, previous in zip(determinants, [1, *determinants[:-1]], strict=True)]
    inertias = ";".join(encoded(symmetric_inertia(prefix)) for prefix in prefixes)
    yield "p21c", "REF-P21C-REGULAR-LEDGER", encoded(scalars), encoded(determinants), inertias


def run(root=ROOT, write=False):
    rows = {kind: [] for kind in ("p21a", "p21b", "p21c")}
    for kind, *fields in records():
        rows[kind].append("|".join(fields))
    for kind, cases in rows.items():
        fixture = root / "tests" / "fixtures" / f"{kind}.tsv"
        expected = ("\n".join(cases) + "\n").encode("ascii")
        if write:
            fixture.write_bytes(expected)
        if fixture.read_bytes() != expected:
            raise ArithmeticError(f"{kind} fixture differs from the independent exact reference")
        for case in cases:
            print(f"REFERENCE_CASE {case.split('|', 1)[0]}: PASS")


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["--write"]):
        raise SystemExit("usage: p21_reference.py [--write]")
    run(write=sys.argv[1:] == ["--write"])
