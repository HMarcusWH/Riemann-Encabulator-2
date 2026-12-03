"""Independent Fraction minors and Cramer's rule for complete Krylov spans."""

from fractions import Fraction
from itertools import combinations, permutations
from math import prod
from pathlib import Path
from random import Random
import sys


def determinant(rows):
    n = len(rows)
    total = Fraction(0)
    for cols in permutations(range(n)):
        inversions = sum(cols[i] > cols[j] for i in range(n) for j in range(i + 1, n))
        total += (-1) ** inversions * prod(rows[i][col] for i, col in enumerate(cols))
    return total


def multiply(rows, vector):
    return [sum((a * b for a, b in zip(row, vector)), Fraction(0)) for row in rows]


def complete_span(rows, initial, image):
    n = len(rows)
    powers = [multiply(rows, initial) if image else initial]
    for _ in range(n):
        powers.append(multiply(rows, powers[-1]))
    rank = 0
    for order in range(n, 0, -1):
        if any(determinant([[powers[j][i] for j in cols] for i in chosen])
               for chosen in combinations(range(n), order)
               for cols in combinations(range(n), order)):
            rank = order
            break
    basis = powers[:rank]
    gram = [sum((a * b for a, b in zip(left, right)), Fraction(0))
            for left in basis for right in basis]
    relation = []
    for chosen in combinations(range(n), rank):
        minor = [[col[i] for col in basis] for i in chosen]
        denominator = determinant(minor)
        if not denominator:
            continue
        relation = [determinant([
            [powers[rank][i] if j == col else minor[row][j] for j in range(rank)]
            for row, i in enumerate(chosen)
        ]) / denominator for col in range(rank)]
        break
    if len(relation) != rank or any(
        sum((coefficient * vector[i] for coefficient, vector in zip(relation, basis)), Fraction(0))
        != powers[rank][i] for i in range(n)
    ):
        raise ArithmeticError("Cramer relation disagrees with all original Krylov rows")
    return rank, [x for col in basis for x in col], gram, relation


def encode(items):
    return ",".join(map(str, items)) or "-"


def fixtures():
    random = Random(88021)

    def scalar():
        return Fraction(random.randrange(-3, 4), random.randrange(1, 5))

    cases = [
        ([], []),
        ([[0, 1], [0, 0]], [0, 1]),
        ([[2, 1], [0, 2]], [0, 1]),
        ([[2, 0], [0, 3]], [1, 1]),
        ([[0, 0], [0, 3]], [1, 1]),
        ([[7, 0], [0, 7]], [1, -2]),
        ([[0, 0], [0, 0]], [1, 2]),
        ([[0, 1, 0], [0, 0, 1], [0, 0, 0]], [0, 0, 1]),
    ]
    for i in range(136):
        n = i % 5
        if i % 7 == 0:
            x, y = [scalar() for _ in range(n)], [scalar() for _ in range(n)]
            rows = [[a * b for b in y] for a in x]
        elif i % 7 == 1:
            rows = [[int(col == row + 1) for col in range(n)] for row in range(n)]
        elif i % 7 == 2:
            diagonal = [scalar() for _ in range(n)]
            rows = [[diagonal[row] if col == row else 0 for col in range(n)] for row in range(n)]
        else:
            rows = [[scalar() for _ in range(n)] for _ in range(n)]
        initial = [scalar() if i % 9 else 0 for _ in range(n)]
        cases.append((rows, initial))
    for rows, vector in cases:
        rows = [list(map(Fraction, row)) for row in rows]
        initial = list(map(Fraction, vector))
        for image in (False, True):
            rank, basis, gram, relation = complete_span(rows, initial, image)
            yield (len(rows), encode(x for row in rows for x in row), encode(initial),
                   "I" if image else "V", rank, encode(basis), encode(gram), encode(relation))


def run(root, write=False):
    rows = ["|".join(map(str, (f"REF-S08-K{i:03d}", *fields)))
            for i, fields in enumerate(fixtures(), 1)]
    expected = ("\n".join(rows) + "\n").encode()
    path = root / "tests" / "data" / "s08.tsv"
    if write:
        path.write_bytes(expected)
    if path.read_bytes() != expected:
        raise ArithmeticError("S08 fixtures differ from independent Fraction minor checks")
    for row in rows:
        print(f"REFERENCE_CASE {row.split('|')[0]}: PASS")


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["--write"]):
        raise SystemExit("usage: s08_reference.py [--write]")
    run(Path(__file__).resolve().parents[1], sys.argv[1:] == ["--write"])
