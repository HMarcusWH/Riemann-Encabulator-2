#!/usr/bin/env python3
"""Regenerate or compare the independent B02 generator-extraction fixtures.

Nothing here reproduces the production method. The implementation is
factor-free by design — it never factors the modulus and runs no primality
test — so this reference does the opposite wherever it can, and derives its
expectations from explicit prime factorizations and from exhaustive
enumeration.

Three fixtures are produced.

``unitary_split.tsv``
    The modulus split at the primes of an entry. The implementation computes
    ``gcd(m, b**k mod m)``. This reference instead starts from a declared
    factorization of ``m`` and multiplies up the full prime powers at the
    primes dividing ``b``, which is the property that identity is supposed to
    have. ``self_check_factorizations`` trial-divides every small modulus to
    confirm the declared factorizations themselves.

``primitive_extraction.tsv``
    Whether a projection of a solution module admits a generator of the unit
    ideal. The implementation runs a greedy chain of splits and recombines by
    the Chinese remainder theorem. This reference enumerates the whole
    solution module and asks whether *any* member has projected entries
    generating the unit ideal, which is a different question with the same
    answer — the module documentation argues the equivalence, and these cases
    test it.

``obstruction.tsv``
    Whether an inhomogeneous system is solvable modulo L, by exhaustive search
    over the unknowns. The implementation answers the complementary question
    through the left kernel of the transpose, so an agreement here exercises
    the whole wiring: elimination, witness selection and the core
    ``verify_modular_obstruction`` check.
"""

import argparse
import hashlib
import json
from itertools import product
from math import gcd
from pathlib import Path

from profile_reference_source import check_profile_anchors, check_profile_snapshot


ROOT = Path(__file__).resolve().parents[1]
PROFILE = ROOT / "profiles" / "integer-lattice"
FIXTURES = PROFILE / "tests" / "fixtures"
SCOPE_RECORD = ROOT / "verification" / "profile_evidence" / "b02-integer-lattice.json"


def row(*fields):
    return "\t".join(str(field) for field in fields)


def serialize(values):
    return ",".join(str(value) for value in values) or "-"


def expand(factors):
    modulus = 1
    for prime, exponent in factors:
        modulus *= prime**exponent
    return modulus


def trial_division(value):
    """Factor by trial division, for confirming a declared factorization."""
    factors = []
    divisor = 2
    while divisor * divisor <= value:
        exponent = 0
        while value % divisor == 0:
            value //= divisor
            exponent += 1
        if exponent:
            factors.append((divisor, exponent))
        divisor += 1
    if value > 1:
        factors.append((value, 1))
    return factors


def split_expectation(factors, entry):
    """The unitary split, read off the factorization.

    ``retained`` keeps the whole prime power at every prime dividing the
    entry; ``split`` is everything else. No gcd of a power is taken.
    """
    retained = 1
    for prime, exponent in factors:
        if entry % prime == 0:
            retained *= prime**exponent
    return retained, expand(factors) // retained


def self_check_factorizations(cases):
    """Confirm every small declared factorization by trial division."""
    checked = 0
    for factors, _ in cases:
        modulus = expand(factors)
        if modulus > 1 << 32:
            continue
        declared = sorted((int(p), int(e)) for p, e in factors)
        if declared != sorted(trial_division(modulus)):
            raise ValueError(f"declared factorization of {modulus} is wrong: {declared}")
        checked += 1
    return checked


def solution_module(rows, cols, modulus):
    """Every vector annihilated by every row, by enumeration."""
    return [
        vector
        for vector in product(range(modulus), repeat=cols)
        if all(
            sum(a * x for a, x in zip(equation, vector)) % modulus == 0 for equation in rows
        )
    ]


def admits_primitive(rows, cols, modulus, projection):
    """Does any module member project to entries generating the unit ideal?"""
    for vector in solution_module(rows, cols, modulus):
        divisor = modulus
        for index in projection:
            divisor = gcd(divisor, vector[index])
        if divisor == 1:
            return True
    return False


def solvable(matrix, rhs, rows, cols, modulus):
    """Is A x congruent to b solvable, by exhaustive search over x?"""
    for x in product(range(modulus), repeat=cols):
        if all(
            sum(matrix[r][c] * x[c] for c in range(cols)) % modulus == rhs[r] % modulus
            for r in range(rows)
        ):
            return True
    return False


SPLIT_CASES = [
    # (factorization, entry) — small moduli, confirmed by trial division.
    ([(2, 2)], 2),
    ([(2, 2)], 1),
    ([(2, 2)], 0),
    ([(2, 1), (3, 1)], 2),
    ([(2, 1), (3, 1)], 3),
    ([(2, 1), (3, 1)], 5),
    ([(2, 2), (3, 1)], 6),
    ([(2, 2), (3, 1)], 4),
    ([(2, 2), (3, 1)], 9),
    ([(3, 2)], 6),
    ([(2, 3), (5, 1)], 10),
    ([(2, 3), (5, 1)], 15),
    ([(7, 1)], 14),
    ([(2, 1), (3, 1), (5, 1)], 15),
    ([(2, 1), (3, 1), (5, 1)], 7),
    # Wide: declared Mersenne primes and powers of two, never factored here.
    ([((1 << 61) - 1, 1), ((1 << 31) - 1, 1)], (1 << 61) - 1),
    ([((1 << 61) - 1, 1), ((1 << 31) - 1, 1)], (1 << 31) - 1),
    ([((1 << 61) - 1, 1), ((1 << 31) - 1, 1)], 1),
    ([((1 << 61) - 1, 2)], (1 << 61) - 1),
    ([((1 << 61) - 1, 2)], 2),
    ([(2, 127)], 1 << 100),
    ([(2, 127)], 3),
    ([(2, 64), (3, 1)], 1 << 70),
    ([((1 << 31) - 1, 2), (2, 3)], 2 * ((1 << 31) - 1)),
    ([((1 << 89) - 1, 1), (3, 2)], 3),
]


def split_rows():
    yield row("case", "modulus", "entry", "order", "retained", "split")
    for index, (factors, entry) in enumerate(SPLIT_CASES, start=1):
        modulus = expand(factors)
        retained, split = split_expectation(factors, entry)
        # The order supplies the exponent and must be at least the modulus.
        # Both choices are published so the replay exercises each.
        for offset, order in enumerate([modulus, modulus * 2 if modulus < (1 << 127) else modulus], start=1):
            yield row(
                f"REF-B02-SPLIT-{index:02d}-{offset:02d}",
                modulus,
                entry,
                order,
                retained,
                split,
            )


PRIMITIVE_CASES = [
    # (modulus, cols, rows, projection)
    (4, 2, [], [0, 1]),
    (4, 2, [[1, 0]], [0]),
    (4, 2, [[1, 0]], [1]),
    (4, 2, [[2, 0]], [0]),
    (4, 2, [[2, 0]], [0, 1]),
    # The paper's hard case: no coordinate is a unit on every component, but
    # the projection is primitive once the components are recombined.
    (6, 2, [[2, 3]], [0, 1]),
    (6, 2, [[2, 3]], [0]),
    (6, 2, [[2, 3]], [1]),
    (6, 3, [[2, 3, 0]], [0, 1]),
    (12, 2, [[4, 6]], [0, 1]),
    (12, 2, [[4, 6]], [0]),
    (12, 2, [[6, 4]], [1]),
    (12, 3, [[6, 8, 10], [4, 4, 4]], [0, 1, 2]),
    (9, 2, [[3, 6]], [0, 1]),
    (9, 2, [[3, 3]], [0]),
    (8, 3, [[4, 6, 2]], [0, 1, 2]),
    (8, 3, [[4, 6, 2]], [0]),
    (10, 2, [[5, 5], [2, 8]], [0, 1]),
    (10, 2, [[5, 2]], [0, 1]),
    (7, 2, [[3, 5]], [0, 1]),
    (6, 2, [[1, 1], [1, 2]], [0, 1]),
    (12, 2, [[3, 0]], [0]),
    (12, 2, [[3, 0]], [1]),
    # An empty projection annihilates everything, so it is never primitive.
    (6, 2, [[2, 3]], []),
]


def primitive_rows():
    yield row("case", "modulus", "cols", "row_count", "entries", "projection", "primitive")
    for index, (modulus, cols, rows, projection) in enumerate(PRIMITIVE_CASES, start=1):
        entries = [value for equation in rows for value in equation]
        yield row(
            f"REF-B02-PRIM-{index:02d}",
            modulus,
            cols,
            len(rows),
            serialize(entries),
            serialize(projection),
            int(admits_primitive(rows, cols, modulus, projection)),
        )


OBSTRUCTION_CASES = [
    # (modulus, matrix, rhs)
    (4, [[2, 0], [0, 2]], [1, 0]),
    (4, [[2, 0], [0, 2]], [2, 0]),
    (4, [[2, 2], [2, 2]], [1, 1]),
    (4, [[1, 0], [0, 1]], [3, 2]),
    (6, [[2, 0], [0, 3]], [1, 1]),
    (6, [[2, 0], [0, 3]], [4, 3]),
    (6, [[3, 3], [3, 3]], [3, 0]),
    (6, [[2, 4], [4, 2]], [1, 0]),
    (8, [[4, 0], [0, 2]], [2, 1]),
    (8, [[2, 4], [6, 4]], [1, 1]),
    (9, [[3, 0], [0, 3]], [1, 0]),
    (9, [[3, 6], [6, 3]], [3, 6]),
    (12, [[4, 0], [0, 6]], [2, 3]),
    (12, [[4, 8], [8, 4]], [1, 1]),
    (12, [[6, 0], [0, 4]], [6, 8]),
    (10, [[5, 0], [0, 2]], [1, 1]),
    (10, [[2, 4], [6, 8]], [2, 4]),
    (12, [[2, 3], [3, 2]], [1, 1]),
    (6, [[1, 2], [2, 4]], [1, 3]),
    (4, [[2, 2], [0, 0]], [2, 1]),
]


def obstruction_rows():
    yield row("case", "modulus", "rows", "cols", "matrix", "rhs", "solvable")
    for index, (modulus, matrix, rhs) in enumerate(OBSTRUCTION_CASES, start=1):
        rows_count = len(matrix)
        cols = len(matrix[0])
        entries = [value for line in matrix for value in line]
        yield row(
            f"REF-B02-OBST-{index:02d}",
            modulus,
            rows_count,
            cols,
            serialize(entries),
            serialize(rhs),
            int(solvable(matrix, rhs, rows_count, cols, modulus)),
        )


def single_support(rows, cols):
    """Each row constrains exactly one coordinate, and no two share it."""
    seen = {}
    for equation in rows:
        support = [i for i, value in enumerate(equation) if value]
        if len(support) != 1 or support[0] in seen:
            return None
        seen[support[0]] = equation[support[0]]
    return seen if len(seen) <= cols else None


def closed_form_primitive(rows, cols, modulus, projection):
    """Whether a projection is primitive, for single-support systems.

    Such a system constrains each named coordinate independently: coordinate
    ``i`` with entry ``a`` ranges over the multiples of ``c_i = L / gcd(a, L)``,
    and an unconstrained coordinate ranges over everything, so ``c_i = 1``. The
    smallest gcd any member can reach on a projection is therefore
    ``gcd(L, c_i for i in projection)`` — every choice of multipliers gives a
    multiple of it, and taking each multiplier to be one attains it. The
    projection is primitive exactly when that gcd is one.
    """
    constrained = single_support(rows, cols)
    if constrained is None:
        raise ValueError("closed form covers single-support systems only")
    divisor = modulus
    for index in projection:
        entry = constrained.get(index)
        reach = 1 if entry is None else modulus // gcd(entry, modulus)
        divisor = gcd(divisor, reach)
    return divisor == 1


def self_check_primitive_closed_form():
    """Validate the closed form against enumeration at small moduli."""
    cases = [
        (6, 3, [[2, 0, 0], [0, 3, 0]], [0, 1]),
        (6, 3, [[2, 0, 0], [0, 3, 0]], [0]),
        (6, 3, [[2, 0, 0], [0, 3, 0]], [1]),
        (6, 3, [[2, 0, 0], [0, 3, 0]], [0, 2]),
        (6, 3, [[2, 0, 0], [0, 3, 0]], []),
        (4, 2, [[2, 0]], [0]),
        (4, 2, [[2, 0]], [0, 1]),
        (12, 3, [[4, 0, 0], [0, 6, 0]], [0, 1]),
        (12, 3, [[6, 0, 0], [0, 4, 0]], [0, 1]),
        (12, 2, [[3, 0]], [0]),
        (9, 2, [[3, 0]], [0]),
        (8, 3, [[4, 0, 0], [0, 2, 0]], [0, 1]),
        (10, 3, [[5, 0, 0], [0, 2, 0]], [0, 1]),
        (12, 2, [], [0]),
    ]
    for modulus, cols, rows, projection in cases:
        enumerated = admits_primitive(rows, cols, modulus, projection)
        derived = closed_form_primitive(rows, cols, modulus, projection)
        if enumerated != derived:
            raise ValueError(
                f"closed form disagrees with enumeration at m={modulus}, "
                f"rows={rows}, projection={projection}: {derived} vs {enumerated}"
            )
    return len(cases)


def divisor_expectation(factors, pairing):
    """The sharpened obstruction divisor, read off the factorization.

    The primes of ``L`` at which the pairing is a unit, each to its full
    exponent. When that product is trivial the modulus itself still serves,
    since the pairing is nonzero; a pairing congruent to zero is no
    obstruction at all.
    """
    modulus = expand(factors)
    if pairing % modulus == 0:
        return None
    sharpened = 1
    for prime, exponent in factors:
        if pairing % prime != 0:
            sharpened *= prime**exponent
    return sharpened if sharpened > 1 else modulus


P31 = (1 << 31) - 1
P61 = (1 << 61) - 1
P89 = (1 << 89) - 1

WIDE_PRIMITIVE_CASES = [
    # (factorization, cols, rows, projection) — single-support systems, whose
    # answers come from closed_form_primitive rather than from enumeration.
    ([(P61, 1), (P31, 1)], 3, [[P61, 0, 0], [0, P31, 0]], [0, 1]),
    ([(P61, 1), (P31, 1)], 3, [[P61, 0, 0], [0, P31, 0]], [0]),
    ([(P61, 1), (P31, 1)], 3, [[P61, 0, 0], [0, P31, 0]], [1]),
    ([(P61, 1), (P31, 1)], 3, [[P61, 0, 0], [0, P31, 0]], [0, 2]),
    ([(P61, 1), (P31, 1)], 3, [[P61, 0, 0], [0, P31, 0]], []),
    ([(P61, 1), (P31, 1)], 2, [], [0]),
    ([(P61, 2)], 2, [[P61, 0]], [0]),
    ([(P61, 2)], 2, [[P61, 0]], [0, 1]),
    ([(2, 127)], 2, [[1 << 100, 0]], [0]),
    ([(2, 127)], 2, [], [0]),
    # A full prime power is covered, so the parts recombine.
    ([(P89, 1), (3, 2)], 3, [[P89, 0, 0], [0, 9, 0]], [0, 1]),
    # Only part of the prime power is covered, so they do not.
    ([(P89, 1), (3, 2)], 3, [[P89, 0, 0], [0, 3, 0]], [0, 1]),
    ([(P89, 1), (3, 2)], 3, [[P89, 0, 0], [0, 3, 0]], [0, 2]),
]


def wide_primitive_rows():
    yield row("case", "modulus", "cols", "row_count", "entries", "projection", "primitive")
    for index, (factors, cols, rows, projection) in enumerate(WIDE_PRIMITIVE_CASES, start=1):
        modulus = expand(factors)
        entries = [value for equation in rows for value in equation]
        yield row(
            f"REF-B02-WPRIM-{index:02d}",
            modulus,
            cols,
            len(rows),
            serialize(entries),
            serialize(projection),
            int(closed_form_primitive(rows, cols, modulus, projection)),
        )


DIVISOR_CASES = [
    # (factorization, pairing)
    ([(2, 2)], 1),
    ([(2, 2)], 2),
    ([(2, 2)], 0),
    ([(2, 1), (3, 1)], 2),
    ([(2, 1), (3, 1)], 3),
    ([(2, 1), (3, 1)], 1),
    ([(2, 2), (3, 1)], 6),
    ([(2, 2), (3, 1)], 4),
    ([(2, 2), (3, 1)], 2),
    ([(2, 2), (3, 1)], 3),
    ([(3, 2)], 3),
    ([(2, 3), (5, 1)], 10),
    ([(2, 3), (5, 1)], 4),
    ([(2, 3), (5, 1)], 5),
    ([(2, 2), (3, 1), (5, 1)], 30),
    ([(2, 2), (3, 1), (5, 1)], 15),
    ([(2, 2), (3, 1), (5, 1)], 10),
    ([(P61, 1), (P31, 1)], P61),
    ([(P61, 1), (P31, 1)], P31),
    ([(P61, 1), (P31, 1)], 2),
    ([(2, 127)], 1 << 100),
    ([(P89, 1), (3, 2)], 3),
    ([(P89, 1), (3, 2)], 9),
    # Repeated prime powers, where every prime of the modulus divides the
    # pairing. The unitary part is trivial and the modulus comes back, which is
    # valid but not minimal; see the note on obstruction_divisor.
    ([(2, 3)], 2),
    ([(2, 3)], 4),
    ([(3, 3)], 3),
    ([(3, 3)], 9),
    ([(2, 4)], 2),
    ([(P31, 3)], P31),
    ([(P31, 3)], P31**2),
]


def divisor_rows():
    yield row("case", "modulus", "pairing", "divisor")
    for index, (factors, pairing) in enumerate(DIVISOR_CASES, start=1):
        divisor = divisor_expectation(factors, pairing)
        yield row(
            f"REF-B02-DIV-{index:02d}",
            expand(factors),
            pairing,
            "-" if divisor is None else divisor,
        )


def check_scope_record(fixtures):
    record = json.loads(SCOPE_RECORD.read_bytes())
    if record.get("fixtures") != fixtures:
        raise ValueError("B02 fixture identities differ from the proposed scope record")
    profile = PROFILE.relative_to(ROOT).as_posix()
    paths = [
        f"{profile}/src/{name}.rs"
        for name in ("lib", "module_elimination", "primitive", "residue_arithmetic")
    ]
    check_profile_snapshot(ROOT, record["code_snapshot"], paths)
    check_profile_anchors(ROOT, record["contracts"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--check", action="store_true", help="compare generated and checked-in bytes")
    action.add_argument("--write", action="store_true", help="replace generated fixtures")
    choice = parser.parse_args()
    try:
        confirmed = self_check_factorizations(SPLIT_CASES + DIVISOR_CASES)
    except ValueError as error:
        parser.exit(1, f"{error}\n")
    print(f"trial division confirms {confirmed} declared factorizations")
    try:
        validated = self_check_primitive_closed_form()
    except ValueError as error:
        parser.exit(1, f"{error}\n")
    print(f"closed form agrees with enumeration on {validated} small projections")
    sources = {
        "unitary_split.tsv": split_rows,
        "primitive_extraction.tsv": primitive_rows,
        "wide_primitive.tsv": wide_primitive_rows,
        "obstruction.tsv": obstruction_rows,
        "obstruction_divisor.tsv": divisor_rows,
    }
    fixtures = []
    for name, build in sources.items():
        path = FIXTURES / name
        rows = list(build())
        expected = ("\n".join(rows) + "\n").encode("ascii")
        if choice.write:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(expected)
        elif not path.is_file() or path.read_bytes() != expected:
            parser.exit(1, f"Independent B02 fixture differs: {path.relative_to(ROOT)}\n")
        relative = path.relative_to(ROOT).as_posix()
        fixtures.append({
            "path": relative,
            "case_count": len(rows) - 1,
            "sha256": hashlib.sha256(expected).hexdigest(),
        })
        print(f"{relative}: {len(rows) - 1} exact cases")
    if choice.check:
        try:
            check_scope_record(fixtures)
        except (KeyError, OSError, TypeError, ValueError) as error:
            parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
