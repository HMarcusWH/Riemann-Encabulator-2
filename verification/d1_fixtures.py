"""Deterministic exact references for the verification-only D1 experiments.

Default stdout is UTF-8 TSV for integer row-cleared systems. A is rows by
cols, B is rows by rhs_cols, and any unique solution is cols by rhs_cols.
Matrix fields are flattened in row-major order with comma separators. Each
positive row scale clears both A and every RHS in that row. The rank and
determinant refer to the original rational problem. A dash denotes an empty
or inapplicable field. Consistency is rank(A) == rank([A B]).

Fixtures named hilbert-N-unscaled-rhs encode the alternate unscaled-RHS
control D H x = 1. Their original RHS is D^-1 1, so their outputs cannot
solve H x = 1.

With --certificates, stdout uses a separate TSV schema for shifted-factor
certificates. Lowercase a/r/tau are original quantities. The scaled fields
use A'=d^2 A, R'=d R and tau'=d^2 tau. Norm and threshold refer to the
original quantities. Exact rationals are reduced and use a positive
denominator, with /1 omitted.
"""

import argparse
import sys
from fractions import Fraction
from math import comb, factorial, lcm, prod
from random import Random

from d1_preview import hilbert, hilbert_solution_identity, require


SYSTEM_HEADER = (
    "id", "rows", "cols", "rhs_cols", "a", "b", "row_scales", "rank",
    "augmented_rank", "determinant", "solution",
)
CERTIFICATE_HEADER = (
    "id", "order", "factor_cols", "a", "r", "tau", "scale", "scaled_a", "scaled_r",
    "scaled_tau", "residual_squared", "threshold_squared", "verdict",
)


def matrix_values(matrix):
    return (value for row in matrix for value in row)


def encode_values(values):
    return ",".join(map(str, values)) or "-"


def matrix_product(left, right):
    columns = tuple(zip(*right))
    return [[sum(a * b for a, b in zip(row, column)) for column in columns] for row in left]


def rational_reference(a, b):
    """Use rational row reduction directly on the original problem."""
    rows, cols, rhs_cols = len(a), len(a[0]), len(b[0])
    work = [[Fraction(value) for value in (*row_a, *row_b)] for row_a, row_b in zip(a, b)]
    rank = 0
    augmented_rank = 0
    determinant = Fraction(1)
    for column in range(cols + rhs_cols):
        pivot_row = next((i for i in range(augmented_rank, rows) if work[i][column]), None)
        if pivot_row is None:
            continue
        if pivot_row != augmented_rank:
            work[pivot_row], work[augmented_rank] = work[augmented_rank], work[pivot_row]
            if column < cols:
                determinant = -determinant
        pivot = work[augmented_rank][column]
        if column < cols:
            determinant *= pivot
            rank += 1
        pivot_values = [value / pivot for value in work[augmented_rank]]
        work[augmented_rank] = pivot_values
        for i, row in enumerate(work):
            if i != augmented_rank and row[column]:
                scale = row[column]
                work[i] = [value - scale * p for value, p in zip(row, pivot_values)]
        augmented_rank += 1

    unique = rhs_cols > 0 and rank == cols and augmented_rank == rank
    solution = [row[cols:] for row in work[:cols]] if unique else []
    if rows != cols:
        determinant = None
    elif rank < rows:
        determinant = Fraction(0)
    return rank, augmented_rank, determinant, solution


def system_record(name, a, b, expected_rank, *, expected_determinant=None,
                  expected_solution=None, expected_augmented_rank=None):
    rows, cols, rhs_cols = len(a), len(a[0]), len(b[0])
    if expected_augmented_rank is None:
        expected_augmented_rank = expected_rank
    rank, augmented_rank, determinant, solution = rational_reference(a, b)
    require((rank, augmented_rank) == (expected_rank, expected_augmented_rank), name + " rank")
    require(determinant == expected_determinant, name + " determinant")
    require(solution == (expected_solution or []), name + " solution")
    if solution:
        require(matrix_product(a, solution) == b, name + " original equations")

    scaled_a, scaled_b, scales = [], [], []
    for row_a, row_b in zip(a, b):
        original_row = row_a + row_b
        scale = lcm(*(Fraction(value).denominator for value in original_row))
        scaled_row = [int(scale * value) for value in original_row]
        require([Fraction(value, scale) for value in scaled_row] == original_row, name + " row clearing")
        scales.append(scale)
        scaled_a.append(scaled_row[:cols])
        scaled_b.append(scaled_row[cols:])
    return (
        name, rows, cols, rhs_cols, encode_values(matrix_values(scaled_a)),
        encode_values(matrix_values(scaled_b)), encode_values(scales), rank,
        augmented_rank, determinant if determinant is not None else "-",
        encode_values(matrix_values(solution)),
    )


def hilbert_systems():
    for order in range(1, 33):
        a = hilbert(order)
        determinant = Fraction(prod(factorial(i)**4 for i in range(order)),
                               prod(factorial(i) for i in range(2 * order)))
        solution = [[value] for value in hilbert_solution_identity(order)]
        yield system_record(f"hilbert-{order}-solve", a, [[1] for _ in a], order,
                            expected_determinant=determinant, expected_solution=solution)
        if order in (13, 32):
            yield system_record(f"hilbert-{order}-determinant", a, [[] for _ in a], order,
                                expected_determinant=determinant)
            scales = [lcm(*(value.denominator for value in row)) for row in a]
            alternate_rhs = [Fraction(1, scale) for scale in scales]
            alternate_solution = hilbert_interpolated_solution(alternate_rhs)
            record = system_record(f"hilbert-{order}-unscaled-rhs", a,
                                   [[value] for value in alternate_rhs], order,
                                   expected_determinant=determinant,
                                   expected_solution=alternate_solution)
            require(record[5] == encode_values([1] * order), "incorrect alternate cleared RHS")
            require(matrix_product(a, alternate_solution) != [[1] for _ in a],
                    "alternate solution also solves the intended system")
            yield record


def hilbert_interpolated_solution(rhs):
    # Write the response as P(t)/Q(t), with Q(t)=product(t+j+1).
    # Interpolate P(i)=rhs[i]*Q(i), then take residues at the poles of Q.
    indices = range(len(rhs))
    weights = [
        value * Fraction(prod(i + j + 1 for j in indices), prod(i - k for k in indices if k != i))
        for i, value in enumerate(rhs)
    ]
    solution = []
    for j in indices:
        pole = -j - 1
        numerator = sum(
            weight * prod(pole - k for k in indices if k != i)
            for i, weight in enumerate(weights)
        )
        derivative = prod(pole + k + 1 for k in indices if k != j)
        solution.append([numerator / derivative])
    return solution


def interpolation_system(name, groups):
    order = sum(multiplicity for _, multiplicity in groups)
    # Derivative divided by m!, so repeated-node jets use binomial weights.
    a = [
        [comb(j, m) * x ** (j - m) if j >= m else 0 for j in range(order)]
        for x, multiplicity in groups for m in range(multiplicity)
    ]
    determinant = prod((y - x) ** (m * n) for i, (x, m) in enumerate(groups)
                       for y, n in groups[i + 1:])
    solution = [[Fraction((-1)**i * (i + 1), i + 2), Fraction(i - 3, 5)] for i in range(order)]
    return system_record(name, a, matrix_product(a, solution), order,
                         expected_determinant=determinant, expected_solution=solution)


def seeded_system(name, order, band, seed):
    rng = Random(seed)
    lower = [[0] * order for _ in range(order)]
    upper = [[0] * order for _ in range(order)]
    for i, row in enumerate(lower):
        row[i] = 1
        for j in range(max(0, i - band), i):
            row[j] = rng.getrandbits(4) - 8
    for i, row in enumerate(upper):
        row[i] = 2 * i + 1
        for j in range(i + 1, min(order, i + band + 1)):
            row[j] = rng.getrandbits(4) - 8
    integer_a = matrix_product(lower, upper)
    row_divisors = [11 + 2 * i for i in range(order)]
    col_divisors = [7 + 2 * j for j in range(order)]
    a = [
        [Fraction(value, row_divisors[i] * col_divisors[j]) for j, value in enumerate(row)]
        for i, row in enumerate(integer_a)
    ]
    determinant = Fraction(prod(upper[i][i] for i in range(order)),
                           prod(row_divisors) * prod(col_divisors))
    solution = [[Fraction(rng.getrandbits(6) - 32, 7), rng.getrandbits(8)] for _ in a]
    return system_record(name, a, matrix_product(a, solution), order,
                         expected_determinant=determinant, expected_solution=solution)


def rank_controls():
    a = [[0, 1], [1, 0], [1, 1], [2, -1]]
    solution = [[Fraction(1, 7), 2], [Fraction(-1, 11), 0]]
    b = matrix_product(a, solution)
    yield system_record("rectangular-unique", a, b, 2, expected_solution=solution)
    # Two independent RHS modifications give augmented rank growth of two.
    b[-2][0] += Fraction(1, 13)
    b[-1][1] += Fraction(1, 17)
    yield system_record("rectangular-inconsistent-two-rhs", a, b, 2, expected_augmented_rank=4)

    a = [[1, 0, 2], [0, 1, -3], [2, 1, 1]]
    b = [[1], [1], [3]]
    yield system_record("singular-consistent", a, b, 2, expected_determinant=0)
    b[-1][0] = 4
    yield system_record("singular-inconsistent", a, b, 2, expected_determinant=0,
                        expected_augmented_rank=3)
    yield system_record("wide-underdetermined", a[:2], b[:2], 2)
    yield system_record("rank-zero-two-rhs", [[0, 0], [0, 0]], [[1, 0], [0, 1]], 0,
                        expected_determinant=0, expected_augmented_rank=2)


def arithmetic_controls():
    for determinant, label in ((2, "bad-prime-2"), (3, "bad-prime-3"), (6, "bad-primes-2-and-3")):
        yield system_record(label, [[determinant, 0], [0, 1]], [[1], [-1]], 2,
                            expected_determinant=determinant,
                            expected_solution=[[Fraction(1, determinant)], [-1]])
    yield system_record("pivot-row-swap", [[0, 1], [1, 0]], [[7], [-9]], 2,
                        expected_determinant=-1, expected_solution=[[-9], [7]])

    boundary = 1 << 63
    yield system_record("signed-boundary-cancellation", [[-boundary, 1], [boundary - 1, -1]],
                        [[1 - boundary], [boundary - 2]], 2,
                        expected_determinant=1, expected_solution=[[1], [1]])
    b = [[Fraction(1, 97), Fraction(1, 101)], [Fraction(2, 107), Fraction(1, 109)]]
    solution = [b[0], [value / 2 for value in b[1]]]
    yield system_record("rhs-only-row-denominators", [[1, 0], [0, 2]], b, 2,
                        expected_determinant=2, expected_solution=solution)


def system_records():
    yield from hilbert_systems()
    vandermonde_nodes = [(Fraction(32 + j, 32), 1) for j in range(8)]
    yield interpolation_system("rational-vandermonde-8", vandermonde_nodes)
    hermite_nodes = [(Fraction(-3, 7), 4), (Fraction(1, 8), 3), (Fraction(2, 9), 3)]
    yield interpolation_system("confluent-hermite-10", hermite_nodes)
    yield seeded_system("seeded-banded-12", 12, 1, 230016)
    yield seeded_system("seeded-dense-16", 16, 15, 230017)
    # A=P+(1/2)G, with G=[[2,1],[1,2]] and P=[[1,1/3],[1/3,1/2]].
    pencil = [[2, Fraction(5, 6)], [Fraction(5, 6), Fraction(3, 2)]]
    pencil_solution = [[Fraction(3, 7), Fraction(1, 4)], [Fraction(-1, 2), Fraction(2, 3)]]
    yield system_record("rational-metric-pencil-two-rhs", pencil,
                        matrix_product(pencil, pencil_solution), 2,
                        expected_determinant=Fraction(83, 36), expected_solution=pencil_solution)
    yield from rank_controls()
    yield from arithmetic_controls()


def certificate_record(name, a, r, tau, expected_verdict):
    order, factor_cols = len(a), len(r[0])
    a = [[Fraction(value) for value in row] for row in a]
    r = [[Fraction(value) for value in row] for row in r]
    scale = lcm(tau.denominator, *(value.denominator for value in matrix_values(a + r)))
    residual_squared = sum(
        (a[i][j] - (tau if i == j else 0) - sum(r[i][k] * r[j][k] for k in range(factor_cols)))**2
        for i in range(order) for j in range(order)
    )
    threshold_squared = tau**2
    verdict = "Certified" if residual_squared < threshold_squared else "Inconclusive"
    require(verdict == expected_verdict, name + " verdict")

    scaled_a = [[value * scale**2 for value in row] for row in a]
    scaled_r = [[value * scale for value in row] for row in r]
    scaled_tau = tau * scale**2
    require(all(value.denominator == 1 for value in matrix_values(scaled_a + scaled_r))
            and scaled_tau.denominator == 1, name + " clearing")
    # Symmetry lets the cleared integer computation count off-diagonals twice.
    scaled_total = sum(
        (1 if i == j else 2) * (
            int(scaled_a[i][j]) - (int(scaled_tau) if i == j else 0)
            - sum(int(scaled_r[i][k]) * int(scaled_r[j][k]) for k in range(factor_cols))
        )**2
        for i in range(order) for j in range(i + 1)
    )
    require(scaled_total == scale**4 * residual_squared, name + " scaled residual")
    require(scaled_tau**2 == scale**4 * threshold_squared, name + " scaled threshold")
    return (
        name, order, factor_cols, encode_values(matrix_values(a)), encode_values(matrix_values(r)),
        tau, scale, encode_values(matrix_values(scaled_a)), encode_values(matrix_values(scaled_r)),
        scaled_tau, residual_squared, threshold_squared, verdict,
    )


def certificate_records():
    a = hilbert(13)
    empty_factor = [[] for _ in a]
    for denominator in (1, 2, 13):
        yield certificate_record(f"hilbert-13-shift-1-{denominator}", a, empty_factor,
                                 Fraction(1, denominator), "Inconclusive")
    yield certificate_record("fractional-factor-certified", [[Fraction(5, 4)]], [[Fraction(1, 2)]],
                             Fraction(1), "Certified")
    yield certificate_record("strict-boundary", [[2]], [[1]], Fraction(1, 2), "Inconclusive")
    a, r, tau, scale = Fraction(5, 2), 1, Fraction(1, 2), 2
    wrong_residual = scale * (a - tau) - (scale * r)**2
    require(wrong_residual**2 < (scale * tau)**2, "uniform scaling should introduce false acceptance")
    yield certificate_record("uniform-scaling-control", [[a]], [[r]], tau, "Inconclusive")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--certificates", action="store_true", help="emit shifted-factor fixtures")
    args = parser.parse_args()
    header = CERTIFICATE_HEADER if args.certificates else SYSTEM_HEADER
    records = list(certificate_records() if args.certificates else system_records())
    require(len({record[0] for record in records}) == len(records), "duplicate fixture ID")
    require(all(len(record) == len(header) for record in records), "fixture shape")
    lines = ("\t".join(map(str, record)) for record in (header, *records))
    sys.stdout.buffer.write(("\n".join(lines) + "\n").encode("utf-8"))


if __name__ == "__main__":
    main()
