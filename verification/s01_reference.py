"""Exact residual iteration with a two-dimensional dense Fraction inverse."""

from fractions import Fraction
from pathlib import Path
from random import Random
import sys


def dot(left, right):
    return sum(a * b for a, b in zip(left, right))


def apply(matrix, vector):
    return [dot(row, vector) for row in matrix]


def norm2(matrix, vector):
    return dot(vector, apply(matrix, vector))


def flat(values):
    return ",".join(map(str, values))


def run(root, write=False):
    target = root / "tests" / "data" / "s01.tsv"
    random = Random(101)
    gx = [[Fraction(2), Fraction(1)], [Fraction(1), Fraction(3)]]
    gy = [[Fraction(4), Fraction(-1)], [Fraction(-1), Fraction(2)]]
    inverse_x = [[Fraction(3, 5), Fraction(-1, 5)], [Fraction(-1, 5), Fraction(2, 5)]]
    rows = []
    for case in range(72):
        entries = [Fraction(random.randrange(-4, 5), random.randrange(1, 4))
                   for _ in range(4)] if case % 7 else [Fraction(0)]*4
        a = [entries[:2], entries[2:]]
        residual = [Fraction(random.randrange(-5, 6), random.randrange(1, 4)) for _ in range(2)]
        v = apply(inverse_x, apply(list(zip(*a)), apply(gy, residual)))
        image = apply(a, v)
        v2, w2 = norm2(gx, v), norm2(gy, image)
        step = v2/w2 if w2 else Fraction(0)
        after = [e - step*w for e, w in zip(residual, image)]
        decrease = norm2(gy, residual) - norm2(gy, after)
        if decrease < 0:
            raise ArithmeticError("adaptive exact descent")
        rows.append("|".join((f"REF-S01-{case:03d}", flat(entries), flat(residual),
                              flat(after), str(step), str(decrease))))
    expected = ("\n".join(rows) + "\n").encode()
    if write:
        target.write_bytes(expected)
    if target.read_bytes() != expected:
        raise ArithmeticError("S01 independently generated trace fixture mismatch")
    for row in rows:
        print(f"REFERENCE_CASE {row.split('|')[0]}: PASS")


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["--write"]):
        raise SystemExit("usage: s01_reference.py [--write]")
    run(Path(__file__).resolve().parents[1], sys.argv[1:] == ["--write"])
