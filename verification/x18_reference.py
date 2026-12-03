"""Replay finite Hankel decomposition fixtures using exact dense arithmetic."""

import argparse
from fractions import Fraction
from itertools import product
from random import Random

from p23c_reference import ROOT, encode, require


FIXTURES = ROOT / "tests/fixtures/x18.tsv"


def kernel_record(case, labels, v, u, coefficient, r, low, corner, polynomial=None):
    pairs = list(product(range(len(labels)), repeat=2))
    require(len(pairs) == len(r) and len(labels) == len(u) == len(v), case)
    rank_entries = [coefficient * u[i] * u[j] for i, j in pairs]
    k = [a + b for a, b in zip(rank_entries, r)]
    index_products = [labels[i] * labels[j] for i, j in pairs]
    weights = [v[i] * v[j] for i, j in pairs]

    def quadratic(matrix, mask=None):
        if mask is None:
            mask = [True] * len(pairs)
        return sum(weight * entry for weight, entry, included in zip(weights, matrix, mask)
                   if included)

    masks = (
        [t <= low for t in index_products],
        [low < t < corner for t in index_products],
        [t >= corner for t in index_products],
    )
    require(all(sum(m) == 1 for m in zip(*masks)), f"{case} partition")
    regions = [encode((sum(mask), quadratic(k, mask), quadratic(r, mask),
                       quadratic(rank_entries, mask))) for mask in masks]
    total = quadratic(k)
    rank = coefficient * sum(a * b for a, b in zip(u, v)) ** 2
    diag = quadratic(r, [i == j for i, j in pairs])
    off_diag = quadratic(r, [i != j for i, j in pairs])
    corner_compensation = -quadratic(rank_entries, masks[2])
    require(total == rank + diag + off_diag, case)
    require(quadratic(r, masks[2]) == quadratic(k, masks[2]) + corner_compensation, case)
    args = [encode(labels), encode(v), encode(u), str(coefficient), encode(k), encode(r),
            str(low), str(corner)]
    expected = [encode((total, rank, diag, off_diag, corner_compensation)), *regions]
    if polynomial is not None:
        nodes, coeffs, delta = polynomial
        args += [encode(nodes), encode(coeffs), str(delta)]
        approximation = [sum(c * (nodes[i] * nodes[j]) ** j0 for j0, c in enumerate(coeffs))
                         for i, j in pairs]
        if all(abs(a - b) <= delta for a, b in zip(approximation, r)):
            alias_poly = quadratic(approximation)
            error = delta * sum(map(abs, v)) ** 2
            require(abs(total - (rank + alias_poly)) <= error, case)
            expected.append(encode((alias_poly, rank + alias_poly, error)))
        else:
            expected.append("None")
    return case, "decomposition", ";".join(args), ";".join(expected)


def records():
    q = Fraction
    yield kernel_record("X18-EMPTY", [], [], [], 0, [], 0, 1, ([], [], q(1, 2)))
    yield kernel_record("X18-NEGATIVE-ALIAS-WITH-POSITIVE-RANK", [1, 2], [1, -2],
                        [2, 3], 1, [-1, 2, 2, -3], 1, 4)
    corner = [-q(1, 4), -q(1, 2), -q(1, 2), -1]
    for label, coefficients, delta in (
        ("EXACT-CORNER-COMPENSATION", [0, -q(1, 4)], 0),
        ("SIGNED-COMPRESSED-BOUND", [q(1, 8), -q(1, 4)], q(1, 8)),
        ("CORNER-OMITTED-BY-POLYNOMIAL", [], q(1, 2)),
    ):
        yield kernel_record(f"X18-{label}", [1, 2], [1, -1], [1, q(1, 2)], 4, corner,
                            1, 4, ([1, 2], coefficients, delta))
    yield kernel_record("X18-ALIAS-ORDERED-PAIR", [1, 3], [-1, 2], [1, 2],
                        0, [0, -3, 5, 0], 0, 3)
    large = (1 << 64) - 1
    yield kernel_record("X18-NEAR-U128-SQUARE", [large], [1], [0], 0, [q(1, 3)],
                        large**2 - 1, large**2)
    rng = Random(230018)
    for order in range(1, 8):
        labels = sorted(rng.sample(range(1, 10), order))
        arrays = [[q(rng.randrange(-3, 4), i % 4 + 1) for i in range(count)]
                  for count in (order, order, order**2)]
        v, u, r = arrays
        yield kernel_record(f"X18-SIGNED-{order:02}", labels, v, u, q(order, order + 2),
                            r, labels[0] ** 2, labels[-1] ** 2 + 1)


def run(write=False):
    cases = list(records())
    require(len({case[0] for case in cases}) == len(cases), "repeated fixture ID")
    fixture = "# case\toperation\targuments\texpected\n" + "".join(
        "\t".join(row) + "\n" for row in cases
    )
    if write:
        FIXTURES.write_bytes(fixture.encode("utf-8"))
    require(FIXTURES.read_bytes() == fixture.encode("utf-8"), "X18 fixture mismatch")
    for case, *_ in cases:
        print(f"REFERENCE_CASE REF-{case}: PASS")
    print(f"PASS: {len(cases)} independent X18 exact fixtures")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="regenerate the checked-in fixtures")
    run(parser.parse_args().write)


if __name__ == "__main__":
    main()
