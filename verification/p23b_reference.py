"""Independent exact oracle for finite spectral atoms and Abel summation."""

from fractions import Fraction
from itertools import accumulate, product
from math import prod
from pathlib import Path
import sys


FIXTURE = "tests/fixtures/p23b.tsv"


def encode(values):
    return ",".join(str(int(x)) if isinstance(x, bool) else str(x) for x in values)


def grouping(atoms):
    return [value for pole in sorted({p for p, _ in atoms})
            for value in (pole, sum(r for p, r in atoms if p == pole))]


def rational_function(atoms, shift):
    # Derive a common-denominator numerator and its derivative, then apply
    # the quotient rule. The checked Rust path evaluates term by term.
    factors = [pole - shift for pole, _ in atoms]
    denominator = prod(factors)
    if not denominator:
        return None
    ddenominator = -sum(prod(factors[:i] + factors[i + 1:]) for i in range(len(factors)))
    numerator = dnumerator = Fraction(0)
    for i, (_, residue) in enumerate(atoms):
        remaining = factors[:i] + factors[i + 1:]
        numerator += residue * prod(remaining)
        dnumerator -= residue * sum(prod(remaining[:j] + remaining[j + 1:]) for j in range(len(remaining)))
    return Fraction(numerator, denominator), Fraction(dnumerator * denominator - numerator * ddenominator, denominator**2)


def budget(atoms, shift, floor):
    gap = floor - shift
    scaled = rational_function(atoms, shift)[0] * gap
    # Polytope maximum of the linear form over independent unit intervals.
    mass = max(sum(r for bit, (_, r) in zip(vertices, atoms, strict=True) if bit)
               for vertices in product((False, True), repeat=len(atoms)))
    return gap, scaled, mass, scaled <= mass, scaled <= mass < gap


def abel(residues, kernel):
    direct = sum(r * k for r, k in zip(residues, kernel))
    total = sum(residues)
    terminal = total * kernel[-1]
    positive = all(value >= 0 for value in accumulate(residues))
    decreasing = sorted(kernel, reverse=True) == list(kernel)
    allowed_terminal = kernel[-1] >= 0
    return (direct, total, terminal, direct - terminal, direct, True, positive,
            decreasing, allowed_terminal, positive and decreasing and allowed_terminal)


def flatten(atoms):
    return [value for atom in atoms for value in atom]


def fixtures():
    for atoms in ((), ((4, 2), (1, 3), (4, -2), (-2, 1), (1, -6), (3, 0)),
                  ((Fraction(2, 3), 0), (Fraction(-1, 3), 5), (Fraction(2, 3), Fraction(7, 2)))):
        yield "GROUP", flatten(atoms), (), grouping(atoms)
    atoms = ((-2, -3), (1, 5), (4, -2))
    for shift in map(lambda j: Fraction(j, 2), range(-12, 13)):
        result = rational_function(atoms, shift)
        if result is not None:
            yield "RESPONSE", flatten(atoms), (shift,), (result[0],)
            yield "DERIVATIVE", flatten(atoms), (shift,), (result[1],)
    yield "RESPONSE", (), (7,), (0,)
    yield "DERIVATIVE", (), (7,), (0,)
    for atoms, shift, floor in ((((2, 1), (3, -3)), 0, 2), (((2, 2),), 0, 2),
                                 (((2, -5), (2, 5), (2, 0)), 0, 2), ((), 0, 1)):
        yield "BUDGET", flatten(atoms), (shift, floor), budget(atoms, shift, floor)
    for residues, kernel in (((), (1,)), ((), (-1,)), ((1,), (3, 2)),
                             ((-1, 3), (3, 2, 1)), ((1, 4), (0, 2, 0)),
                             ((Fraction(1, 5), Fraction(-1, 6)),
                              (Fraction(1, 3), Fraction(1, 4), Fraction(1, 7)))):
        yield "ABEL", residues, kernel, abel(residues, kernel)


def rows():
    counts = {}
    for family, left, right, expected in fixtures():
        counts[family] = counts.get(family, 0) + 1
        yield (f"REF-P23B-{family}-{counts[family]:03}", family, encode(left), encode(right), encode(expected))


def run(root, write=False):
    records = list(rows())
    expected = "".join("|".join(row) + "\n" for row in records).encode()
    fixture = root / FIXTURE
    if write:
        fixture.write_bytes(expected)
    if fixture.read_bytes() != expected:
        raise ArithmeticError("P23b signed-spectral and Abel fixtures differ from independent Fraction oracle")
    for case, *_ in records:
        print(f"REFERENCE_CASE {case}: PASS")


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["--write"]):
        raise SystemExit("usage: p23b_reference.py [--write]")
    run(Path(__file__).resolve().parents[1], sys.argv[1:] == ["--write"])
