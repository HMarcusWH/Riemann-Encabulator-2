"""Independent truncated-rational Schur oracle using determinant identities."""

from fractions import Fraction
from itertools import permutations
from pathlib import Path


FIXTURE = Path(__file__).resolve().parents[1] / "tests/fixtures/p22c_schur_series.tsv"


def require(condition, label):
    if not condition:
        raise ValueError(label)


def add(left, right):
    return [a + b for a, b in zip(left, right, strict=True)]


def mul(left, right):
    result = [Fraction(0)] * len(left)
    for i, a in enumerate(left):
        for j, b in enumerate(right[:len(left) - i]):
            result[i + j] += a * b
    return result


def determinant(matrix, count):
    result = [Fraction(0)] * count
    for order in permutations(range(len(matrix))):
        inversions = sum(a > b for i, a in enumerate(order) for b in order[i + 1:])
        product = [Fraction((-1) ** inversions)] + [Fraction(0)] * (count - 1)
        for row, column in enumerate(order):
            product = mul(product, matrix[row][column])
        result = add(result, product)
    return result


def quotient(numerator, denominator):
    """Cancel leading powers by polynomial subtraction in the truncated ring."""
    remainder = list(numerator)
    result = []
    for degree in range(len(numerator)):
        value = remainder[degree] / denominator[0]
        result.append(value)
        for j, divisor in enumerate(denominator[:len(numerator) - degree]):
            remainder[degree + j] -= value * divisor
    require(not any(remainder), "exact polynomial division left a remainder")
    return result


def oracle(order, matrices, couplings, scalars):
    count = len(scalars)
    columns = [[Fraction(b[i]) for b in couplings] for i in range(order)]
    matrix = [[[Fraction(h[i * order + j]) for h in matrices] for j in range(order)]
              for i in range(order)]
    divisor = determinant(matrix, count)
    response = []
    for column in range(order):
        replaced = [[columns[i] if j == column else entry for j, entry in enumerate(row)]
                    for i, row in enumerate(matrix)]
        response.append(quotient(determinant(replaced, count), divisor))
    change = [Fraction(0)] * count
    for i in range(order):
        change = add(change, mul(columns[i], response[i]))
    values = [Fraction(a) - c for a, c in zip(scalars, change, strict=True)]
    cubic = 6 * values[3] if count >= 4 and not any(Fraction(b) for b in couplings[0]) else None
    response_by_degree = [x for block in zip(*response, strict=True) for x in block]
    return response_by_degree, values, cubic


CASES = (
    ("REF-P22C-SERIES-SCALAR", 1, [[2], [1], [0], [0]], [[0], [1], [0], [0]], [0, 0, 0, 0]),
    ("REF-P22C-SERIES-PIVOT", 2, [[0, 2, 2, 1], [0, 3, -1, 1], [2, 0, 0, -4]],
     [[2, -1], ["1/2", 3], [0, -3]], ["1/2", "-3/4", 4]),
    ("REF-P22C-SERIES-MIXED-CUBIC", 2, [[2, 1, 1, 3], [0, 1, 4, 2], [0, 0, 0, 0], [0, 0, 0, 0]],
     [[0, 0], [2, -1], [3, "-1/4"], [0, 0]], [0, 1, 0, "1/3"]),
    ("REF-P22C-SERIES-THREE", 3, [[1, 1, 0, 1, 3, 1, 0, 1, 2], [0, -1, 2, 1, 0, -1, 0, 3, 1]],
     [[1, "-1/2", 0], [2, 1, -3]], [0, 5]),
    ("REF-P22C-SERIES-ZERO-ORDER", 0, [[], [], [], []], [[], [], [], []], [1, 2, 3, 4]),
)


def fixture_bytes():
    rows = []
    for identity, order, matrices, couplings, scalars in CASES:
        responses, values, cubic = oracle(order, matrices, couplings, scalars)
        columns = [identity, str(order), ','.join(str(item) for matrix in matrices for item in matrix),
                   ','.join(str(item) for vector in couplings for item in vector), ','.join(map(str, scalars)),
                   ','.join(map(str, responses)), ','.join(map(str, values)), '-' if cubic is None else str(cubic)]
        rows.append('\t'.join(columns))
    return ('\n'.join(rows) + '\n').encode('ascii')


def run():
    require(FIXTURE.read_bytes() == fixture_bytes(), "P22c fixture differs from independent rational polynomial oracle")
    for identity, *_ in CASES:
        print(f"REFERENCE_CASE {identity}: PASS")


if __name__ == '__main__':
    run()
