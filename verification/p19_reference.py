"""Independent exact finite-polynomial oracle for the production Rust fixtures."""

from fractions import Fraction
from math import comb, factorial
from pathlib import Path
from random import Random
import sys


def jets(poly, x, count):
    return [sum(Fraction(comb(k, j)) * a * x ** (k - j)
                for k, a in enumerate(poly) if k >= j) for j in range(count)]


def solve(matrix, values):
    """Dense exact monomial-coordinate elimination, including the determinant."""
    size = len(values)
    work = [row + [value] for row, value in zip(matrix, values)]
    determinant = Fraction(1)
    for k in range(size):
        pivot = next(row for row in range(k, size) if work[row][k] != 0)
        if pivot != k:
            work[k], work[pivot] = work[pivot], work[k]
            determinant *= -1
        divisor = work[k][k]
        determinant *= divisor
        work[k] = [value / divisor for value in work[k]]
        for row in range(size):
            if row != k:
                factor = work[row][k]
                work[row] = [a - factor * b for a, b in zip(work[row], work[k])]
    return [row[-1] for row in work], determinant


def encoded(values):
    return ",".join(map(str, values)) or "-"


def fixtures():
    random = Random(19003)

    def numbers(count):
        return [Fraction(random.randrange(-6, 7), random.randrange(1, 5))
                for _ in range(count)]

    for case in range(24):
        radius, count = case % 5, case % 7
        coefficients = numbers(2 * radius + 1)
        expected = [sum(a * x ** order for a, x in
                        zip(coefficients, range(-radius, radius + 1)))
                    for order in range(count)]
        yield "M", "moments", encoded(coefficients), count, encoded(expected)
    for case in range(16):
        radius = 1 + case % 5
        coefficients = numbers(2 * radius + 1)
        points = list(range(-radius, radius + 1))
        residual = [-sum(a * x ** j for a, x in zip(coefficients, points) if abs(x) > 1)
                    for j in range(3)]
        middle, _ = solve([[Fraction(x ** j) for x in (-1, 0, 1)]
                           for j in range(3)], residual)
        projected = coefficients[:radius - 1] + middle + coefficients[radius + 2:]
        yield "P", "projection", encoded(coefficients), encoded(projected)
    for case in range(20):
        poly = numbers(case % 10)
        if case % 3 == 0:
            poly += [Fraction(0)] * 3
        node, = numbers(1)
        count = case % 8
        yield "J", "jets", encoded(poly), node, count, encoded(jets(poly, node, count))
    for case in range(15):
        left, right, count = numbers(case % 5), numbers(case % 6), case % 9
        expected = [sum(a * b for i, a in enumerate(left)
                        for j, b in enumerate(right) if i + j == k) for k in range(count)]
        yield "T", "product", encoded(left), encoded(right), count, encoded(expected)
    for order in (0, 1, 2, 3, 5, 9, 20, 32):
        derivative, = numbers(1)
        yield "D", "derivative", derivative, order, derivative / factorial(order)
    for case in range(30):
        population = [Fraction(-2), Fraction(-1, 2), Fraction(0),
                      Fraction(1, 3), Fraction(3, 2)]
        nodes = random.sample(population, case % 5)
        multiplicities = [random.randrange(1, 4) for _ in nodes]
        size = sum(multiplicities)
        values = numbers(size)
        matrix = [[Fraction(comb(k, j)) * node ** (k - j) if k >= j else Fraction(0)
                   for k in range(size)] for node, count in zip(nodes, multiplicities)
                  for j in range(count)]
        expected, determinant = solve(matrix, values)
        yield ("H", "hermite", encoded(nodes), encoded(multiplicities), encoded(values),
               encoded(expected), determinant)


def run(root, write=False):
    target = root / "tests" / "data" / "p19.tsv"
    rows = []
    counts = {}
    for family, *fields in fixtures():
        counts[family] = counts.get(family, 0) + 1
        case_id = f"REF-P19-{family}{counts[family]:02d}"
        rows.append("|".join(map(str, (case_id, *fields))))
    encoded_rows = ("\n".join(rows) + "\n").encode()
    if write:
        target.write_bytes(encoded_rows)
    if target.read_bytes() != encoded_rows:
        raise ArithmeticError("P19 fixtures differ from independent exact arithmetic")
    for row in rows:
        print(f"REFERENCE_CASE {row.split('|')[0]}: PASS")


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["--write"]):
        raise SystemExit("usage: p19_reference.py [--write]")
    run(Path(__file__).resolve().parents[1], sys.argv[1:] == ["--write"])
