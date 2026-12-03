"""Reproduce complete cell/fingerprint/removal ledgers by a dense exact model."""

import argparse
from collections import Counter
from fractions import Fraction
from itertools import product
from random import Random

from p23c_reference import ROOT, encode, require


FIXTURES = ROOT / "tests/fixtures/s09.tsv"


def field(records):
    return encode(":".join(map(str, record)) for record in records)


def label_model(case, regions, cells, labels, bins, density, removals, removed_ids, threshold):
    args = ";".join((
        field(regions), field(cells), field(labels), field(bins), str(density),
        field((target, partner if partner is not None else "-", int(credit))
              for target, partner, credit in removals),
        encode(removed_ids), str(threshold) if threshold is not None else "-"
    ))
    # Fixtures are short, so compare explicit integer cell coverage.
    region_points = [i for lo, hi in regions for i in range(lo, hi)]
    cell_points = [i for lo, hi, *_ in cells for i in range(lo, hi)]
    if (region_points != cell_points or len(set(region_points)) != len(region_points)
            or any(lo >= hi for lo, hi in regions)
            or any(lo >= hi or (threshold is not None and lo < threshold < hi)
                   for lo, hi, *_ in cells)):
        return case, "population", args, "InvalidPartition"
    references = dict(bins)
    if (len(references) != len(bins) or list(references) != sorted(references)
            or any(value < 0 for value in references.values())
            or sum(references.values()) != density
            or any(m != (hi - lo) * density for lo, hi, m, _ in cells)):
        return case, "population", args, "InvalidReference"
    for _, x, cell, fingerprint, _ in labels:
        if (cell >= len(cells) or not cells[cell][0] <= x < cells[cell][1]
                or fingerprint not in references):
            return case, "population", args, "InvalidMembership"

    by_id = {label[0]: label for label in labels}
    if len(by_id) != len(labels):
        return case, "population", args, "DuplicateId"
    endpoints = [identity for first, second, _ in removals for identity in (first, second)
                 if identity is not None]
    removed = set(endpoints)
    if (len(removed) != len(endpoints) or removed - by_id.keys()
            or len(set(removed_ids)) != len(removed_ids) or removed != set(removed_ids)):
        return case, "population", args, "InvalidRemoval"
    credited = Counter()
    for target, partner, credit in removals:
        if partner is None:
            if credit:
                return case, "population", args, "InvalidRemoval"
            continue
        left, right = by_id[target], by_id[partner]
        if left[4] == right[4] or credit and left[2] != right[2]:
            return case, "population", args, "InvalidRemoval"
        if credit:
            credited[left[2]] += 1

    details = []
    histogram = []
    fingerprint_total = 0
    opposed_positive = opposed_negative = shared_discrepancy = shared_removal = energy = 0
    for i, (lo, hi, m, weight) in enumerate(cells):
        local = [row for row in labels if row[2] == i]
        gone = [row for row in local if row[0] in removed]
        remaining = [row for row in local if row[0] not in removed]
        positive = sum(row[4] == 1 for row in remaining)
        negative = sum(row[4] == -1 for row in remaining)
        raw_charge = sum(row[4] for row in local)
        removed_charge = sum(row[4] for row in gone)
        survivor = sum(row[4] for row in remaining)
        require(survivor == raw_charge - removed_charge == positive - negative, case)
        center = Fraction(m - len(gone), 2)
        e, o = positive - center, negative - center
        delta = len(local) - m
        height = max(abs(raw_charge), abs(survivor))
        require(e + o == delta and e - o == survivor, case)
        counts = Counter(row[3] for row in local)
        l1 = sum(abs(counts[key] - (hi - lo) * rho) for key, rho in references.items())
        fingerprint_total += l1**2
        histogram += [(i, key, counts[key]) for key in references]
        side = "-" if threshold is None else ("old" if hi <= threshold else "late")
        details.append((len(local), len(gone), positive, negative, raw_charge, removed_charge,
                        height, center, e, o, survivor, delta, l1, credited[i], side))

        opposed_positive += 4 * weight * max(e, 0) * max(-o, 0)
        opposed_negative += 4 * weight * max(o, 0) * max(-e, 0)
        shared_discrepancy += weight * delta**2
        shared_removal += 2 * weight * height * abs(removed_charge)
        energy += weight * raw_charge**2
    budget = opposed_positive + opposed_negative + shared_discrepancy + shared_removal
    require(0 <= energy <= budget, case)
    expected = ";".join((encode((fingerprint_total, opposed_positive, opposed_negative,
                                 shared_discrepancy, shared_removal, energy, budget)),
                         field(details), field(histogram)))
    return case, "population", args, expected


def records():
    q = Fraction
    region = [(-2, 2)]
    cells = [(-2, 0, 2, q(1, 2)), (0, 2, 2, 2)]
    bins = [(1, q(1, 2)), (2, q(1, 4)), (3, q(1, 4))]
    labels = [(19, -2, 0, 1, -1), (21, 0, 1, 2, 1), (13, -2, 0, 1, 1),
              (11, -1, 0, 2, -1), (25, 1, 1, 2, 1), (17, -1, 0, 1, 1),
              (27, 0, 1, 2, -1)]
    removals = [(13, 11, True), (17, None, False)]
    union = [17, 11, 13]

    def base(case, **overrides):
        args = dict(regions=region, cells=cells, labels=labels, bins=bins, density=q(1),
                    removals=removals, removed_ids=union, threshold=0)
        args.update(overrides)
        return label_model(f"S09-{case}", **args)

    result = base("COMPLETE")
    require(result[3].startswith("25,0,0,4,1,2,5;"), "complete ledger baseline")
    yield result
    yield base("EMPTY", regions=[], cells=[], labels=[], removals=[], removed_ids=[])
    yield base("ZERO-POPULATION", labels=[], removals=[], removed_ids=[])
    yield base("OPPOSED-BOTH", labels=[(2, -2, 0, 1, 1), (5, -1, 0, 2, 1),
                                      (7, 0, 1, 3, -1), (9, 1, 1, 3, -1)],
               removals=[], removed_ids=[])
    yield base("CROSS-CELL-UNION", removals=[(13, 27, False)], removed_ids=[13, 27])
    yield base("CROSS-CELL-CANCELLATION", removals=[(13, 27, True)], removed_ids=[13, 27])
    yield base("SAME-SIGN", removals=[(13, 25, False)], removed_ids=[13, 25])
    yield base("SELF-PAIR", removals=[(13, 13, True)], removed_ids=[13])
    yield base("MISSING-SPENT", removed_ids=[13, 17])
    yield base("SPENT-REUSED", removals=[(13, 11, True), (11, 17, True)], removed_ids=[13, 11, 17])
    yield base("DUPLICATE-REMOVED-UNION", removed_ids=[11, 13, 13])
    yield base("DUPLICATE-IDS", labels=labels + [labels[0]])
    yield base("UNMATCHED-CREDIT", removals=[(13, None, True)], removed_ids=[13])
    yield base("ID-OUTSIDE-UNIVERSE", removals=[(13, 99, True)], removed_ids=[13, 99])
    yield base("HALF-OPEN-WRONG-CELL", labels=[(13, 0, 0, 1, 1)], removals=[], removed_ids=[])
    yield base("MISSING-KEY", labels=[(13, 0, 1, 99, 1)], removals=[], removed_ids=[])
    yield base("OVERLAP", cells=[(-2, 1, 3, 1), (0, 2, 2, 1)])
    yield base("GAP-INSIDE-REGION", cells=[(-2, -1, 1, 1), (0, 2, 2, 1)])
    yield base("GAP-OUTSIDE-REGION", regions=[(-2, 0), (1, 2)], cells=[(-2, 0, 2, 1), (1, 2, 1, 1)],
               labels=[(13, -1, 0, 2, -1), (11, 1, 1, 3, 1)], removals=[], removed_ids=[])
    yield base("THRESHOLD-STRADDLE", threshold=-1)
    yield base("BAD-CELL-REFERENCE", cells=[(-2, 0, 1, 1), (0, 2, 2, 1)])
    yield base("BAD-NORMALIZATION", density=q(1, 2))
    yield base("DUPLICATE-REFERENCE", bins=[(1, q(1, 2)), (1, q(1, 2))])
    rng = Random(230009)
    for i in range(12):
        counts = [rng.randrange(5) for _ in range(2)]
        sample = [(20 * j + k, cells[j][0] + k % 2, j, rng.randrange(1, 4),
                   rng.choice((-1, 1))) for j, count in enumerate(counts) for k in range(count)]
        rng.shuffle(sample)
        targets = rng.sample([row[0] for row in sample], rng.randrange(len(sample) + 1))
        yield base(f"SIGNED-{i:02}", labels=sample,
                   removals=[(identity, None, False) for identity in targets], removed_ids=targets)

    # Exercise the entire small missing-bin grid in the dense and equivalent
    # sparse formulations without assuming the signed sum equals the L1 norm.
    for width, counts in product(range(6), product(range(4), repeat=3)):
        expected = [width * mass for _, mass in bins]
        dense = sum(abs(c - mass) for c, mass in zip(counts, expected))
        sparse = sum(expected) + sum(abs(c - mass) - mass for c, mass in zip(counts, expected) if c)
        require(dense == sparse, "sparse full-reference discrepancy")


def run(write=False):
    cases = list(records())
    require(len({case[0] for case in cases}) == len(cases), "repeated fixture ID")
    fixture = "# case\toperation\targuments\texpected\n" + "".join(
        "\t".join(row) + "\n" for row in cases
    )
    if write:
        FIXTURES.write_bytes(fixture.encode("utf-8"))
    require(FIXTURES.read_bytes() == fixture.encode("utf-8"), "S09 fixture mismatch")
    for case, *_ in cases:
        print(f"REFERENCE_CASE REF-{case}: PASS")
    print(f"PASS: {len(cases)} independent S09 population fixtures and 384 dense comparisons")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="regenerate the checked-in fixtures")
    run(parser.parse_args().write)


if __name__ == "__main__":
    main()
