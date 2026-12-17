#!/usr/bin/env python3
"""Regenerate or compare the independent B04.1 structured-lift fixtures.

The implementation factors the geometric evaluation matrix `V[i][j] = θ^(i·j)`
over a working modulus into a diagonal, a Hankel matrix and a second diagonal,
using the combinatorial identity

    i·j = C(i+j, 2) - C(i, 2) - C(j, 2).

There are two independent things to check, and this reference does both.

**Is the identity true?**
    ``self_check_identity`` verifies it as a statement about integers, over a
    dense range of index pairs, with no modulus and no exponentiation. That is
    a different question from whether the implementation applies it correctly,
    and it is the question the whole contract rests on, because nothing in the
    Lean development states this factorization.

**Does the lift reproduce the matrix?**
    ``verified`` builds `V` by direct exponentiation, `pow(theta, i*j, m)`,
    and compares it against the product of the published scalings and band.
    Reaching the reference entries by exponentiation rather than by the
    identity is the point: the check does not assume what it is testing.

Non-unit θ is covered too. The two minus signs need θ⁻¹, so a θ sharing a
factor with the modulus admits no lift, and the implementation reports that as
an answer about the input rather than as a failure.

Negative controls perturb one published entry and require rejection, which is
what distinguishes a checker from a constructor that always agrees with itself.
"""

import argparse
import hashlib
import json
from math import gcd
from pathlib import Path

from profile_reference_source import check_profile_snapshot


ROOT = Path(__file__).resolve().parents[1]
PROFILE = ROOT / "profiles" / "integer-lattice"
FIXTURES = PROFILE / "tests" / "fixtures"
SCOPE_RECORD = ROOT / "verification" / "profile_evidence" / "b04-integer-lattice.json"


def row(*fields):
    return "\t".join(str(field) for field in fields)


def serialize(values):
    return ",".join(str(value) for value in values) or "-"


def choose_two(index):
    """C(index, 2), as an ordinary integer."""
    return index * (index - 1) // 2 if index > 1 else 0


def self_check_identity(limit=256):
    """The identity, as a statement about integers alone.

    No modulus, no θ and no exponentiation enter here. If this fails, every
    other result in this file is meaningless.
    """
    examined = 0
    for i in range(limit):
        for j in range(limit):
            if choose_two(i + j) - choose_two(i) - choose_two(j) != i * j:
                raise ValueError(
                    f"the binomial identity fails at i={i}, j={j}: "
                    f"{choose_two(i + j) - choose_two(i) - choose_two(j)} != {i * j}"
                )
            examined += 1
    return examined


class Lift:
    """A structured lift of the geometric evaluation matrix."""

    def __init__(self, rows, cols, modulus, theta):
        self.rows = rows
        self.cols = cols
        self.modulus = modulus
        self.theta = theta % modulus
        self.exists = gcd(self.theta, modulus) == 1
        if not self.exists or rows == 0 or cols == 0:
            self.row_scale = []
            self.col_scale = []
            self.band = []
            return
        inverse = pow(self.theta, -1, modulus)
        self.row_scale = [pow(inverse, choose_two(i), modulus) for i in range(rows)]
        self.col_scale = [pow(inverse, choose_two(j), modulus) for j in range(cols)]
        self.band = [pow(self.theta, choose_two(k), modulus) for k in range(rows + cols - 1)]

    def rebuilt(self, i, j):
        """The entry the lift stands for, from the stored data."""
        return (self.row_scale[i] * self.band[i + j] * self.col_scale[j]) % self.modulus

    def reference(self, i, j):
        """The entry the matrix is defined to have, by direct exponentiation."""
        return pow(self.theta, i * j, self.modulus)

    def verified(self):
        """Whether the stored data reproduces every entry of the matrix."""
        if not self.exists:
            return False
        for i in range(self.rows):
            for j in range(self.cols):
                if self.rebuilt(i, j) != self.reference(i, j):
                    return False
        return True

    def corrupt(self, target, position, amount):
        """Return a copy with one stored entry shifted, for a negative control.

        The target names which of the three arrays is disturbed. Corrupting a
        scaling matters as much as corrupting the band: a checker that trusted
        the scalings and verified only the band would accept those lifts, and
        nothing else in this fixture would notice.
        """
        other = Lift(self.rows, self.cols, self.modulus, self.theta)
        other.row_scale = list(self.row_scale)
        other.col_scale = list(self.col_scale)
        other.band = list(self.band)
        stored = {"row": other.row_scale, "col": other.col_scale, "band": other.band}[target]
        stored[position] = (stored[position] + amount) % self.modulus
        return other


def cases():
    """Shapes covering acceptance, non-unit theta and the wide path."""
    built = []

    def add(name, rows, cols, modulus, theta):
        built.append((name, Lift(rows, cols, modulus, theta)))

    # Square shapes over a composite modulus with theta a unit.
    add("SQUARE-01", 1, 1, 7, 3)
    add("SQUARE-02", 2, 2, 7, 3)
    add("SQUARE-03", 3, 3, 7, 3)
    add("SQUARE-04", 4, 4, 9, 2)
    add("SQUARE-05", 5, 5, 16, 3)
    # Composite, non-prime-power moduli.
    add("COMPOSITE-01", 4, 4, 12, 5)
    add("COMPOSITE-02", 4, 4, 15, 7)
    add("COMPOSITE-03", 6, 6, 35, 8)
    # Rectangular, which is the shape section 20.1 actually uses.
    add("RECT-01", 2, 5, 11, 4)
    add("RECT-02", 5, 2, 11, 4)
    add("RECT-03", 3, 7, 13, 5)
    add("RECT-04", 7, 3, 13, 5)
    # theta of small multiplicative order, so the band repeats.
    add("ORDER-01", 4, 4, 7, 6)
    add("ORDER-02", 5, 5, 8, 7)
    # theta is one: every entry is one and the lift is trivial but must hold.
    add("UNIT-01", 4, 4, 9, 1)
    # Degenerate shapes.
    add("EMPTY-01", 0, 3, 7, 3)
    add("EMPTY-02", 3, 0, 7, 3)
    # theta not a unit: no inverse, so no lift.
    add("NONUNIT-01", 3, 3, 9, 3)
    add("NONUNIT-02", 3, 3, 12, 8)
    add("NONUNIT-03", 3, 3, 35, 14)
    # Above the 64-bit boundary, where the implementation's residue
    # multiplication takes its overflow-free path.
    add("WIDE-01", 3, 3, (1 << 64) + 13, 5)
    add("WIDE-02", 4, 4, 4951760154835678088235319297, 3)
    return built


def case_rows():
    yield row("case", "rows", "cols", "modulus", "theta", "exists", "verified",
              "row_scale", "col_scale", "band")
    for name, lift in cases():
        yield row(
            f"REF-B04-{name}",
            lift.rows,
            lift.cols,
            lift.modulus,
            lift.theta,
            int(lift.exists),
            int(lift.verified()),
            serialize(lift.row_scale),
            serialize(lift.col_scale),
            serialize(lift.band),
        )


def control_rows():
    """Lifts with one stored entry shifted, which must be refused.

    Each of the three arrays is disturbed, not only the band. Position 0 of a
    scaling is always one, so shifting it is still a genuine corruption, and
    the controls also cover a position whose correct value is not one.
    """
    yield row("case", "rows", "cols", "modulus", "theta", "target", "position", "amount",
              "row_scale", "col_scale", "band", "verified")
    controls = [
        ("CONTROL-01", 3, 3, 7, 3, "band", 0, 1),
        ("CONTROL-02", 3, 3, 7, 3, "band", 2, 1),
        ("CONTROL-03", 3, 3, 7, 3, "band", 4, 3),
        ("CONTROL-04", 4, 4, 9, 2, "band", 1, 3),
        ("CONTROL-05", 4, 4, 15, 7, "band", 6, 5),
        ("CONTROL-06", 2, 5, 11, 4, "band", 3, 2),
        ("CONTROL-07", 5, 5, 16, 3, "band", 8, 8),
        ("CONTROL-08", 3, 3, (1 << 64) + 13, 5, "band", 2, 1),
        # The two arrays no band control can reach.
        ("CONTROL-09", 3, 3, 7, 3, "row", 2, 1),
        ("CONTROL-10", 3, 3, 7, 3, "col", 2, 1),
        ("CONTROL-11", 4, 4, 9, 2, "row", 1, 3),
        ("CONTROL-12", 4, 4, 15, 7, "col", 3, 5),
        ("CONTROL-13", 2, 5, 11, 4, "row", 1, 2),
        ("CONTROL-14", 5, 5, 16, 3, "col", 4, 8),
        ("CONTROL-15", 3, 3, (1 << 64) + 13, 5, "row", 1, 1),
        ("CONTROL-16", 3, 3, (1 << 64) + 13, 5, "col", 2, 7),
    ]
    for name, rows, cols, modulus, theta, target, position, amount in controls:
        lift = Lift(rows, cols, modulus, theta).corrupt(target, position, amount)
        yield row(
            f"REF-B04-{name}",
            rows,
            cols,
            modulus,
            theta,
            target,
            position,
            amount,
            serialize(lift.row_scale),
            serialize(lift.col_scale),
            serialize(lift.band),
            int(lift.verified()),
        )


def check_scope_record(fixtures):
    record = json.loads(SCOPE_RECORD.read_bytes())
    if record.get("fixtures") != fixtures:
        raise ValueError("B04 fixture identities differ from the proposed scope record")
    profile = PROFILE.relative_to(ROOT).as_posix()
    paths = [f"{profile}/src/{name}.rs" for name in ("lib", "folded_lift", "residue_arithmetic")]
    check_profile_snapshot(ROOT, record["code_snapshot"], paths)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--check", action="store_true", help="compare generated and checked-in bytes")
    action.add_argument("--write", action="store_true", help="replace generated fixtures")
    choice = parser.parse_args()

    try:
        examined = self_check_identity()
    except ValueError as error:
        parser.exit(1, f"{error}\n")
    print(f"the binomial identity holds on {examined} integer index pairs")

    # Every lift that exists must reproduce the matrix, and every lift that
    # does not exist must be reported as absent rather than wrong.
    accepted = 0
    for name, lift in cases():
        if lift.exists and not lift.verified():
            parser.exit(1, f"{name} has a unit theta yet its lift fails\n")
        if not lift.exists and lift.row_scale:
            parser.exit(1, f"{name} has no unit theta yet published a lift\n")
        accepted += int(lift.exists)
    print(f"{accepted} lifts exist and reproduce their matrix by direct exponentiation")

    # Every control must be refused, or it is not a control.
    for name, *_rest, verified in (
        line.split("\t") for line in list(control_rows())[1:]
    ):
        if verified != "0":
            parser.exit(1, f"{name} was meant to be refused but verifies\n")

    fixtures = []
    for name, build in {
        "folded_lift.tsv": case_rows,
        "folded_lift_controls.tsv": control_rows,
    }.items():
        path = FIXTURES / name
        rows = list(build())
        expected = ("\n".join(rows) + "\n").encode("ascii")
        if choice.write:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(expected)
        elif not path.is_file() or path.read_bytes() != expected:
            parser.exit(1, f"Independent B04 fixture differs: {path.relative_to(ROOT)}\n")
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
