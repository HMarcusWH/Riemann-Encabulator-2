"""Independent finite-coordinate oracle for the four graded core contracts."""

import argparse
from fractions import Fraction
from itertools import product
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = Path("tests/fixtures/graded-core.tsv")


def sign(order):
    """Peel off elements and count transpositions to the front."""
    remaining = sorted(order)
    parity = 0
    for value in order:
        parity += remaining.index(value)
        remaining.remove(value)
    return (-1) ** parity


def csv(items):
    return ",".join(str(item).lower() for item in items)


def matrix(raw, cols):
    values = list(map(Fraction, raw.split(",")))
    return [values[i : i + cols] for i in range(0, len(values), cols)]


def act(a, v):
    return [sum(x * y for x, y in zip(row, v, strict=True)) for row in a]


def add(x, y):
    return [a + b for a, b in zip(x, y, strict=True)]


def records():
    # A shifted chain basis, indexed by enumerating the Cartesian product.
    src, dst = [3, 0, -1], [2, -1]
    converted = [1 - v for v in src]
    raw = "0,2/3,0,-1/2,0,0"
    f = matrix(raw, len(src))
    basis = list(product(range(len(dst)), range(len(src))))
    weights = {dst[i] - converted[j] for i, j in basis if f[i][j]}
    yield (
        "REF-SOLVER-GRADED",
        ";".join((csv(src), csv(dst), raw)),
        csv([*converted, len(basis), basis.index((1, 1)), weights == {1}]),
    )

    # Only odd basis vectors affect the graded sign.
    deg, perm = [1, 2, -3, 1], [2, 0, 1, 3]
    subset = [0, 2, 4]
    complement = sorted(set(range(5)) - set(subset))
    face = perm[:1] + perm[2:]
    yield (
        "REF-SOLVER-SIGNED-ACTION",
        ";".join(map(csv, (deg, perm, subset))),
        csv(
            [
                sign([i for i in perm if deg[i] % 2]),
                -1,
                *face,
                sign(subset + complement),
                *complement,
            ]
        ),
    )

    # Check by evaluating functions on vectors, including nonbasis vectors.
    data = ("0,0,2/3,0", "0,0,0,3/5,0,0,0,0,0", "5/6,0,0,3/4,0,0", "0,5/4,0,0,0,0")
    da, db, f, h = [matrix(a, n) for a, n in zip(data, (2, 3, 2, 2), strict=True)]
    vectors = list(product(range(-1, 2), repeat=2))
    yield (
        "REF-SOLVER-CHAIN-MAP",
        ";".join(data),
        csv(
            [
                all(not any(act(da, act(da, v))) for v in vectors),
                all(
                    not any(act(db, act(db, v)))
                    for v in product(range(-1, 2), repeat=3)
                ),
                all(act(db, act(f, v)) == act(f, act(da, v)) for v in vectors),
                all(
                    add(act(db, act(h, v)), act(h, act(da, v))) == act(f, v)
                    for v in vectors
                ),
            ]
        ),
    )

    # Test every filtration step directly on the generators of F^p.
    f = matrix(raw, len(src))
    inclusion = all(
        not any(z and t < p + 1 for z, t in zip(column, dst, strict=True))
        for p in range(min(converted), max(converted) + 1)
        for column, degree in zip(zip(*f, strict=True), converted, strict=True)
        if degree >= p
    )
    p, q, r = -1, 3, 3
    neighbors = [p - r, p + q - 1 - (p - r), p + r, p + q + 1 - (p + r)]
    yield (
        "REF-SOLVER-FILTERED-MAP",
        ";".join((csv(converted), csv(dst), raw, csv([p, q, r]))),
        csv([inclusion, *neighbors]),
    )


def run(root=ROOT, *, write=False):
    cases = list(records())
    data = "".join("\t".join(case) + "\n" for case in cases).encode("ascii")
    path = root / FIXTURE
    if write:
        path.write_bytes(data)
    if path.read_bytes() != data:
        raise ArithmeticError(
            "graded core fixture differs from independent coordinates"
        )
    for identifier, *_ in cases:
        print(f"REFERENCE_CASE {identifier}: PASS")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    run(write=parser.parse_args().write)
