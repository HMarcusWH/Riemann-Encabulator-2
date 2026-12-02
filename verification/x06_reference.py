"""Independent exact reference for finite physical projection and Gram innovation."""

from fractions import Fraction
from pathlib import Path


FIXTURE = Path(__file__).resolve().parents[1] / 'tests/fixtures/x06_projection.tsv'


def require(condition, label):
    if not condition:
        raise ValueError(label)


def dot(left, right):
    return sum(a*b for a, b in zip(left, right, strict=True))


def matvec(matrix, vector):
    return [dot(row, vector) for row in matrix]


def packed(values):
    return ','.join(map(str, values))


def fixture_bytes():
    metric = ((2, 1, 0), (1, 3, 1), (0, 1, 2))
    target = (1, 2, 0)
    column = (1, 0, 1)
    weighted_column = matvec(metric, column)
    alpha = Fraction(dot(target, weighted_column), dot(column, weighted_column))
    fitted = [alpha*c for c in column]
    residual = [y-p for y, p in zip(target, fitted, strict=True)]
    records = [('REF-X06-METRIC-PROJECTION', alpha, packed(fitted), packed(residual), dot(residual, matvec(metric, residual)))]
    records.append(('REF-X06-ZERO-RANGE', packed((0, 0, 0)), packed(target), dot(target, matvec(metric, target))))
    columns = ((1, 1, 0), (0, 1, 2))
    weight_a, weight_b = (matvec(metric, column) for column in columns)
    a, b, d = dot(columns[0], weight_a), dot(columns[0], weight_b), dot(columns[1], weight_b)
    p, q = dot(weight_a, target), dot(weight_b, target)
    determinant = a*d - b*b
    solution = (Fraction(d*p-b*q, determinant), Fraction(a*q-b*p, determinant))
    fit = [dot(solution, row) for row in zip(*columns, strict=True)]
    error = [x-y for x, y in zip(target, fit, strict=True)]
    records.append(('REF-X06-RANK-TWO', packed(solution), packed(fit), packed(error), dot(error, matvec(metric, error))))
    for key, cross, length, pairing in (
        ('STRICT', 1, 2, 2),
        ('ZERO-PAIRING', 0, 1, 0),
        ('DEPENDENT', 2, 2, 1),
    ):
        # Old H=[2], b=[1], q=3. Compute independent volume ratios
        # from explicit 2x2 and 3x3 determinants in given order.
        old_det = 2*3 - 1
        old = Fraction(old_det, 2)
        enlarged_cols = 2*length - cross**2
        enlarged_full = 2*(length*3-pairing**2) - cross*(cross*3-pairing) + cross*pairing-length
        new = Fraction(enlarged_full, enlarged_cols) if enlarged_cols else old
        innovation_norm = Fraction(enlarged_cols, 2)
        residual_pairing = Fraction(2*pairing-cross, 2)
        records.append((f'REF-X06-GRAM-{key}', cross, length, pairing, Fraction(1, 2), Fraction(cross, 2), old,
                        innovation_norm, residual_pairing, old-new, new))
    records.append(('REF-X06-EMPTY-GRAM', 4, 1, 2, 0))
    return ('\n'.join('\t'.join(map(str, row)) for row in records) + '\n').encode('ascii')


def run():
    expected = fixture_bytes()
    require(FIXTURE.read_bytes() == expected, 'X06 fixture does not match exact geometric/determinant oracle')
    for line in expected.decode('ascii').splitlines():
        identity, _ = line.split('\t', 1)
        print(f'REFERENCE_CASE {identity}: PASS')


if __name__ == '__main__':
    run()
