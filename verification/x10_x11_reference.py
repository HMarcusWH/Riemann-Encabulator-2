"""Exact independent expectations for ground pencils and spectral transport."""

from fractions import Fraction as Q
from itertools import permutations, product
from math import prod
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def determinant(matrix):
    return sum(
        (-1) ** sum(a > b for i, a in enumerate(order) for b in order[i + 1:])
        * prod(matrix[row][column] for row, column in enumerate(order))
        for order in permutations(range(len(matrix)))
    )


def dot(left, right):
    return sum(a * b for a, b in zip(left, right, strict=True))


def case_rows():
    form, metric = [[-4, -2, 0], [-2, -6, 0], [0, 0, 3]], [[2, 1, 0], [1, 3, 0], [0, 0, 1]]
    eigenvalues = [Q(form[i][i], metric[i][i]) for i in range(3)]
    if any(form[i][j] != eigenvalues[j] * metric[i][j] for i, j in product(range(3), repeat=2)):
        raise ValueError("the purported nonidentity tied pencil does not have the selected coordinate eigenbasis")
    yield "x10", "REF-X10-TIED-GROUND", [min(eigenvalues), eigenvalues.count(min(eigenvalues))]

    intervals = [(Q(n, 256), Q(n + 1, 256)) for n in range(256, 512)]
    lower, upper = next((a, b) for a, b in intervals if a * a < 2 < b * b)
    yield "x10", "REF-X10-IRRATIONAL-BRACKET", [lower, upper, -upper, -lower]

    grid = [tuple(sum(2 * level > threshold for level in levels) for threshold in (-5, -4, -2, 0, 2, 6, 9))
            for levels in product((-2, -1, 0, 3), repeat=3)]
    yield "x10", "REF-X10-NONUNITARY-INERTIA", [len(grid) * len(grid[0]), sum(map(sum, grid))]

    form = (-10, 1)
    vectors = ((1, 2), (-2, 1), (1, 5))
    energies = [dot(form, [x * x for x in vector]) for vector in vectors]
    if dot([a * b for a, b in zip(form, vectors[0], strict=True)], vectors[2]) != 0:
        raise ValueError("the supplied complement is not form-orthogonal")
    yield "x10", "REF-X10-ONE-SHELL-BIRTH", [energies[0], sum(n < 0 for n in form)]
    yield "x10", "REF-X10-FORM-COMPLEMENT", energies[1:]

    successor = ((0, 0, 0), (0, 2, 1), (0, 1, 1))
    inherited = (1, 0, 0)
    if any(dot(row, inherited) for row in successor):
        raise ValueError("the predecessor kernel did not persist")
    yield "x10", "REF-X10-KERNEL-RETENTION", [1, 1 if determinant([[2, 1], [1, 1]]) else 2]

    basis_column_pair = ((1, 0, 0), (1, 1, 0))
    left, right = basis_column_pair
    gram_cross = dot([a * b for a, b in zip(left, (2, 1, 1), strict=True)], right)
    form_cross = dot([a * b for a, b in zip(left, (-2, -3, 1), strict=True)], right)
    yield "x10", "REF-X10-NEGATIVE-PLANE-MARGIN", [1, gram_cross, form_cross]

    delta = Q(determinant([[8, 0], [0, -75]]), 8)
    omega = Q(4, determinant([[4, 0], [0, 25]]))
    yield "x10", "REF-X10-NORMALIZED-SHELL", [delta * omega]

    a, b, d = (1, 2, 4), (2, 2, 4), (2, 3, 5)
    defect = [(b_i - a_i) * d_i for a_i, b_i, d_i in zip(a, b, d, strict=True)]
    yield "x11", "REF-X11-ORIGINAL-DEFECT", [sum(value != 0 for value in defect)]
    yield "x11", "REF-X11-COMPLETE-TIED-SPACE", [b.count(level) for level in sorted(set(b))]
    g, h = (1, 0, 0), (1, 0, 0)
    yield "x11", "REF-X11-COMPLETE-RESIDUES", [
        sum(g[i] * h[i] for i, eigenvalue in enumerate(b) if eigenvalue == level)
        for level in sorted(set(b))
    ]
    response = dot([Q(g_i, b_i) for g_i, b_i in zip(g, b, strict=True)], h)
    yield "x11", "REF-X11-STRICT-RESOLVENT", [response, prod(a), prod(b)]

    for z in (0, 2):
        det_a, det_b = (1 - z), (2 - z)
        bordered = determinant([[det_b, 1], [1, 1]])
        if bordered != det_a:
            raise ValueError("bordered tie identity")
        yield "x11", f"REF-X11-BORDERED-{z}", [det_a, det_b, det_b - bordered]

    g_dual, h_dual = Q(-2, 3), Q(3, 2)
    yield "x11", "REF-X11-COMPLEMENTARY-RESPONSE", [g_dual * h_dual, 2, 1]
    delta, correction, functional = (2, 4), (-1, -2), (1, -1)
    alpha, gamma = 1 - dot(delta, functional), 1 - dot(correction, functional)
    if 6 * gamma + 3 * alpha != 9:
        raise ValueError("source-normalized affine coefficient relation")
    yield "x11", "REF-X11-NORMALIZED-COEFFICIENTS", [alpha, gamma]


def run():
    grouped = {card: [] for card in ("x10", "x11")}
    for card, identity, values in case_rows():
        grouped[card].append((identity, values))
    for card, rows in grouped.items():
        expected = "".join(f"{identity}\t{','.join(map(str, values))}\n" for identity, values in rows)
        fixture = ROOT / "tests" / "fixtures" / f"{card}_production.tsv"
        if fixture.read_bytes() != expected.encode("ascii"):
            raise ValueError(f"{card} fixture differs from independent rational replay")
        for identity, _ in rows:
            print(f"REFERENCE_CASE {identity}: PASS")


if __name__ == "__main__":
    run()
