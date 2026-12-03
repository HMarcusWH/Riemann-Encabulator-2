#!/usr/bin/env python3
"""Regenerate or compare the independent S13 finite-combinatorics fixtures."""

import argparse
import hashlib
import json
from fractions import Fraction
from itertools import combinations_with_replacement, permutations, product
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PROFILE = ROOT / "profiles" / "finite-combinatorics"
FIXTURES = PROFILE / "tests" / "fixtures"
SCOPE_RECORD = ROOT / "verification" / "profile_evidence" / "s13-finite-combinatorics.json"
THRESHOLD_VALUES = tuple(Fraction(v) for v in ("-2/3", "-1/2", "0", "1/3", "2/3"))


def row(*fields):
    return "\t".join(str(field) for field in fields)


def serialize(values):
    return ",".join(str(value) for value in values) or "-"


def permutation_sign(values):
    inversions = sum(a > b for index, a in enumerate(values) for b in values[index + 1 :])
    return (-1) ** inversions


def direct_threshold_determinant(x, y, weighted_permutations):
    # Evaluate the indicator matrix with the Leibniz formula. This uses
    # neither the production interlacing criterion nor matrix elimination.
    return sum(
        sign * all(y[column] < x[index] for index, column in enumerate(columns))
        for columns, sign in weighted_permutations
    )


def threshold_rows():
    yield row("case", "x", "y", "determinant")
    for size in range(4):
        vectors = tuple(
            tuple(reversed(values))
            for values in combinations_with_replacement(THRESHOLD_VALUES, size)
        )
        signed_columns = tuple((values, permutation_sign(values)) for values in permutations(range(size)))
        for x_index, x in enumerate(vectors):
            for y_index, y in enumerate(vectors):
                yield row(
                    f"REF-S13-THRESHOLD-{size:02}-{x_index:02}-{y_index:02}",
                    serialize(x),
                    serialize(y),
                    direct_threshold_determinant(x, y, signed_columns),
                )


def enumerate_buckets(dimension, alphabet, row_width):
    buckets = [[] for _ in range(row_width)]
    for member in product(range(alphabet), repeat=dimension):
        buckets[sum(digit * digit for digit in member)].append(member)
    return buckets


def sphere_rows():
    yield row("case", "dimension", "alphabet", "max_ratio", "modulus",
              "entries", "transitions", "bits", "norm", "count", "lower",
              "table", "digits", "encodings")
    # Exercise exact cyclic moduli and strictly larger moduli for the same
    # box, singleton alphabets, ties, holes in the last row, and all ranks.
    for dimension, alphabet, max_ratio in product(range(1, 5), range(1, 5), (1, 3)):
        radix = max_ratio * alphabet
        modulus = radix ** dimension + int(max_ratio == 1)
        row_width = dimension * (alphabet - 1) ** 2 + 1
        table = []
        for prefix_length in range(dimension + 1):
            # Enumerate each complete prefix space independently. This
            # never feeds a previously counted row into a recurrence.
            buckets = enumerate_buckets(prefix_length, alphabet, row_width)
            table.extend(len(bucket) for bucket in buckets)
        norm = max(range(row_width), key=lambda index: (len(buckets[index]), -index))
        members = buckets[norm]
        box_count = alphabet ** dimension
        encodings = (
            sum(digit * radix ** (dimension - 1 - index) for index, digit in enumerate(member))
            for member in members
        )
        yield row(
            f"REF-S13-SPHERE-{dimension:02}-{alphabet:02}-{max_ratio:02}",
            dimension, alphabet, max_ratio, modulus, len(table),
            dimension * alphabet * row_width, box_count.bit_length(),
            norm, len(members), (box_count + row_width - 1) // row_width,
            serialize(table),
            serialize(digit for member in members for digit in member),
            serialize(encodings),
        )


def check_scope_record(fixtures):
    record = json.loads(SCOPE_RECORD.read_bytes())
    if record.get("fixtures") != fixtures:
        raise ValueError("S13 fixture identities differ from the proposed scope record")
    declared = {item["path"]: item for item in record["code_snapshot"]["sources"]}
    expected_paths = ((PROFILE / "src" / name) for name in ("lib.rs", "sphere.rs"))
    used = set()
    for path in expected_paths:
        relative = path.relative_to(ROOT).as_posix()
        used.add(relative)
        source = path.read_bytes()
        framed = f"blob {len(source)}\0".encode("ascii") + source
        identity = {
            "path": relative,
            "sha256": hashlib.sha256(source).hexdigest(),
            "blob_sha1": hashlib.sha1(framed, usedforsecurity=False).hexdigest(),
        }
        if declared.get(relative) != identity:
            raise ValueError(f"S13 source identity differs from the proposed scope record: {relative}")
    if used != declared.keys() or len(used) != len(record["code_snapshot"]["sources"]):
        raise ValueError("S13 proposed scope record does not list exactly the profile implementation")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--check", action="store_true", help="compare generated and checked-in bytes")
    action.add_argument("--write", action="store_true", help="replace generated fixtures")
    choice = parser.parse_args()
    sources = {"threshold.tsv": threshold_rows, "sphere.tsv": sphere_rows}
    fixtures = []
    for name, build in sources.items():
        path = FIXTURES / name
        rows = list(build())
        expected = ("\n".join(rows) + "\n").encode("ascii")
        if choice.write:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(expected)
        elif not path.is_file() or path.read_bytes() != expected:
            parser.exit(1, f"Independent S13 fixture differs: {path.relative_to(ROOT)}\n")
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
