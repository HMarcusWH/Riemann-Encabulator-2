"""Independent exact fixtures for the codimension-one completion prototype."""

from fractions import Fraction
from itertools import product


def dense_pair(matrix, left, right):
    return sum(
        left_value * entry * right_value
        for left_value, row in zip(left, matrix, strict=True)
        for entry, right_value in zip(row, right, strict=True)
    )


def rank(matrix):
    rows = [list(row) for row in matrix]
    pivots = 0
    for col in range(len(rows)):
        pivot = next((i for i in range(pivots, len(rows)) if rows[i][col]), None)
        if pivot is None:
            continue
        rows[pivots], rows[pivot] = rows[pivot], rows[pivots]
        for i in range(pivots + 1, len(rows)):
            scale = rows[i][col] / rows[pivots][col]
            rows[i] = [a - scale * b for a, b in zip(rows[i], rows[pivots], strict=True)]
        pivots += 1
    return pivots


def outcome(matrix, pivot, x):
    n = len(matrix)
    if any(matrix[i][j] != matrix[j][i] for i in range(n) for j in range(i)):
        return ("asymmetric",)

    probes = [tuple(int(j == i) - int(j == pivot) for j in range(n)) for i in range(n)]
    if any(dense_pair(matrix, left, right) for left in probes for right in probes):
        return ("nonmatching",)

    completion = [matrix[i][i] / 2 for i in range(n)]
    if any(matrix[i][j] != completion[i] + completion[j] for i in range(n) for j in range(n)):
        raise ArithmeticError("dense restriction disagrees with diagonal reconstruction")
    category = ("zero", "one", "at-most-two")[rank(matrix)]
    return "complete", category, ",".join(map(str, completion)), str(dense_pair(matrix, x, x))


def cases():
    fractional = (
        (1, -1, Fraction(7, 6)),
        (-1, -3, Fraction(-5, 6)),
        (Fraction(7, 6), Fraction(-5, 6), Fraction(4, 3)),
    )
    for pivot in range(3):
        yield f"fractional-p{pivot}", fractional, pivot, (2, -1, 3)

    yield "fractional-zero-sum", fractional, 1, (Fraction(1, 2), Fraction(-1, 2), 0)
    yield "singleton", ((1,),), 0, (Fraction(2, 3),)
    yield "negative-constant", ((Fraction(-3, 2),) * 3,) * 3, 1, (2, 1, -4)
    yield "zero-matrix", ((0,) * 3,) * 3, 2, (2, 1, -4)
    yield "false-constant-diagonal", ((1, 0, 0), (0, 1, 0), (0, 0, 1)), 0, (2, 1, -4)
    yield "asymmetric-zero-differences", ((0, 1), (0, 1)), 0, (2, 1)

    perturbed = [list(row) for row in fractional]
    perturbed[1][2] += Fraction(1, 10)
    perturbed[2][1] += Fraction(1, 10)
    yield "symmetric-off-diagonal-perturbation", perturbed, 0, (2, -1, 3)

    vector = Fraction(-2, 3), Fraction(3, 2), Fraction(-5, 4)
    for n in range(1, 4):
        coordinates = [(i, j) for i in range(n) for j in range(i + 1)]
        for ordinal, entries in enumerate(product((-1, 0, 1), repeat=len(coordinates))):
            matrix = [[0] * n for _ in range(n)]
            for (i, j), entry in zip(coordinates, entries, strict=True):
                matrix[i][j] = matrix[j][i] = entry
            for pivot in range(n):
                yield f"symmetric-n{n}-{ordinal}-p{pivot}", matrix, pivot, vector[:n]


def fixtures():
    requests = []
    results = []
    for case_id, raw_matrix, pivot, raw_x in cases():
        matrix = tuple(tuple(map(Fraction, row)) for row in raw_matrix)
        x = tuple(map(Fraction, raw_x))
        entries = ",".join(str(entry) for row in matrix for entry in row)
        requests.append(f"{case_id}\t{len(matrix)}\t{pivot}\t{entries}\t{','.join(map(str, x))}\n")
        results.append("\t".join((case_id, *outcome(matrix, pivot, x))) + "\n")
    return "".join(requests).encode("ascii"), "".join(results).encode("ascii"), len(requests)
