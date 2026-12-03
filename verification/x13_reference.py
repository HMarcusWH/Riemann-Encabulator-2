"""Reproduce the exact finite stationary-contact and first-jet fixtures."""

import argparse
from fractions import Fraction
from itertools import combinations
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def require(condition, message):
    if not condition:
        raise ArithmeticError(message)


def encode(values):
    return ",".join(map(str, values)) or "-"


def flat(matrix):
    return (value for row in matrix for value in row)


def dot(u, v):
    return sum(a * b for a, b in zip(u, v, strict=True))


def matvec(matrix, v):
    return tuple(dot(row, v) for row in matrix)


def row(case, operation, inputs, expected):
    return f"REF-X13-{case}", operation, ";".join(map(encode, inputs)), expected


def curvature(case, mode, scale, coupling, transverse, second):
    z = tuple(map(Fraction, mode))
    p = (-z[1], z[0])
    a0 = [[scale * p[i] * p[j] for j in range(2)] for i in range(2)]
    a1 = [[coupling * (p[i] * z[j] + z[i] * p[j]) + transverse * p[i] * p[j]
           for j in range(2)] for i in range(2)]
    a2 = [second[:2], second[1:]]
    require(scale > 0 and dot(z, z) > 0, case)
    require(matvec(a0, z) == (0, 0) and dot(z, matvec(a1, z)) == 0, case)
    # Solve the invertible rank-one update by Cramer's rule.
    a, b, d = (a0[i][j] + z[i] * z[j] for i, j in ((0, 0), (0, 1), (1, 1)))
    k, l = (-value for value in matvec(a1, z))
    determinant = a * d - b * b
    response = ((d * k - b * l) / determinant, (a * l - b * k) / determinant)
    require(dot(response, z) == 0 and matvec(a0, response) == (k, l), case)
    mode_squared = dot(z, z)
    fixed_second = dot(z, matvec(a2, z))
    cost = dot(response, matvec(a0, response))
    numerator = fixed_second + 2 * dot(z, matvec(a1, response))
    return row(case, "curvature", (flat(a0), flat(a1), flat(a2), z), encode(
        (*response, mode_squared, fixed_second, cost, numerator, numerator / mode_squared)
    ))


def determinant(matrix):
    if not matrix:
        return 1
    return sum((-1) ** column * entry * determinant(
        [r[:column] + r[column + 1:] for r in matrix[1:]]
    ) for column, entry in enumerate(matrix[0]))


def rank(matrix):
    # These fixtures have order at most three. Count rank via square minors.
    columns = range(len(matrix[0]))
    rows = range(len(matrix))
    for size in range(min(len(rows), len(columns)), 0, -1):
        for rr in combinations(rows, size):
            for cc in combinations(columns, size):
                if determinant([[matrix[i][j] for j in cc] for i in rr]):
                    return size
    return 0


def first_jet(case, base, first, basis):
    n = len(base)
    columns = list(zip(*basis))
    complete = (
        len(columns) == n - rank(base) == rank(basis)
        and all(matvec(base, u) == (0,) * n for u in columns)
    )
    expected = complete and all(dot(u, matvec(first, v)) == 0
                                for u in columns for v in columns)
    return row(case, "first-jet", ((n,), flat(base), flat(first), flat(basis)),
               str(expected).lower())


def polarization(case, form, u, v, supplied):
    plus = tuple(a + b for a, b in zip(u, v, strict=True))
    minus = tuple(a - b for a, b in zip(u, v, strict=True))
    difference = dot(plus, matvec(form, plus)) - dot(minus, matvec(form, minus))
    require(difference == 4 * dot(u, matvec(form, v)), case)
    return row(case, "polarization", (flat(form), u, v, (supplied,)),
               str(difference == 4 * supplied).lower())


def records():
    q = Fraction
    yield curvature("CURVATURE-NEGATIVE", (2, 0), q(2), q(1, 4), q(0), (0, 0, 0))
    yield curvature("CURVATURE-RATIONAL", (q(1, 2), q(-2, 3)), q(3, 5), q(-4, 7),
                    q(1, 5), (1, q(-1, 3), 3))
    yield curvature("CURVATURE-ZERO", (1, -1), q(2), q(1), q(-2), (2, 0, 2))
    yield curvature("CURVATURE-FIXED", (1, 2), q(3), q(0), q(1), (0, 1, 0))
    normal = (1, 2, -1)
    tangent = (1, -2, 0)
    base = [[a * b for b in normal] for a in normal]
    zero = [[0] * 3 for _ in range(3)]
    mixed = [[0, 0, 0], [0, 0, q(1, 3)], [0, q(1, 3), 0]]
    stationary = [[a * d + b * c for c, d in zip(normal, tangent, strict=True)]
                  for a, b in zip(normal, tangent, strict=True)]
    basis = [[-2, 1], [1, 0], [0, 1]]
    yield first_jet("FIRST-JET-COMPLETE", base, stationary, basis)
    yield first_jet("FIRST-JET-MIXED", base, mixed, basis)
    yield first_jet("FIRST-JET-INCOMPLETE", base, zero, [[-2], [1], [0]])
    yield first_jet("FIRST-JET-DEPENDENT", base, zero, [[-2, -4], [1, 2], [0, 0]])
    yield first_jet("FIRST-JET-EMPTY", [[1, 0], [0, 2]], [[3, 1], [1, 4]], [[], []])
    yield polarization("POLARIZATION-RATIONAL", mixed, (-2, 1, 0), (1, 0, 1), q(1, 3))
    yield polarization("POLARIZATION-WRONG", mixed, (-2, 1, 0), (1, 0, 1), q(0))


def run(root=ROOT, write=False):
    path = root / "tests" / "fixtures" / "x13.tsv"
    rows = list(records())
    require(len({case[0] for case in rows}) == len(rows), "repeated X13 fixture ID")
    fixture = "# case\toperation\targuments\texpected\n" + "".join(
        "\t".join(fields) + "\n" for fields in rows
    )
    if write:
        path.write_bytes(fixture.encode("utf-8"))
    require(path.read_bytes() == fixture.encode("utf-8"), "X13 fixture mismatch")
    for case, *_ in rows:
        print(f"REFERENCE_CASE {case}: PASS")
    print(f"PASS: {len(rows)} independent X13 exact fixtures")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="regenerate the checked-in fixtures")
    run(write=parser.parse_args().write)
