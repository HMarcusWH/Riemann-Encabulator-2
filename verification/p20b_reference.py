"""Dense arbitrary-precision system generator for P20b public Rust execution."""

from fractions import Fraction
from pathlib import Path
from random import Random
import sys


def rank(rows, width):
    """Gauss-Jordan on a copied matrix, independent of the Rust LU factor."""
    a = [list(row) for row in rows]
    current = 0
    for col in range(width):
        pivot = next((i for i in range(current, len(a)) if a[i][col]), None)
        if pivot is None:
            continue
        a[current], a[pivot] = a[pivot], a[current]
        denominator = a[current][col]
        a[current] = [x / denominator for x in a[current]]
        for row in range(len(a)):
            if row != current:
                coefficient = a[row][col]
                a[row] = [x - coefficient * y for x, y in zip(a[row], a[current])]
        current += 1
    return current


def run(root, write=False):
    random = Random(20002)
    target = root / "tests" / "data" / "p20b.tsv"
    rows = []
    for case in range(144):
        m, n = case % 6, (case // 6) % 6

        def value():
            return Fraction(random.randrange(-5, 6), random.randrange(1, 5))

        inner = case % 4
        left = [[value() for _ in range(inner)] for _ in range(m)]
        right = [[value() for _ in range(n)] for _ in range(inner)]
        a = [[sum((left[i][k] * right[k][j] for k in range(inner)), Fraction(0))
              for j in range(n)] for i in range(m)]
        x = [value() for _ in range(n)]
        consistent = [sum((c * v for c, v in zip(row, x)), Fraction(0)) for row in a]
        supplied = [[value() for _ in range(m)] for _ in range(2)]
        known_rank = rank(a, n)
        for column, b in enumerate([consistent, *supplied]):
            solvable = rank([row + [v] for row, v in zip(a, b)], n + 1) == known_rank
            entries = ",".join(str(x) for row in a for x in row) or "-"
            outcomes = ",".join(map(str, b)) or "-"
            rows.append("|".join(map(str, (f"REF-P20B-{case:03d}-{column}",
                                           m, n, entries, outcomes, known_rank, int(solvable)))))
    expected = ("\n".join(rows) + "\n").encode()
    if write:
        target.write_bytes(expected)
    if target.read_bytes() != expected:
        raise ArithmeticError("P20b exact systems differ from the dense oracle")
    for row in rows:
        print(f"REFERENCE_CASE {row.split('|')[0]}: PASS")


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["--write"]):
        raise SystemExit("usage: p20b_reference.py [--write]")
    run(Path(__file__).resolve().parents[1], sys.argv[1:] == ["--write"])
