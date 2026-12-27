#!/usr/bin/env python3
"""Verify three production capacity paths and report separate host timings."""

import argparse
from hashlib import sha256
from itertools import combinations
from math import comb, prod
import os
from pathlib import Path
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory

from x14_reference import determinant

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "verification/p20a"))
from verify_production import hilbert_32  # noqa: E402

OPERATIONS = {
    "hilbert-32-native", "hilbert-32-wide", "dense-sylvester-producer",
    "dense-sylvester-checker", "cauchy-binet",
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def records(payload):
    result = {}
    for row in payload.decode("ascii").splitlines():
        name, *values = row.split("\t")
        require(name not in result, f"duplicate probe row {name}")
        result[name] = values
    return result


def signed_vandermonde():
    nodes = tuple(range(-4, 6))
    weights = (2, -3, 1, 4, 0, -2, 1, -1, 3, -4)
    columns = tuple(tuple(node ** degree for degree in range(5)) for node in nodes)
    gram = [[sum(weight * row[i] * row[j] for weight, row in zip(weights, columns))
             for j in range(5)] for i in range(5)]
    direct = determinant(gram)
    minors = sum(prod(weights[i] for i in subset)
                 * prod((nodes[j] - nodes[i]) ** 2 for i, j in combinations(subset, 2))
                 for subset in combinations(range(len(nodes)), 5))
    require(direct == minors, "independent Vandermonde and Gram oracles disagree")
    return direct


def verify_exact(stdout, hilbert):
    rows = records(stdout)
    require(set(rows) == {"layout", "hilbert-32", "dense-sylvester", "cauchy-binet"},
            "exact probe case inventory")
    index_bytes, rational_bytes, integer_bytes, wide_bytes = map(int, rows["layout"])
    require(index_bytes == struct.calcsize("P"), "probe and host pointer widths differ")
    require(rational_bytes == 32 and integer_bytes == 16 and wide_bytes >= 256,
            "unexpected scalar layout")
    expected_hilbert = (32 * 33, 32 * 33 * integer_bytes, 32 * 33 * wide_bytes,
                        "EliminationProduct", hilbert)
    require(rows["hilbert-32"] == list(map(str, expected_hilbert)),
            "Hilbert-32 determinant, checked failure or workspace mismatch")

    order = 4 * 4
    dense = order ** 2
    det = prod(right - left for left in range(0, 8, 2) for right in range(1, 8, 2))
    producer = (2 * dense + order) * rational_bytes + dense * integer_bytes + 2 * order * index_bytes
    checker = 2 * dense * rational_bytes
    expected_sylvester = (order, dense, order, dense, 2 * order, dense, order * (order + 1),
                          order, order, 0, det, producer, checker)
    require(rows["dense-sylvester"] == list(map(str, expected_sylvester)),
            "dense Sylvester determinant, rank certificate or workspace mismatch")

    minors = signed_vandermonde()
    cb_bytes = 25 * rational_bytes + 30 * integer_bytes + 5 * index_bytes
    expected_cb = (10, 5, comb(10, 5), 25, 30, 5, minors, minors, cb_bytes)
    require(rows["cauchy-binet"] == list(map(str, expected_cb)),
            "signed Cauchy–Binet value, subset count or workspace mismatch")

    digest = sha256(str(hilbert).encode("ascii")).hexdigest()
    print(f"H32 native capacity fails at EliminationProduct. The exact denominator has "
          f"{hilbert.denominator.bit_length()} bits. Fraction SHA-256 {digest}")
    print(f"H32 uses {32 * 33} caller entries in each profile, with {expected_hilbert[1]} native "
          f"bytes and {expected_hilbert[2]} bytes in the 2048-bit profile.")
    print(f"Sylvester has rank {order} and determinant {det}. Cap 15 rejects without workspace writes.")
    print(f"Sylvester uses {producer} producer bytes and {checker} independent checker bytes.")
    print(f"Cauchy–Binet gives {minors} on both sides over {comb(10, 5)} subsets using {cb_bytes} bytes. "
          "Cap 251 rejects without workspace writes.")


def parse_timings(stderr, trials):
    rows = records(stderr)
    require(set(rows) == OPERATIONS, "timing case inventory")
    results = {}
    for case, values in rows.items():
        require(trials > 0 and len(values) == trials and all(x.isdecimal() for x in values),
                f"timing report shape for {case}")
        samples = list(map(int, values))
        ordered = sorted(samples)
        results[case] = {"samples_ns": samples, "minimum_ns": ordered[0],
                         "middle_ns": ordered[trials // 2], "maximum_ns": ordered[-1]}
    return results


def measure(version, profile, trials):
    # A combined report uses the same checkout and active compiler as its core
    # batches. The standalone command still accepts explicit historical pins.
    toolchain = [] if version is None else [f"+{version}"]
    release = profile == "release"
    request, expected_hilbert = hilbert_32()
    with TemporaryDirectory(prefix="encabulator-p24-capacity-") as temporary:
        target = Path(os.environ.get("ENCABULATOR_PROBE_TARGET") or temporary).resolve()
        subprocess.run(["cargo", *toolchain, "build", "--offline", "--locked", "--lib",
                        "--target-dir", str(target), *(["--release"] if release else [])],
                       cwd=ROOT, check=True)
        output = target / profile
        probe = Path(temporary) / "p24-capacity"
        subprocess.run(["rustc", *toolchain, "--edition=2021", "-Dwarnings",
                        "--extern", f"riemann_encabulator={output / 'libriemann_encabulator.rlib'}",
                        "-L", f"dependency={output / 'deps'}",
                        str(ROOT / "verification/p24_capacity.rs"), "-o", str(probe),
                        *(["-O"] if release else [])], cwd=ROOT, check=True)
        result = subprocess.run([probe, str(trials)], input=request, capture_output=True)
        if result.returncode:
            raise RuntimeError(result.stderr.decode("utf-8", errors="replace"))
    compiler = subprocess.check_output(["rustc", *toolchain, "-vV"], cwd=ROOT, text=True).splitlines()
    host = next(line for line in compiler if line.startswith("host: "))
    print(f"{compiler[0]}, {host}, {profile} profile, {trials} trials")
    verify_exact(result.stdout, expected_hilbert)
    timings = parse_timings(result.stderr, trials)
    print("Informational host timings in ns (minimum, middle, maximum)")
    for case, row in timings.items():
        print(f"  {case:26s} {row['minimum_ns']:>12,d} {row['middle_ns']:>12,d} {row['maximum_ns']:>12,d}")
    return {"trials": trials, "profile": profile, "rustc": "\n".join(compiler),
            "operations": timings, "exact": records(result.stdout)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--toolchain", choices=("1.85.0", "1.85.1"), default="1.85.1")
    parser.add_argument("--profile", choices=("debug", "release"), default="release")
    parser.add_argument("--trials", type=int, default=3, help="timed invocations per operation")
    args = parser.parse_args()
    if args.trials <= 0:
        parser.error("--trials must be positive")
    measure(args.toolchain, args.profile, args.trials)


if __name__ == "__main__":
    main()
