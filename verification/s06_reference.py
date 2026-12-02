"""Independent exact-coordinate fixtures for S06 source inequalities."""

from fractions import Fraction
from pathlib import Path
import sys


FIXTURE = "tests/fixtures/s06.tsv"


def dot(left, right):
    return sum(x * y for x, y in zip(left, right, strict=True))


def negative_level(shift):
    # Work in metric-orthogonal eigenvectors and build the source from the
    # spectral multiplier rather than checking the Rust dual equation.
    levels, metric, vector = (-2, -2, 2), (2, 3, 1), (1, 2, 1)
    level = min(levels)
    source = [(eigenvalue - shift) * x for eigenvalue, x in zip(levels, vector, strict=True)]
    dual_source = [weight * x for weight, x in zip(metric, source, strict=True)]
    pairing = dot(vector, dual_source)
    energy = dot([eigenvalue * x for eigenvalue, x in zip(levels, source, strict=True)], dual_source)
    return level, levels.count(level), pairing, level * (level - shift) * pairing, energy


def parity(floor, transported_squared, source, moment):
    selected_level = -2
    gap = floor - selected_level
    return gap, transported_squared, source, moment, gap * transported_squared, source * moment


def scalar_transport(floor):
    # The transported ground is the first opposite coordinate. A dormant
    # second coordinate exists in the actual Rust control for the whole floor.
    metric, form, selected_level = 2, 2, -2
    generator = 1
    source = Fraction(form - selected_level * metric, metric * generator)
    return parity(floor, metric, source, generator * metric)


def centered(floor):
    # The five coefficients of (z-1)^4 form an even centered frame.
    indices = range(-2, 3)
    even = (1, -4, 6, -4, 1)
    odd = [index * value for index, value in zip(indices, even, strict=True)]
    norm = dot(even, even)
    transported = dot(odd, odd)
    moment = dot([index**4 for index in indices], even)
    # Compute source via the opposite quadratic energy defect. The full
    # rank-one identity is verified by the Rust checker in its own coordinates.
    gap_energy = (1 - (-2)) * transported
    source = Fraction(gap_energy, moment)
    bounds = parity(floor, transported, source, moment)
    return (*bounds, norm, (bounds[0] * norm) ** 2, (4 * abs(gap_energy)) ** 2)


def radius(predecessor, metric, force, shell, cross):
    # Scalar Schur equation at shift -1. Derive the sharp quantity from
    # predecessor energy directly and the loose one from dual work.
    response = Fraction(force, predecessor + metric)
    quadratic = predecessor * response**2
    return (response * force, metric * response**2, quadratic, shell,
            cross * response, shell * quadratic, shell * response * force)


def cases():
    return {
        "REF-S06-NEGATIVE-REPEATED": negative_level(-3),
        "REF-S06-NEGATIVE-AT-LEVEL": negative_level(-2),
        "REF-S06-PARITY-EXACT-FLOOR": scalar_transport(1),
        "REF-S06-PARITY-LOWER-FLOOR": scalar_transport(0),
        "REF-S06-CENTERED-STRICT": centered(1),
        "REF-S06-CENTERED-AT-LEVEL": centered(-2),
        "REF-S06-RADIUS-SHARP": radius(2, 1, 3, 2, 2),
        "REF-S06-RADIUS-METRIC": radius(2, 2, 4, 0, 0),
        "REF-S06-RADIUS-EMPTY": (0, 0, 0, 2, 0, 0, 0),
    }


def run(root, write=False):
    expected = cases()
    fixture = root / FIXTURE
    raw = "".join("|".join((case, *map(str, values))) + "\n" for case, values in expected.items()).encode()
    if write:
        fixture.write_bytes(raw)
    if fixture.read_bytes() != raw:
        raise ArithmeticError("S06 fixtures differ from independent exact-coordinate results")
    for case in expected:
        print(f"REFERENCE_CASE {case}: PASS")


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["--write"]):
        raise SystemExit("usage: s06_reference.py [--write]")
    run(Path(__file__).resolve().parents[1], sys.argv[1:] == ["--write"])
