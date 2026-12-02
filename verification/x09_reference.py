"""Dense exact factorial Laplace entries and rational determinant oracle."""

from fractions import Fraction
from itertools import product
from math import factorial
from pathlib import Path
from random import Random
import sys


def determinant(matrix):
    cells = [row[:] for row in matrix]
    result = Fraction(1)
    for k in range(len(cells)):
        pivot = next((i for i in range(k, len(cells)) if cells[i][k]), None)
        if pivot is None:
            return 0
        if pivot != k:
            cells[k], cells[pivot] = cells[pivot], cells[k]
            result *= -1
        divisor = cells[k][k]
        result *= divisor
        for i in range(k + 1, len(cells)):
            scale = cells[i][k] / divisor
            for j in range(k + 1, len(cells)):
                cells[i][j] -= scale * cells[k][j]
    return result


def vector(values):
    return ",".join(map(str, values)) or "-"


def run(root, write=False):
    target = root / "tests" / "data" / "x09.tsv"
    random = Random(900)
    pool = list(map(Fraction, ("1/2", "1", "3/2", "2", "5/2")))
    rows = []
    for case in range(50):
        nodes = random.sample(pool, case % 4)
        counts = [random.randrange(1, 4) for _ in nodes]
        if sum(counts) > 6:
            counts[-1] = 1
        slots = [(node, k) for node, count in zip(nodes, counts) for k in range(count)]
        matrix = [[factorial(k + j) / (x + y)**(k + j + 1)
                   for y, j in slots] for x, k in slots]
        value = determinant(matrix)
        if value <= 0:
            raise ArithmeticError("X09 Laplace Gram must have positive determinant")
        signed = [matrix[i][j] * (-1)**(slots[i][1] + slots[j][1])
                  for i, j in product(range(len(slots)), repeat=2)]
        rows.append("|".join(map(str, (f"REF-X09-{case:03d}", vector(nodes), vector(counts),
                                      vector(a for row in matrix for a in row), vector(signed), value))))
    expected = ("\n".join(rows) + "\n").encode()
    if write:
        target.write_bytes(expected)
    if target.read_bytes() != expected:
        raise ArithmeticError("X09 exact Gram fixture mismatch")
    for row in rows:
        print(f"REFERENCE_CASE {row.split('|')[0]}: PASS")


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["--write"]):
        raise SystemExit("usage: x09_reference.py [--write]")
    run(Path(__file__).resolve().parents[1], sys.argv[1:] == ["--write"])
