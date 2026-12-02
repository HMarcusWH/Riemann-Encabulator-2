"""Independent exact reference for finite moment jets and boundary ledgers."""

from fractions import Fraction
from math import factorial
from pathlib import Path


FIXTURE = Path(__file__).resolve().parents[1] / 'tests/fixtures/x03_moment_jets.tsv'
MOMENTS = (
    ('REF-X03-MOMENT-NINE', 4, (1, -4, 6, -4, 1)),
    ('REF-X03-MOMENT-ODD', 1, (-1, 0, 1)),
    ('REF-X03-MOMENT-ZERO', 3, (1, -4, 6, -4, 1)),
    ('REF-X03-MOMENT-SIGNED-MIN', 1, (-(2**62), 0, 2**62)),
)


def require(condition, label):
    if not condition:
        raise ValueError(label)


def encode(values):
    return ','.join(map(str, values))


def jet_case(identity, r, weights):
    k = len(weights) // 2
    moments = [sum(w * n**j for n, w in zip(range(-k, k+1), weights, strict=True)) for j in range(r+1)]
    require(not any(moments[:-1]), 'test case does not satisfy its lower moment premises')
    order = 2*r+1
    ordinary = 2*(-1)**r * moments[-1]**2
    normalized = Fraction(ordinary, factorial(order))
    return identity, r, encode(weights), order, ordinary, normalized


def fixture_bytes():
    records = [jet_case(*case) for case in MOMENTS]
    weights = (Fraction(3, 5), -2, 4, Fraction(3, 2), -1)
    polynomial = (Fraction(7, 3), -4, Fraction(1, 2), 5)
    evaluations = (sum(c * n**i for i, c in enumerate(polynomial)) for n in range(-2, 3))
    contraction = sum(w * v for w, v in zip(weights, evaluations, strict=True))
    records.append(('REF-X03-CONTRACTION', encode(weights), encode(polynomial), contraction))
    channels = (Fraction(1, 2), Fraction(-3, 2), 2)
    next_pole_prime = 9
    endpoint = (Fraction(-3, 4), Fraction(4, 3))
    previous_pole_prime = next_pole_prime + endpoint[0]*endpoint[1]
    records.append(('REF-X03-RIESZ-SIGNED', 6, encode(channels), encode(endpoint),
                    previous_pole_prime, previous_pole_prime-sum(channels),
                    next_pole_prime, next_pole_prime-sum(channels)))
    left = (2, Fraction(-1, 2), 4)
    entering = (0, 0, 0)
    right = tuple(a-b for a, b in zip(left, entering, strict=True))
    records.append(('REF-X03-SEAM-RANGE', encode(left), encode(right), encode(entering)))
    return ('\n'.join('\t'.join(map(str, record)) for record in records) + '\n').encode('ascii')


def run():
    expected = fixture_bytes()
    require(FIXTURE.read_bytes() == expected, 'X03 fixture differs from independent rational reference')
    for line in expected.decode('ascii').splitlines():
        print(f"REFERENCE_CASE {line.split(chr(9), 1)[0]}: PASS")


if __name__ == '__main__':
    run()
