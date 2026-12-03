"""Reproduce the exact observation and minimum-norm recovery fixtures."""

import argparse
from fractions import Fraction
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def require(condition, message):
    if not condition:
        raise ArithmeticError(message)


def encode(values):
    return ",".join(map(str, values)) or "-"


def flat(matrix):
    return (value for row in matrix for value in row)


def dot(left, right):
    return sum((a * b for a, b in zip(left, right, strict=True)), Fraction())


def transpose(matrix, columns):
    return [tuple(row[i] for row in matrix) for i in range(columns)]


def multiply(left, right, columns):
    right_columns = transpose(right, columns)
    return [tuple(dot(row, col) for col in right_columns) for row in left]


def rref(matrix, columns):
    reduced = [list(map(Fraction, row)) for row in matrix]
    pivots = []
    for column in range(columns):
        rank = len(pivots)
        pivot = next((i for i in range(rank, len(reduced)) if reduced[i][column]), None)
        if pivot is None:
            continue
        reduced[pivot], reduced[rank] = reduced[rank], reduced[pivot]
        scale = reduced[rank][column]
        reduced[rank] = [value / scale for value in reduced[rank]]
        for i, row in enumerate(reduced):
            if i != rank and row[column]:
                reduced[i] = [a - row[column] * b for a, b in zip(row, reduced[rank], strict=True)]
        pivots.append(column)
    return reduced, pivots


def nullspace(matrix, columns):
    reduced, pivots = rref(matrix, columns)
    basis = []
    for free in range(columns):
        if free in pivots:
            continue
        vector = [Fraction()] * columns
        vector[free] = Fraction(1)
        for i, pivot in enumerate(pivots):
            vector[pivot] = -reduced[i][free]
        basis.append(tuple(vector))
    require(len(pivots) + len(basis) == columns, "nullspace dimensions")
    require(all(not dot(row, vector) for row in matrix for vector in basis), "nullspace residual")
    return basis


def observation(case, operation, n, transition, sensors, horizon):
    # Form each full transition power before multiplying it by the sensors.
    # The Rust implementation instead streams individual observation rows.
    power = [tuple(Fraction(i == j) for j in range(n)) for i in range(n)]
    stacked = []
    for _ in range(horizon):
        stacked.extend(multiply(sensors, power, n))
        power = multiply(power, transition, n)
    gram = multiply(transpose(stacked, n), stacked, n)
    args = ";".join((str(n), str(len(sensors)), str(horizon), encode(flat(transition)), encode(flat(sensors))))
    expected = [encode(flat(gram))]
    if operation == "kernel":
        basis = nullspace(stacked, n)
        expected.extend((str(len(basis)), encode(flat(transpose(basis, n)))))
    expected.append(str(horizon >= n).lower())
    return f"REF-X08-{case}", operation, args, ";".join(expected)


def recovery(case, measurements, target):
    m, n = len(measurements), len(target)
    args = ";".join((str(m), str(n), encode(flat(measurements)), encode(target)))
    equations = transpose(measurements, n)
    kernel = nullspace(equations, m)
    # Add orthogonality to every free direction of A^T r = target.
    # The consistent augmented system thereby has a unique solution.
    augmented = [(*row, value) for row, value in zip(equations, target, strict=True)]
    augmented.extend((*row, Fraction()) for row in kernel)
    reduced, pivots = rref(augmented, m)
    inconsistent = any(not any(row[:m]) and row[m] for row in reduced)
    if inconsistent:
        obstruction = next((row for row in nullspace(measurements, n) if dot(row, target)), None)
        require(obstruction is not None, f"{case} missing obstruction")
        expected = ("unrecoverable", encode(obstruction))
    else:
        require(pivots == list(range(m)), f"{case} estimator is not unique")
        estimator = tuple(row[m] for row in reduced[:m])
        require(all(dot(row, estimator) == value for row, value in zip(equations, target, strict=True)),
                f"{case} recovery residual")
        require(all(not dot(row, estimator) for row in kernel), f"{case} norm orthogonality")
        expected = ("recovered", encode(estimator), str(dot(estimator, estimator)))
    return f"REF-X08-{case}", "recovery", args, ";".join(expected)


def records():
    q = Fraction
    shift = [(0, 1, 0), (0, 0, 1), (0, 0, 0)]
    sensor = [(q(2, 3), 0, 0)]
    identity = [(1, 0), (0, 1)]
    yield observation("GRAM-RATIONAL", "gram", 2, [(q(1, 2), q(-2, 3)), (1, q(1, 3))],
                      [(q(2, 5), 1), (q(-1, 2), 0)], 3)
    yield observation("GRAM-PREFIX", "gram", 3, shift, sensor, 1)
    yield observation("GRAM-EMPTY-STATE", "gram", 0, [], [(), ()], 0)
    yield observation("KERNEL-DEPENDENT-SENSORS", "kernel", 3,
                      [(q(1, 2), 0, 0), (0, q(1, 2), 0), (0, 0, -1)],
                      [(q(1, 2), 1, 0), (1, 2, 0)], 3)
    yield observation("KERNEL-PREFIX", "kernel", 3, shift, sensor, 2)
    yield observation("KERNEL-SATURATED", "kernel", 3, shift, sensor, 3)
    yield observation("KERNEL-NO-SENSORS", "kernel", 2, identity, [], 2)
    yield observation("KERNEL-EMPTY-STATE", "kernel", 0, [], [(), ()], 1)
    yield recovery("RECOVERY-RATIONAL", [(q(1, 2), 1), (0, q(2, 3)), (q(3, 2), -1)], (q(2, 3), q(-1, 5)))
    yield recovery("RECOVERY-DUPLICATE", [(q(1, 2), 1), (q(1, 2), 1), (1, 2)], (q(3, 2), 3))
    yield recovery("RECOVERY-INCONSISTENT", [(q(1, 2), 1), (-1, -2)], (0, 1))
    yield recovery("RECOVERY-NO-MEASUREMENTS", [], (0, q(1, 3)))
    yield recovery("RECOVERY-EMPTY-ZERO-TARGET", [], (0, 0))
    yield recovery("RECOVERY-EMPTY-STATE", [(), ()], ())


def run(root=ROOT, write=False):
    path = root / "tests" / "fixtures" / "x08.tsv"
    rows = list(records())
    require(len({case[0] for case in rows}) == len(rows), "repeated X08 fixture ID")
    fixture = "# case\toperation\targuments\texpected\n" + "".join(
        "\t".join(row) + "\n" for row in rows
    )
    expected_bytes = fixture.encode("utf-8")
    if write:
        path.write_bytes(expected_bytes)
    require(path.read_bytes() == expected_bytes, "X08 fixture mismatch")
    for case, *_ in rows:
        print(f"REFERENCE_CASE {case}: PASS")
    print(f"PASS: {len(rows)} independent X08 exact fixtures")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="regenerate the checked-in fixtures")
    run(write=parser.parse_args().write)
