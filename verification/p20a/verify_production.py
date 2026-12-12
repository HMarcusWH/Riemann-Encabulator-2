#!/usr/bin/env python3
"""Check production determinant, nonsingularity and certified rank against Fraction."""

import argparse
from fractions import Fraction
from math import factorial, prod
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

if __package__:
    from .oracle import check_output, fixtures
else:
    from oracle import check_output, fixtures


ROOT = Path(__file__).resolve().parents[2]
PROBE = Path(__file__).resolve().with_name("production_probe.rs")


def hilbert_32():
    order = 32
    entries = ",".join(str(Fraction(1, row + col + 1))
                       for row in range(order) for col in range(order))
    determinant = Fraction(
        prod(factorial(k) ** 4 for k in range(order)),
        prod(factorial(k) for k in range(2 * order)),
    )
    if determinant.numerator != 1 or determinant.denominator.bit_length() != 1966:
        raise ValueError("unexpected Hilbert determinant width")
    return f"hilbert-32\t{order}\t{order}\t{entries}\n".encode("ascii"), determinant


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--release", action="store_true", help="build the public library and probe with optimization")
    args = parser.parse_args()
    profile = "release" if args.release else "debug"
    with TemporaryDirectory(prefix="encabulator-p20a-") as temporary:
        target = Path(os.environ.get("ENCABULATOR_PROBE_TARGET") or temporary).resolve()
        subprocess.run([
            "cargo", "+1.85.1", "build", "--offline", "--locked", "--lib", "--target-dir", str(target),
            *(["--release"] if args.release else []),
        ], cwd=ROOT, check=True)
        library = target / profile / "libriemann_encabulator.rlib"
        probe = Path(temporary) / "production-probe"
        subprocess.run([
            "rustc", "+1.85.1", "--edition=2021", "--extern", f"riemann_encabulator={library}",
            "-L", f"dependency={target / profile / 'deps'}", str(PROBE), "-o", str(probe),
            *(["-O"] if args.release else []),
        ], cwd=ROOT, check=True)
        requests, cases = fixtures()
        result = subprocess.run([probe], input=requests, stdout=subprocess.PIPE, check=True)
        check_output(result.stdout, cases)
        request, expected = hilbert_32()
        result = subprocess.run([probe], input=request, stdout=subprocess.PIPE, check=True)
        if result.stdout != f"hilbert-32\t{expected}\n".encode("ascii"):
            raise ValueError("production Hilbert-32 determinant differs from factorial identity")
    print(f"P20a production {profile}: {len(cases)} Fraction cases and Hilbert-32 verified")


if __name__ == "__main__":
    main()
