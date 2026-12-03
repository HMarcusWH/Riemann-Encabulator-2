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


def innovation_rows():
    cases = (
        ((), (), "power", (), Fraction(3, 5), "valid"),
        ((), (), "power", (), Fraction(0), "valid"),
        ((1,), (1,), "power", (2,), Fraction(7, 3), "valid"),
        ((1, 2), (1, 1), "power", (-1, 3), Fraction(2), "valid"),
        ((Fraction(3, 2),), (2,), "derivative", (2, -3), Fraction(0), "valid"),
        ((1,), (2,), "power", (1, 0), Fraction(-1, 4), "negative-residual"),
        ((1,), (2,), "power", (1, 0), Fraction(1, 4), "bad-response"),
        ((1,), (2,), "derivative", (1, 0), Fraction(1, 4), "bad-border"),
        ((1,), (2,), "derivative", (1, 0), Fraction(1, 4), "bad-gram"),
    )
    for index, (nodes, counts, convention, response, margin, control) in enumerate(cases, 1):
        slots = [(Fraction(node), k) for node, count in zip(nodes, counts) for k in range(count)]
        gram = [[factorial(k + j) / (x + y)**(k + j + 1)
                 * (-1 if convention == "derivative" and (k + j) % 2 else 1)
                 for y, j in slots] for x, k in slots]
        coupling = [sum(a * x for a, x in zip(row, response)) for row in gram]
        norm = sum(a * x for a, x in zip(coupling, response)) + margin
        bordered = [row + [value] for row, value in zip(gram, coupling)] + [coupling + [norm]]
        if control == "bad-response":
            response = (response[0] + 1, *response[1:])
        if control == "bad-border":
            bordered[0][-1] += 1
        if control == "bad-gram":
            gram[0][0] += 1
            bordered[0][0] += 1
        expected = "none"
        if control in ("valid", "negative-residual"):
            # Compute the Schur scalar independently from dense determinants.
            residual = determinant(bordered) / determinant(gram)
            if residual != margin:
                raise ArithmeticError("X09 bordered determinant differs from the declared residual")
            if residual >= 0:
                expected = vector((norm - residual, residual))
        yield "|".join((f"REF-X09-INNOVATION-{index:02}", vector(nodes), vector(counts),
                        convention, vector(a for row in gram for a in row),
                        vector(a for row in bordered for a in row), vector(coupling),
                        vector(response), expected))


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
    groups = ((target, rows), (target.with_name("x09_innovation.tsv"), list(innovation_rows())))
    for path, group in groups:
        expected = ("\n".join(group) + "\n").encode()
        if write:
            path.write_bytes(expected)
        if path.read_bytes() != expected:
            raise ArithmeticError(f"X09 exact fixture mismatch: {path.name}")
        for row in group:
            print(f"REFERENCE_CASE {row.split('|')[0]}: PASS")


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["--write"]):
        raise SystemExit("usage: x09_reference.py [--write]")
    run(Path(__file__).resolve().parents[1], sys.argv[1:] == ["--write"])
