#!/usr/bin/env python3
"""Regenerate or compare the independent B03 rank-one pinning fixtures.

The implementation checks a finite-array criterion and, when every condition
holds, reports that two scalar assignments span a line. There are two things
worth checking independently, and this reference does both.

**Does the criterion imply its conclusion at all?**
    ``self_check_criterion`` sweeps a bounded space of configurations
    exhaustively: every weight, distinguished vector, incidence array,
    negation map, pair of vectors and pair of scalar assignments within the
    declared bounds. For each it evaluates the five conditions directly from
    the source statement and, where all hold, asserts that every two-by-two
    minor vanishes. A counterexample would mean the criterion is unsound or
    this transcription of it is wrong, and the sweep reports how many
    configurations actually met the conditions so a vacuous pass is visible.

**Does the implementation agree about which conditions hold?**
    The published fixtures carry, for each configuration, the *set* of
    conditions it violates. The replay requires a configuration with an empty
    set to be accepted and one with a non-empty set to be rejected for a
    condition in that set. Publishing the set rather than a single name keeps
    the fixture independent of the order the implementation checks in.

Configurations are built from a family that makes the conditions legible: with
all weights one and a distinguished vector of ones, the weighted self-product
is the row count, so the scaled norm holds exactly when the row count is L
times a unit; orthogonality says each column of each array sums to zero modulo
L squared; and the swap condition reduces to the vanishing of two-by-two minors
of the array's leading rows. Negative controls perturb one entry.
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
SCOPE_RECORD = ROOT / "verification" / "profile_evidence" / "b03-integer-lattice.json"
PREMISES = ("even", "norm", "action", "orthogonal", "swap")


def row(*fields):
    return "\t".join(str(field) for field in fields)


def serialize(values):
    return ",".join(str(value) for value in values) or "-"


class Configuration:
    """A pinning configuration, with the arrays laid out as the replay reads
    them: the entry at index i, row t and column x is at (i*rows + t)*cols + x.
    """

    def __init__(self, modulus, rows, cols, indices, weight, distinguished,
                 incidence, negate, left, right, first, second):
        self.modulus = modulus
        self.square = modulus * modulus
        self.rows = rows
        self.cols = cols
        self.indices = indices
        self.weight = [value % self.square for value in weight]
        self.distinguished = [value % self.square for value in distinguished]
        self.incidence = [value % self.square for value in incidence]
        self.negate = list(negate)
        self.left = [value % modulus for value in left]
        self.right = [value % modulus for value in right]
        self.first = [value % modulus for value in first]
        self.second = [value % modulus for value in second]

    def at(self, index, t, x):
        return self.incidence[(index * self.rows + t) * self.cols + x]

    # --- the five conditions, read off the source statement ----------------

    def even_holds(self):
        return all(
            self.first[i] == self.first[self.negate[i]]
            and self.second[i] == self.second[self.negate[i]]
            for i in range(self.indices)
        )

    def norm_holds(self):
        total = sum(
            self.weight[t] * self.distinguished[t] * self.distinguished[t]
            for t in range(self.rows)
        ) % self.square
        # L times a unit: L divides it and the quotient is coprime to L.
        return total % self.modulus == 0 and gcd(total // self.modulus, self.modulus) == 1

    def action_holds(self):
        for vector, scalars in ((self.left, self.first), (self.right, self.second)):
            for i in range(self.indices):
                for t in range(self.rows):
                    reached = sum(
                        self.at(i, t, x) * vector[x] for x in range(self.cols)
                    ) % self.modulus
                    if reached != (scalars[i] * self.distinguished[t]) % self.modulus:
                        return False
        return True

    def orthogonal_holds(self):
        return all(
            sum(
                self.weight[t] * self.at(i, t, x) * self.distinguished[t]
                for t in range(self.rows)
            ) % self.square == 0
            for i in range(self.indices)
            for x in range(self.cols)
        )

    def swap_holds(self):
        def entry(i, j, x, y):
            return sum(
                self.weight[t] * self.at(i, t, x) * self.at(j, t, y)
                for t in range(self.rows)
            ) % self.square

        for i in range(self.indices):
            for j in range(self.indices):
                if i == j or i == self.negate[j]:
                    continue
                for x in range(self.cols):
                    for y in range(self.cols):
                        if entry(i, j, x, y) != entry(j, i, x, y):
                            return False
        return True

    def violated(self):
        checks = {
            "even": self.even_holds,
            "norm": self.norm_holds,
            "action": self.action_holds,
            "orthogonal": self.orthogonal_holds,
            "swap": self.swap_holds,
        }
        return [name for name in PREMISES if not checks[name]()]

    def cross_holds(self):
        return all(
            (self.first[i] * self.second[j]) % self.modulus
            == (self.first[j] * self.second[i]) % self.modulus
            for i in range(self.indices)
            for j in range(self.indices)
        )


def self_check_criterion():
    """Exhaustively confirm that the conditions imply the conclusion.

    The sweep fixes the shape at two rows, two columns and two indices over
    L = 2 with unit weights and a distinguished vector of ones, and runs over
    every incidence array, negation map, vector pair and scalar assignment
    pair in that shape.

    Every self-map of the index set is swept, not only the involutions. The
    criterion requires no involutivity - the Lean statement carries a bare Neg
    instance - and the two constant maps are the cases that show why: each
    forces both scalar assignments constant through the evenness condition,
    which is quantified over every index, so the conclusion holds there for a
    different reason than under a genuine involution.

    Orthogonality and the swap depend only on the arrays and the negation, so
    they are evaluated once per array and the scalar data is enumerated only
    for arrays that pass. Arrays failing either condition cannot satisfy all
    five, so excluding them early loses no configuration: the sweep is still
    exhaustive over the space where the conclusion is claimed.
    """
    modulus, rows, cols, indices = 2, 2, 2, 2
    square = modulus * modulus
    weight = [1] * rows
    distinguished = [1] * rows
    scalar_space = list(product(range(modulus), repeat=indices))
    vector_space = list(product(range(modulus), repeat=cols))
    arrays = 0
    met = 0
    examined = 0
    for incidence in product(range(square), repeat=indices * rows * cols):
        for negate in product(range(indices), repeat=indices):
            negate = list(negate)
            probe = Configuration(
                modulus, rows, cols, indices, weight, distinguished, incidence,
                negate, vector_space[0], vector_space[0], scalar_space[0],
                scalar_space[0],
            )
            examined += 1
            if not probe.norm_holds() or not probe.orthogonal_holds():
                continue
            if not probe.swap_holds():
                continue
            arrays += 1
            for left in vector_space:
                for right in vector_space:
                    for first in scalar_space:
                        for second in scalar_space:
                            configuration = Configuration(
                                modulus, rows, cols, indices, weight,
                                distinguished, incidence, negate, left, right,
                                first, second,
                            )
                            if configuration.violated():
                                continue
                            met += 1
                            if not configuration.cross_holds():
                                raise ValueError(
                                    "the criterion does not imply a vanishing "
                                    f"minor: incidence={list(incidence)}, "
                                    f"negate={negate}, left={list(left)}, "
                                    f"right={list(right)}, first={list(first)}, "
                                    f"second={list(second)}"
                                )
    if met == 0:
        raise ValueError("the sweep met no configuration, so it proves nothing")
    return examined, arrays, met


def ones_family(modulus, cols, indices, leading, perturb=None):
    """Arrays with unit weights, a distinguished vector of ones, and a final
    row chosen so every column sums to zero modulo L squared.

    ``leading`` gives the entries of the first rows per index; the last row is
    forced. ``perturb`` adds a value at one position to break a condition.
    """
    rows = len(leading[0]) + 1
    square = modulus * modulus
    incidence = []
    for index in range(indices):
        columns = leading[index]
        for t in range(rows - 1):
            incidence.extend(value % square for value in columns[t])
        incidence.extend(
            (-sum(columns[t][x] for t in range(rows - 1))) % square
            for x in range(cols)
        )
    if perturb is not None:
        position, amount = perturb
        incidence[position] = (incidence[position] + amount) % square
    return rows, [1] * rows, [1] * rows, incidence


def cases():
    """Configurations covering acceptance and each condition in isolation."""
    built = []

    def add(name, modulus, cols, indices, leading, negate, left, right,
            first, second, perturb=None):
        rows, weight, distinguished, incidence = ones_family(
            modulus, cols, indices, leading, perturb
        )
        built.append((name, Configuration(
            modulus, rows, cols, indices, weight, distinguished, incidence,
            negate, left, right, first, second,
        )))

    # Accepted: L = 2, one column, both scalar assignments nonzero.
    add("ACCEPT-01", 2, 1, 2, [[[1]], [[1]]], [0, 1], [1], [1], [1, 1], [1, 1])
    # Accepted: the negation exchanges the two indices.
    add("ACCEPT-02", 2, 1, 2, [[[1]], [[1]]], [1, 0], [1], [1], [1, 1], [1, 1])
    # Accepted: a vanishing assignment on one index, so the minors are zero
    # for a different reason.
    add("ACCEPT-03", 2, 2, 2, [[[1, 1]], [[0, 0]]], [0, 1], [1, 0], [1, 0],
        [1, 0], [1, 0])
    # Accepted: L = 3, three rows, scalars equal across indices.
    add("ACCEPT-04", 3, 1, 2, [[[1], [1]], [[1], [1]]], [0, 1], [1], [2],
        [1, 1], [2, 2])
    # Accepted: zero arrays, the degenerate configuration.
    add("ACCEPT-05", 2, 2, 2, [[[0, 0]], [[0, 0]]], [1, 0], [1, 1], [0, 1],
        [0, 0], [0, 0])
    # Accepted: L = 3 with two columns and a rank-one leading block.
    add("ACCEPT-06", 3, 2, 2, [[[1, 2], [1, 2]], [[2, 4], [2, 4]]], [0, 1],
        [1, 1], [1, 1], [0, 0], [0, 0])

    # Even scalars broken: the negation exchanges indices with unequal values.
    add("REJECT-EVEN", 2, 1, 2, [[[1]], [[0]]], [1, 0], [1], [1], [1, 0],
        [1, 0])
    # Scaled norm broken: four rows over L = 2 give a self-product of four,
    # which is zero modulo four rather than two times a unit.
    add("REJECT-NORM", 2, 1, 2, [[[1], [1], [1]], [[1], [1], [1]]], [0, 1],
        [0], [0], [0, 0], [0, 0])
    # Row action broken: the scalars do not match what the arrays produce.
    add("REJECT-ACTION", 2, 1, 2, [[[1]], [[1]]], [0, 1], [1], [1], [0, 0],
        [0, 0])
    # Orthogonality broken in isolation: perturbing by L leaves the action
    # modulo L untouched and breaks only the column sum modulo L squared.
    add("REJECT-ORTHOGONAL", 2, 1, 2, [[[1]], [[1]]], [0, 1], [1], [1],
        [1, 1], [1, 1], perturb=(1, 2))
    # Swap broken in isolation, and load-bearing: the leading rows have a
    # nonvanishing minor over L = 2, every other condition still holds, and
    # the conclusion genuinely fails. Dropping this condition would make the
    # criterion unsound, not merely unproven.
    add("REJECT-SWAP", 2, 2, 2, [[[1, 0]], [[0, 1]]], [0, 1], [1, 0], [0, 1],
        [1, 0], [0, 1])

    # Accepted on a genuine negation. These are the *same arrays* as
    # REJECT-SWAP, for which the mixed products are not symmetric: entry(0,1)
    # at columns (0,1) is 2 while entry(1,0) there is 0. The only difference is
    # that the negation pairs the two indices, which exempts them, and
    # evenness then forces both scalar assignments constant across the pair, so
    # the conclusion holds regardless. Dropping the exemption rejects a
    # configuration the criterion accepts, which is what makes this case a
    # control on the exemption rather than on the swap condition.
    add("ACCEPT-NEGATED", 2, 2, 2, [[[1, 0]], [[0, 1]]], [1, 0], [1, 1],
        [1, 1], [1, 1], [1, 1])

    return built


def case_rows():
    yield row("case", "modulus", "rows", "cols", "indices", "weight",
              "distinguished", "incidence", "negate", "left", "right", "first",
              "second", "violated", "cross")
    for name, configuration in cases():
        yield row(
            f"REF-B03-{name}",
            configuration.modulus,
            configuration.rows,
            configuration.cols,
            configuration.indices,
            serialize(configuration.weight),
            serialize(configuration.distinguished),
            serialize(configuration.incidence),
            serialize(configuration.negate),
            serialize(configuration.left),
            serialize(configuration.right),
            serialize(configuration.first),
            serialize(configuration.second),
            serialize(configuration.violated()),
            int(configuration.cross_holds()),
        )


def check_scope_record(fixtures):
    record = json.loads(SCOPE_RECORD.read_bytes())
    if record.get("fixtures") != fixtures:
        raise ValueError("B03 fixture identities differ from the proposed scope record")
    profile = PROFILE.relative_to(ROOT).as_posix()
    paths = [f"{profile}/src/{name}.rs" for name in ("lib", "rank_one", "residue_arithmetic")]
    check_profile_snapshot(ROOT, record["code_snapshot"], paths)
    check_profile_anchors(ROOT, record["contracts"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--check", action="store_true", help="compare generated and checked-in bytes")
    action.add_argument("--write", action="store_true", help="replace generated fixtures")
    action.add_argument("--sweep", action="store_true", help="run the exhaustive criterion sweep only")
    choice = parser.parse_args()
    if choice.sweep:
        examined, arrays, met = self_check_criterion()
        print(f"swept {examined} array and negation pairs; {arrays} passed the array "
              f"conditions; {met} full configurations met every condition, all with "
              "vanishing minors")
        return
    try:
        examined, arrays, met = self_check_criterion()
    except ValueError as error:
        parser.exit(1, f"{error}\n")
    print(f"swept {examined} array and negation pairs; {arrays} passed the array "
          f"conditions; {met} full configurations met every condition, all with "
          "vanishing minors")
    # Every published configuration must agree with the criterion: those
    # meeting the conditions must have vanishing minors.
    for name, configuration in cases():
        if not configuration.violated() and not configuration.cross_holds():
            parser.exit(1, f"{name} meets every condition yet has a nonzero minor\n")
    accepted = sum(1 for _, configuration in cases() if not configuration.violated())
    print(f"{accepted} accepted configurations are consistent with the criterion")
    fixtures = []
    for name, build in {"rank_one_pinning.tsv": case_rows}.items():
        path = FIXTURES / name
        rows = list(build())
        expected = ("\n".join(rows) + "\n").encode("ascii")
        if choice.write:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(expected)
        elif not path.is_file() or path.read_bytes() != expected:
            parser.exit(1, f"Independent B03 fixture differs: {path.relative_to(ROOT)}\n")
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
