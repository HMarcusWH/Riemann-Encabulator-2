#!/usr/bin/env python3
"""Cross-check the P17a/G01 prototype against unbounded rational arithmetic."""

from argparse import ArgumentParser
from fractions import Fraction
from hashlib import sha256
from itertools import combinations, product
from pathlib import Path
from subprocess import PIPE, run
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parents[2]
TOOLCHAIN = "+1.85.1"


def dot(left, right):
    return sum((x * y for x, y in zip(left, right, strict=True)), Fraction(0))


def quadratic(matrix, vector):
    return dot(vector, [dot(row, vector) for row in matrix])


def inertia(matrix):
    """Count signs by rational congruence and Schur elimination."""
    positive = negative = 0
    working = [list(row) for row in matrix]
    while working:
        size = len(working)
        pivot = next((i for i in range(size) if working[i][i]), None)
        if pivot is None:
            pair = next(
                ((i, j) for i, j in combinations(range(size), 2) if working[i][j]),
                None,
            )
            if pair is None:
                return positive, negative, size

            # Replace the first basis vector of the pair by the sum of the pair.
            pivot, partner = pair
            working[pivot][pivot] = 2 * working[pivot][partner]
            for j in range(size):
                if j != pivot:
                    working[pivot][j] += working[partner][j]
                    working[j][pivot] = working[pivot][j]

        diagonal = working[pivot][pivot]
        positive += diagonal > 0
        negative += diagonal < 0
        rest = [i for i in range(size) if i != pivot]
        working = [
            [
                working[i][j] - working[i][pivot] * working[pivot][j] / diagonal
                for j in rest
            ]
            for i in rest
        ]
    return positive, negative, 0


def rational_field(value):
    return f"{value.numerator}/{value.denominator}"


def vector_field(values):
    return ",".join(map(rational_field, values)) or "-"


def bool_field(value):
    return "true" if value else "false"


def case(name, x, y, c, v, background=None):
    matrix = None if background is None else tuple(tuple(map(Fraction, row)) for row in background)
    return (name, tuple(map(Fraction, x)), tuple(map(Fraction, y)), Fraction(c), tuple(map(Fraction, v)), matrix)


def corpus():
    for size in range(4):
        vectors = list(product(map(Fraction, (-1, 0, "2/3")), repeat=size))
        for trial, (x, y, c) in enumerate(product(vectors, vectors, (-2, 0, "3/2"))):
            arbitrary = tuple(a - b for a, b in zip(reversed(x), y, strict=True))
            yield case(f"grid-{size}-{trial}", x, y, c, arbitrary)

    yield case("frac", ("1/2", "1/3"), ("1/3", "1/2"), "3/2", (1, -2))
    yield case("near-collinear", (1, 1), (1, "1001/1000"), 1, (-2, 3))
    yield case("zero-first-vector", (0, 0), (0, 1), 1, (0, 1))
    yield case("opposite-vectors", (2, -1), (-4, 2), 1, (1, 1))
    yield case(
        "wide-transverse-small-weight", (1, 0), (0, 10_000_000), "1/1000000000000000000",
        (0, 10_000_000),
    )

    backgrounds = (
        ("identity", ((1, 0), (0, 1))),
        ("margin-boundary", ((4, 0), (0, 0))),
        ("zero-energy", ((0, 0), (0, 4))),
        ("masked", ((5, 0), (0, 5))),
        ("negative", ((-5, 0), (0, -5))),
        ("off-diagonal", ((0, 2), (2, 0))),
    )
    for name, background in backgrounds:
        yield case(f"background-{name}", (1, 0), (1, 2), 1, (2, -1), background)
    yield case(
        "fractional-background", ("1/2", "1/3"), ("1/3", "1/2"), "3/2", (2, -1),
        (("1/8", "-1/9"), ("-1/9", "2/7")),
    )


def request(sample):
    name, x, y, c, v, background = sample
    entries = () if background is None else (value for row in background for value in row)
    return "\t".join(
        (name, vector_field(x), vector_field(y), rational_field(c), vector_field(v),
         vector_field(entries))
    )


def reference(sample):
    name, x, y, c, v, background = sample
    n = len(x)
    a, b, g = dot(x, x), dot(y, y), dot(x, y)
    delta = sum(((x[i] * y[j] - x[j] * y[i]) ** 2 for i, j in combinations(range(n), 2)),
                Fraction(0))
    if delta != a * b - g * g:
        raise RuntimeError(f"Gram determinant identity failed for {name}")

    witness = tuple(a * yi - g * xi for xi, yi in zip(x, y, strict=True))
    block = [[c * (x[i] * x[j] - y[i] * y[j]) for j in range(n)] for i in range(n)]
    energy_w = quadratic(block, witness)
    energy_v = quadratic(block, v)
    if dot(x, witness) != 0 or dot(y, witness) != delta or energy_w != -c * delta * delta:
        raise RuntimeError(f"Witness identity failed for {name}")
    strict = energy_w < 0
    if strict != (c > 0 and delta > 0):
        raise RuntimeError(f"Strict branch identity failed for {name}")

    fields = [name, vector_field(witness)]
    fields.extend(map(rational_field, (a, b, g, delta, energy_w, energy_v)))
    fields.append(bool_field(strict))
    if strict:
        positive = tuple(b * xi - g * yi for xi, yi in zip(x, y, strict=True))
        norm = dot(witness, witness)
        margin = -energy_w / norm
        signs = inertia(block)
        if quadratic(block, positive) != c * delta * delta:
            raise RuntimeError(f"Complementary direction failed for {name}")
        if norm != a * delta or margin != c * delta / a or signs != (1, 1, n - 2):
            raise RuntimeError(f"Margin/inertia identity failed for {name}")
        cross_energy = dot(positive, [dot(row, witness) for row in block])
        if (dot(x, positive) != delta or dot(y, positive) != 0
                or quadratic(block, positive) != -energy_w or cross_energy != 0):
            raise RuntimeError(f"Positive/cross direction identity failed for {name}")
        fields.extend((vector_field(positive), rational_field(norm), rational_field(margin),
                       ",".join(map(str, signs))))
    else:
        fields.extend(("-",) * 4)

    if background is None:
        fields.extend(("-",) * 4)
    else:
        if not strict:
            raise RuntimeError(f"Background supplied outside the G01 domain for {name}")
        fro_sq = sum((value * value for row in background for value in row), Fraction(0))
        background_energy = quadratic(background, witness)
        target = [[value + perturbation for value, perturbation in zip(row, shift, strict=True)]
                  for row, shift in zip(block, background, strict=True)]
        target_energy = quadratic(target, witness)
        fro_negative = fro_sq < margin ** 2
        if target_energy != energy_w + background_energy or (fro_negative and target_energy >= 0):
            raise RuntimeError(f"Background containment failed for {name}")
        fields.extend(map(rational_field, (fro_sq, background_energy, target_energy)))
        fields.append(bool_field(fro_negative))
    return "\t".join(fields)


def check_rows(expected, actual, profile):
    actual_rows = actual.splitlines()
    for row, (wanted, got) in enumerate(zip(expected, actual_rows), start=1):
        if got != wanted:
            raise RuntimeError(f"{profile} row {row}\nexpected {wanted}\nactual   {got}")
    if len(expected) != len(actual_rows):
        raise RuntimeError(f"{profile} emitted {len(actual_rows)} of {len(expected)} expected rows")


def replay(profile, target, input_text, expected):
    cargo = ["cargo", TOOLCHAIN, "build", "--offline", "--locked", "--lib", "--target-dir",
             str(target)]
    rustc = ["rustc", TOOLCHAIN, "--edition=2021", "-Dwarnings"]
    if profile == "release":
        cargo.append("--release")
        rustc.extend(("-C", "opt-level=3"))
    run(cargo, cwd=ROOT, check=True)

    root = target / profile
    library = root / "libriemann_encabulator.rlib"
    gram_library = root / "libp17a_gram.rlib"
    rustc.extend(("-L", f"dependency={root / 'deps'}", "--extern",
                  f"riemann_encabulator={library}"))
    unit = root / "p17a-unit"
    driver = root / "p17a-driver"
    run([*rustc, "--test", "verification/p17a/gram.rs", "-o", str(unit)], cwd=ROOT, check=True)
    run([str(unit)], cwd=ROOT, check=True)
    run(
        [*rustc, "--crate-type", "rlib", "--crate-name", "p17a_gram",
         "verification/p17a/gram.rs", "-o", str(gram_library)],
        cwd=ROOT, check=True,
    )
    run(
        [*rustc, "-L", f"dependency={root}", "--extern", f"p17a_gram={gram_library}",
         "verification/p17a/driver.rs", "-o", str(driver)],
        cwd=ROOT, check=True,
    )
    result = run([str(driver)], input=input_text, text=True, stdout=PIPE, cwd=ROOT, check=True)
    check_rows(expected, result.stdout, profile)
    print(f"{profile}: {len(expected)} exact fixture rows agree")


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--oracle-only", action="store_true", help="skip compiling and running Rust")
    args = parser.parse_args()

    samples = list(corpus())
    expected = [reference(sample) for sample in samples]
    receipt = sha256(("\n".join(expected) + "\n").encode("ascii")).hexdigest()
    print(f"P17a/G01 Fraction oracle: {len(expected)} rows, SHA-256 {receipt}", flush=True)
    if args.oracle_only:
        return

    input_text = "\n".join(map(request, samples)) + "\n"
    with TemporaryDirectory(prefix="encabulator-p17a-") as temporary:
        for profile in ("debug", "release"):
            replay(profile, Path(temporary), input_text, expected)


if __name__ == "__main__":
    main()
