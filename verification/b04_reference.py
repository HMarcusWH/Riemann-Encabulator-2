#!/usr/bin/env python3
"""Regenerate or compare the independent B04 fixtures: the structured lift and the rank floor.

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

B04.2, the rank floor of Lemma 20.2, is checked here too and is a different
kind of object. Its two anchors, ``Adaptive.Condenser.two_sided`` and
``Adaptive.Condenser.half``, reach the matrices only through their ranks, so
the data is integers and this reference works in integers.

**Does the premise set force the checkable conclusion?**
    ``self_check_floor`` sweeps every small configuration. ``half`` concludes
    about the true two-sided ranks, which the premise data does not determine,
    but its proof uses only ``two_sided``, so the Frobenius floor
    ``max(0, a + b - t)`` should already reach half the rank somewhere. The
    sweep confirms that and counts, for each condition, how many configurations
    miss the floor while violating only that one — which is what says whether a
    condition is load-bearing or decorative.

**Do the two implementations agree on which conditions hold?**
    ``floor_rows`` publishes, per configuration, the sorted set of violated
    conditions rather than one verdict, so the fixture does not depend on the
    order either implementation checks in.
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



# --- B04.2: the two-sided rank floor of Lemma 20.2 -------------------------


def frobenius_floor(rank, left, right):
    """The lower bound on rank(V T Vt) given by Adaptive.Condenser.two_sided.

    Rearranging rank(VT) + rank(VTt) <= rank(T) + rank(VTVt) gives this. It is
    never negative, matching the natural subtraction the statement is in.
    """
    return max(0, left + right - rank)


def floor_violations(rank, order, window, left, right):
    """Which conditions of `half` a configuration fails, as a sorted list.

    Written from the Lean statement, not from the implementation. `realizable`
    is the one condition with no counterpart there: for genuine ranks it holds
    by construction, so `half` never states it, but a checker handed bare
    integers must enforce it or the certificate can be fabricated.
    """
    failed = []
    if rank <= 0:
        failed.append("positive")
    if rank > order or any(v > rank for v in left) or any(v > rank for v in right):
        failed.append("realizable")
    if not 4 * max(0, order - 1) < len(left) * window:
        failed.append("window")
    allowance = rank * max(0, order - 1)
    if sum(max(0, rank - v) for v in left) * window > allowance:
        failed.append("leftloss")
    if sum(max(0, rank - v) for v in right) * window > allowance:
        failed.append("rightloss")
    return sorted(failed)


def reaching_measurement(rank, left, right):
    """The first measurement whose Frobenius floor reaches half the rank."""
    for index, (a, b) in enumerate(zip(left, right)):
        if rank <= 2 * frobenius_floor(rank, a, b):
            return index, frobenius_floor(rank, a, b)
    return None, None


def self_check_floor(implication=8, isolation=6):
    """Sweep small configurations. Two separate questions, two passes.

    The first pass asks whether a premise-satisfying configuration always has a
    measurement whose Frobenius floor reaches half the rank. It enumerates
    realizable values only, because an unrealizable tuple is refused at once
    and tells that question nothing.

    The second asks which conditions are load-bearing, by counting
    configurations that miss the floor while violating exactly one. For that it
    must reach above the rank, so that ``realizable`` can be the one violated.
    """
    from itertools import product

    satisfying = 0
    for count in (1, 2, 3):
        for order in range(implication):
            for window in range(1, implication):
                allowance = max(0, order - 1)
                for rank in range(order + 1):
                    for left in product(range(rank + 1), repeat=count):
                        if sum(rank - v for v in left) * window > rank * allowance:
                            continue
                        for right in product(range(rank + 1), repeat=count):
                            if floor_violations(rank, order, window, left, right):
                                continue
                            satisfying += 1
                            if reaching_measurement(rank, left, right)[0] is None:
                                raise ValueError(
                                    f"premises hold at rank {rank}, order {order}, "
                                    f"window {window}, {left}, {right} yet no "
                                    f"measurement reaches the floor"
                                )

    conditions = ("positive", "realizable", "window", "leftloss", "rightloss")
    isolated = dict.fromkeys(conditions, 0)
    for order in range(isolation):
        for window in range(1, isolation):
            for count in range(1, 4):
                for rank in range(isolation):
                    span = rank + 3  # above the rank, so `realizable` can fail alone
                    for left in product(range(span), repeat=count):
                        for right in product(range(span), repeat=count):
                            failed = floor_violations(rank, order, window, left, right)
                            if len(failed) == 1 and reaching_measurement(rank, left, right)[0] is None:
                                isolated[failed[0]] += 1
    return satisfying, isolated


def floor_cases():
    """Configurations with the conditions each is meant to violate.

    The expected set is declared, not observed: ``floor_rows`` compares it
    against what ``floor_violations`` derives and fails on disagreement, and
    where ``reach`` is given it also checks which measurement reaches the
    floor. A first draft of this list had five "accepted" cases that silently
    violated realizability by putting the rank above the order, and one case
    that claimed the last measurement reached when the second did. Declaring
    the answer is what caught both.
    """
    built = []

    def add(name, rank, order, window, left, right, expect=(), reach=None):
        built.append((name, rank, order, window, left, right, sorted(expect), reach))

    # Accepted, with no loss at all.
    add("FLOOR-01", 1, 1, 1, (1,), (1,))
    add("FLOOR-02", 2, 3, 9, (2, 2), (2, 2))
    # Accepted with genuine loss on both sides. The total loss each side can
    # carry is bounded by rank*(order-1)/window, and the window condition
    # forces that below rank*measurements/4.
    add("FLOOR-03", 8, 8, 8, (8, 6, 6, 5), (7, 6, 6, 6))
    # The first measurement misses the floor and a later one reaches it, so a
    # checker that only looked at the first would refuse this.
    add("FLOOR-04", 8, 8, 8, (5, 8, 6, 6), (6, 7, 6, 6), reach=1)
    # Only the *last* measurement reaches. This is tight and the parameters are
    # not free: with J-1 measurements missing, the summed loss must exceed
    # (J-1)(rank/2 + 1) while the two bounds hold it below rank*(order-1)/window
    # on each side, and the window condition holds the window above
    # 4(order-1)/J. A first attempt at rank 8 over four measurements was
    # infeasible for that reason and reached at measurement 1 instead.
    add("FLOOR-05", 12, 51, 41, (5, 5, 12, 12, 12), (12, 12, 5, 5, 12), reach=4)
    # Wide values, to exercise the checked products rather than the ceilings.
    add("FLOOR-WIDE-01", 65_536, 65_537, 300_000, (65_536, 65_530), (65_536, 65_536))
    add("FLOOR-WIDE-02", 1_000, 1_000, 4_000, (1_000, 800), (1_000, 900))

    # Rank zero. The conclusion is vacuous there, so no configuration can miss
    # the floor by violating positivity alone; the anchor demands it anyway.
    add("REFUSE-POSITIVE-01", 0, 3, 9, (0, 0), (0, 0), ("positive",))
    add("REFUSE-POSITIVE-02", 0, 0, 1, (0,), (0,), ("positive",))
    # Not the ranks of any matrices: a one-sided rank above rank(T), on either
    # side, and rank(T) above the order.
    add("REFUSE-REALIZABLE-01", 2, 3, 9, (7, 7), (7, 7), ("realizable",))
    add("REFUSE-REALIZABLE-02", 2, 3, 9, (2, 2), (5, 2), ("realizable",))
    add("REFUSE-REALIZABLE-03", 5, 2, 9, (5, 5), (5, 5), ("realizable",))
    # Too few measurements, or too narrow a window, for the averaging to bite.
    add("REFUSE-WINDOW-01", 2, 3, 4, (2, 2), (2, 2), ("window",))
    add("REFUSE-WINDOW-02", 1, 2, 1, (0,), (0,), ("window",))
    # The summed loss exceeds the allowance on exactly one side.
    add("REFUSE-LEFT-01", 1, 1, 1, (0,), (1,), ("leftloss",))
    add("REFUSE-RIGHT-01", 1, 1, 1, (1,), (0,), ("rightloss",))
    add("REFUSE-LEFT-02", 4, 4, 7, (4, 2), (4, 4), ("leftloss",))
    add("REFUSE-RIGHT-02", 4, 4, 7, (4, 4), (4, 2), ("rightloss",))
    # Both sides at once, so the fixture does not depend on which is read first.
    add("REFUSE-BOTH-01", 4, 4, 7, (4, 2), (4, 2), ("leftloss", "rightloss"))
    return built


def floor_rows():
    """One row per configuration, publishing the violated conditions.

    The violated set is published rather than a single verdict, so the fixture
    does not depend on the order either implementation checks in.
    """
    yield row("case", "rank", "order", "window", "measurements", "left", "right",
              "violations", "measurement", "floor")
    for name, rank, order, window, left, right, expect, reach in floor_cases():
        failed = floor_violations(rank, order, window, left, right)
        if failed != expect:
            raise ValueError(
                f"{name}: declared violations {expect} but derived {failed}"
            )
        if failed:
            index, floor = None, None
        else:
            index, floor = reaching_measurement(rank, left, right)
            if index is None:
                raise ValueError(f"{name}: premises hold yet no measurement reaches the floor")
            if reach is not None and index != reach:
                raise ValueError(
                    f"{name}: declared the floor reached at measurement {reach}, derived {index}"
                )
        yield row(
            f"REF-B04-{name}",
            rank,
            order,
            window,
            len(left),
            serialize(left),
            serialize(right),
            ",".join(failed) if failed else "-",
            "-" if index is None else index,
            "-" if floor is None else floor,
        )


def two_sided_rows():
    """Claimed four-rank tuples, and whether Frobenius admits them.

    A refusal here refutes the data: no matrices over a field have those four
    ranks. An acceptance does not assert that any do.
    """
    yield row("case", "rank", "left", "right", "two_sided", "admissible", "floor")
    claims = [
        ("TWO-01", 4, 4, 4, 4, True),
        ("TWO-02", 4, 4, 4, 3, False),
        ("TWO-03", 4, 3, 3, 2, True),
        ("TWO-04", 4, 3, 3, 1, False),
        ("TWO-05", 5, 5, 5, 5, True),
        ("TWO-06", 5, 5, 5, 4, False),
        ("TWO-07", 3, 0, 0, 0, True),
        ("TWO-08", 3, 2, 1, 0, True),
        ("TWO-09", 6, 6, 5, 4, False),
        ("TWO-10", 6, 6, 5, 5, True),
        # Unrealizable one-sided ranks: no answer about admissibility.
        ("TWO-UNREAL-01", 3, 4, 3, 4, None),
        ("TWO-UNREAL-02", 3, 3, 9, 9, None),
    ]
    for name, rank, left, right, two_sided, admissible in claims:
        floor = frobenius_floor(rank, left, right)
        if left > rank or right > rank:
            if admissible is not None:
                raise ValueError(f"{name}: unrealizable claim must publish no verdict")
            published, floor_field = "-", "-"
        else:
            if admissible != (two_sided >= floor):
                raise ValueError(f"{name}: published admissibility disagrees with Frobenius")
            published, floor_field = int(admissible), floor
        yield row(f"REF-B04-{name}", rank, left, right, two_sided, published, floor_field)


def check_scope_record(fixtures):
    record = json.loads(SCOPE_RECORD.read_bytes())
    if record.get("fixtures") != fixtures:
        raise ValueError("B04 fixture identities differ from the proposed scope record")
    profile = PROFILE.relative_to(ROOT).as_posix()
    paths = [
        f"{profile}/src/{name}.rs"
        for name in ("lib", "folded_lift", "rank_floor", "residue_arithmetic")
    ]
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

    # B04.2: the sweep is the only thing that tests the implication; the
    # fixture below tests only that two implementations agree on the premises.
    try:
        satisfying, isolated = self_check_floor()
    except ValueError as error:
        parser.exit(1, f"{error}\n")
    print(
        f"{satisfying} premise-satisfying rank-floor configurations all reach the floor"
    )
    decorative = [name for name, count in isolated.items() if count == 0]
    if sorted(decorative) != ["positive", "realizable"]:
        parser.exit(1, f"unexpected set of conditions with no isolating control: {decorative}\n")
    print(
        "  isolating configurations per condition: "
        + ", ".join(f"{name} {count}" for name, count in isolated.items())
    )
    print(
        "  positive and realizable have none by construction: at rank zero the"
        " conclusion is vacuous, and unrealizable data only makes the floor easier"
    )

    fixtures = []
    for name, build in {
        "folded_lift.tsv": case_rows,
        "folded_lift_controls.tsv": control_rows,
        "rank_floor.tsv": floor_rows,
        "two_sided_ranks.tsv": two_sided_rows,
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
