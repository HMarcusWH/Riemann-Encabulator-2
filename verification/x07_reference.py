"""Independent exact optimum and three-channel budget fixtures."""

from fractions import Fraction as Q
from pathlib import Path


FIXTURE = Path(__file__).resolve().parents[1] / 'tests/fixtures/x07_residual_bounds.tsv'


def require(condition, label):
    if not condition:
        raise ValueError(label)


def fixture_bytes():
    # Complete squares instead of deriving the optimum from a residual bound.
    optimum = Q(2) - Q(1)**2 / Q(1)
    nominal = (optimum, Q(2))
    # Two-dimensional actual optimum from the bordered determinant ratio.
    determinant = 2*3 - 1
    bordered = 2*(3*3-2*2) - (3-2) + (2-3)
    exact_optimum = Q(bordered, determinant)
    a = (1, 0)
    actual_energy = Q(3) - 2*sum(x*y for x,y in zip((1,2),a,strict=True)) + Q(2)
    true_dual = actual_energy - sum(x*x for x in (-1,1))
    nominal_energy = Q(4)
    candidate_err = Q(1) + 2*Q(1) + Q(2)
    nominal_true_gradient = Q(2) + Q(1) + Q(2)
    # The explicitly given signed transport values use R=-1/2 and G=4.
    r, shift, metric = Q(-1,2), Q(-2), Q(4)
    force0, force1 = Q(2), Q(1)
    v, u = Q(3,2), Q(2)
    before = r*force0**2 + 1 + shift*metric*v*v
    after = r*force1**2 + 3 + shift*metric*u*u
    # Bounds are differences of squares of radius budgets, not a copied implementation.
    force = abs(r) * ((abs(force0)+abs(force1-force0))**2 - force0**2)
    mass = abs(shift) * ((2*abs(v)+2*abs(u-v))**2 - (2*v)**2)
    direct = Q(2)
    rows = (
        ('REF-X07-NOMINAL-GRADIENT', *nominal),
        ('REF-X07-TRUE-PERTURBATION', exact_optimum, true_dual, actual_energy, nominal_energy-candidate_err,
         nominal_energy+candidate_err, nominal_energy-candidate_err-nominal_true_gradient**2),
        ('REF-X07-TRANSPORT-THREE', force, direct, mass, force+direct+mass, abs(after-before)),
        ('REF-X07-ZERO-DIMENSION', -3, -3),
        ('REF-X07-CANDIDATE-INTERVAL', actual_energy, nominal_energy-candidate_err,
         nominal_energy+candidate_err),
    )
    return ('\n'.join('\t'.join(map(str,row)) for row in rows)+'\n').encode('ascii')


def run():
    expected = fixture_bytes()
    require(FIXTURE.read_bytes() == expected, 'X07 fixture differs from independent rational checks')
    for row in expected.decode('ascii').splitlines():
        identity, _ = row.split('\t',1)
        print(f'REFERENCE_CASE {identity}: PASS')


if __name__ == '__main__':
    run()
