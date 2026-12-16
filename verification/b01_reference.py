#!/usr/bin/env python3
"""Regenerate or compare the independent B01 solution-module fixtures.

The expected values here are obtained by exhaustive enumeration of
``(Z/mZ)^cols``, counting the vectors annihilated by each prefix of the row
system. This deliberately shares no step with the production method: it builds
no basis, performs no column operation, runs no Euclidean algorithm and never
forms a normal form. The two sides meet only at the published invariants.

Two quantities are published per case.

``cardinality``
    The order of the solution module of the whole system. The production side
    reproduces it by enumerating the span of its stored columns, which is a
    completeness check that the API's own soundness witness cannot give.

``drops``
    The index by which the module shrinks at each row, taken as the ratio of
    consecutive prefix orders. The solution module is an additive subgroup of
    ``(Z/mZ)^cols``, so each ratio is an exact divisor. The production side
    returns these indices directly from the pivot reduction, so the product of
    the published drops must equal ``modulus**cols // cardinality``.
"""

import argparse
import hashlib
import json
from itertools import product
from pathlib import Path

from profile_reference_source import check_profile_snapshot


ROOT = Path(__file__).resolve().parents[1]
PROFILE = ROOT / "profiles" / "integer-lattice"
FIXTURES = PROFILE / "tests" / "fixtures"
SCOPE_RECORD = ROOT / "verification" / "profile_evidence" / "b01-integer-lattice.json"


def row(*fields):
    return "\t".join(str(field) for field in fields)


def serialize(values):
    return ",".join(str(value) for value in values) or "-"


def annihilates(equation, vector, modulus):
    # Direct pairing of the supplied row with a candidate vector. No reduction
    # of the system and no stored basis participate.
    return sum(a * b for a, b in zip(equation, vector)) % modulus == 0


def prefix_orders(rows, cols, modulus):
    """Order of the solution module after each prefix, by enumeration."""
    space = list(product(range(modulus), repeat=cols))
    orders = [len(space)]
    for equation in rows:
        space = [vector for vector in space if annihilates(equation, vector, modulus)]
        orders.append(len(space))
    return orders


def case_rows():
    """Systems chosen to exercise every branch of the pivot reduction."""
    cases = [
        # (modulus, cols, rows) — composite, prime-power and prime moduli.
        (6, 2, []),
        (6, 2, [[1, 0]]),
        (6, 2, [[2, 0]]),
        (6, 2, [[3, 3]]),
        (6, 2, [[2, 3]]),
        (6, 2, [[0, 0], [2, 4]]),
        (6, 3, [[2, 3, 4], [3, 0, 3]]),
        (8, 2, [[2, 4]]),
        (8, 3, [[4, 6, 2], [2, 2, 2]]),
        (9, 2, [[3, 6], [6, 3]]),
        (12, 2, [[4, 6]]),
        (12, 3, [[6, 8, 10], [4, 4, 4], [3, 3, 3]]),
        (12, 3, [[0, 0, 0]]),
        (5, 3, [[1, 2, 3], [0, 1, 4]]),
        (7, 2, [[3, 5], [5, 3]]),
        (4, 4, [[2, 2, 2, 2], [0, 2, 0, 2]]),
        (10, 2, [[5, 5], [2, 8]]),
        (10, 3, [[5, 0, 5], [0, 2, 8], [1, 1, 1]]),
        (2, 3, [[1, 1, 0], [0, 1, 1]]),
        (3, 2, [[1, 1], [1, 2]]),
    ]
    yield row("case", "modulus", "cols", "row_count", "entries", "drops", "cardinality")
    for index, (modulus, cols, rows) in enumerate(cases, start=1):
        orders = prefix_orders(rows, cols, modulus)
        drops = [orders[step] // orders[step + 1] for step in range(len(rows))]
        entries = [value for equation in rows for value in equation]
        yield row(
            f"REF-B01-ELIM-{index:02d}",
            modulus,
            cols,
            len(rows),
            serialize(entries),
            serialize(drops),
            orders[-1],
        )


def width_rows():
    """Moduli at and beyond the 64-bit boundary, where products overflow.

    Enumeration is impossible at these widths, so the published value is a
    single pairing of a row with one explicit vector, computed in Python's
    arbitrary-precision integers. It checks the wide multiplication path alone,
    independently of any elimination.
    """
    boundary = 1 << 64
    moduli = [
        boundary - 59,
        boundary,
        boundary + 13,
        (1 << 127) - 1,
        (1 << 128) - 159,
    ]
    yield row("case", "modulus", "left", "right", "product")
    for index, modulus in enumerate(moduli, start=1):
        for offset, (left, right) in enumerate(
            [
                (modulus - 1, modulus - 1),
                (modulus - 1, 2),
                (modulus // 2, modulus // 2),
                (boundary - 1, boundary - 1),
                (modulus // 3, modulus - 7),
            ],
            start=1,
        ):
            left %= modulus
            right %= modulus
            yield row(
                f"REF-B01-WIDE-{index:02d}-{offset:02d}",
                modulus,
                left,
                right,
                (left * right) % modulus,
            )


def check_scope_record(fixtures):
    record = json.loads(SCOPE_RECORD.read_bytes())
    if record.get("fixtures") != fixtures:
        raise ValueError("B01 fixture identities differ from the proposed scope record")
    profile = PROFILE.relative_to(ROOT).as_posix()
    paths = [
        f"{profile}/src/{name}.rs"
        for name in ("lib", "module_elimination", "residue_arithmetic")
    ]
    check_profile_snapshot(ROOT, record["code_snapshot"], paths)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--check", action="store_true", help="compare generated and checked-in bytes")
    action.add_argument("--write", action="store_true", help="replace generated fixtures")
    choice = parser.parse_args()
    sources = {"module_elimination.tsv": case_rows, "wide_residue.tsv": width_rows}
    fixtures = []
    for name, build in sources.items():
        path = FIXTURES / name
        rows = list(build())
        expected = ("\n".join(rows) + "\n").encode("ascii")
        if choice.write:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(expected)
        elif not path.is_file() or path.read_bytes() != expected:
            parser.exit(1, f"Independent B01 fixture differs: {path.relative_to(ROOT)}\n")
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
