#!/usr/bin/env python3
"""Regenerate the S12 coefficient and finite-ring reference cases."""

import argparse
from fractions import Fraction
from hashlib import sha1, sha256
from itertools import product
import json
from math import factorial, prod
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
FIXTURES = Path("profiles/multivariate/tests/fixtures")
SCOPE = Path("verification/profile_evidence/s12-multivariate.json")


def compositions(total):
    return (
        (a, b, total - a - b)
        for a in range(total + 1)
        for b in range(total - a + 1)
    )


def multinomial(parts):
    return factorial(sum(parts)) // prod(map(factorial, parts))


def image(terms, matrix):
    """Expand each source monomial by the exact multinomial formula."""
    coefficients = {}
    for exponent, coefficient in terms:
        for table in product(*(compositions(power) for power in exponent)):
            result = tuple(map(sum, zip(*table)))
            contribution = coefficient
            for powers, row in zip(table, matrix):
                contribution *= multinomial(powers) * prod(
                    weight**power for weight, power in zip(row, powers)
                )
            coefficients[result] = coefficients.get(result, 0) + contribution
    return [(exponent, value) for exponent, value in sorted(coefficients.items()) if value]


def pack_terms(terms):
    return ";".join(
        f"{','.join(map(str, exponent))}:{coefficient}" for exponent, coefficient in terms
    ) or "-"


def substitution_cases():
    polynomials = (
        (),
        (((0, 0, 0), Fraction(-3, 5)),),
        (
            ((0, 1, 0), Fraction(-2, 3)),
            ((0, 2, 1), Fraction(2, 7)),
            ((2, 0, 1), Fraction(-5, 6)),
            ((3, 1, 0), Fraction(7, 5)),
        ),
        (
            ((0, 2, 0), Fraction(-1)),
            ((1, 1, 0), Fraction(2)),
            ((2, 0, 0), Fraction(-1)),
        ),
    )
    matrices = (
        ((1, 0, 0), (0, 1, 0), (0, 0, 1)),
        ((0, 0, 0), (0, 0, 0), (0, 0, 0)),
        ((0, 1, 0), (0, 0, 1), (1, 0, 0)),
        ((1, 0, 1), (1, 0, 1), (0, 2, -1)),
        ((1, 2, 3), (0, 1, 2), (-1, 0, 2)),
        ((Fraction(1, 2), 0, Fraction(2, 3)), (0, -1, 0), (1, -2, Fraction(-1, 2))),
    )
    for index, (terms, matrix) in enumerate(product(polynomials, matrices)):
        yield (
            f"linear-{index:02}",
            pack_terms(terms),
            ",".join(str(weight) for row in matrix for weight in row),
            pack_terms(image(terms, matrix)),
        )


def residue_weight_cases():
    rings = ((2, 5, 1), (2, 7, 2), (2, 9, 3), (3, 4, 1), (3, 6, 2), (5, 4, 1))
    for prime, exponent, cutoff in rings:
        modulus = prime**exponent
        for degree in range(prime**cutoff):
            for parts in compositions(degree):
                weight = Fraction(prime ** (len(parts) * cutoff), multinomial(parts))
                # Search the ring for the unique solution after exact rational cancellation.
                solutions = [
                    value
                    for value in range(modulus)
                    if (value * weight.denominator - weight.numerator) % modulus == 0
                ]
                if len(solutions) != 1:
                    raise ValueError(f"nonunit denominator at {(prime, exponent, cutoff, parts)}")
                yield prime, exponent, cutoff, ",".join(map(str, parts)), solutions[0]


def rows(header, cases):
    return ("\n".join("\t".join(map(str, fields)) for fields in (header, *cases)) + "\n").encode()


def check_scope(fixtures):
    scope = json.loads((ROOT / SCOPE).read_text(encoding="utf-8"))
    expected = [
        {"path": path.as_posix(), "case_count": data.count(b"\n") - 1, "sha256": sha256(data).hexdigest()}
        for path, data in fixtures.items()
    ]
    if scope["fixtures"] != expected:
        raise ValueError("S12 fixture identities disagree with the proposed scope")
    for entry in scope["code_snapshot"]["sources"]:
        data = (ROOT / entry["path"]).read_bytes()
        frame = f"blob {len(data)}\0".encode() + data
        if entry["sha256"] != sha256(data).hexdigest() or entry["blob_sha1"] != sha1(frame).hexdigest():
            raise ValueError(f"S12 scope source differs from {entry['path']}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--write", action="store_true")
    args = parser.parse_args()
    fixtures = {
        FIXTURES / "linear.tsv": rows(("case", "polynomial", "matrix", "image"), substitution_cases()),
        FIXTURES / "residue-weight.tsv": rows(
            ("prime", "exponent", "cutoff", "powers", "weight"), residue_weight_cases()
        ),
    }
    for path, data in fixtures.items():
        output = ROOT / path
        if args.write:
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_bytes(data)
        elif output.read_bytes() != data:
            raise SystemExit(f"S12 fixture differs from independent reference: {path}")
        print(f"{path.as_posix()}: {data.count(bytes([10])) - 1} exact cases")
    if args.check:
        check_scope(fixtures)


if __name__ == "__main__":
    main()
