"""Replay the rank-certificate prototype against independent exact fixtures."""

import argparse
from hashlib import sha256
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from oracle import check_output, fixtures


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
INPUT_SHA256 = "4824d254e67d2aff460fabfa0150490f47c67d3f8162d6338e32cd23cf2769de"
RESULT_SHA256 = "198949fc60c042d3eb9e4edf3152104561445db6c22adb4e3398d97ee82ac9e4"


def replay(toolchain, opt, target, settings, data, cases):
    build = [
        "rustc", f"+{toolchain}", "--edition=2021", "-D", "warnings", "-C", f"opt-level={opt}",
        "--cfg", "d1_rank_skeleton", *settings, str(HERE / "main.rs"),
    ]
    probe = target / "p20a-probe"
    tests = target / "p20a-tests"
    subprocess.run([*build, "--test", "-o", str(tests)], check=True, cwd=ROOT)
    subprocess.run([str(tests)], check=True, cwd=ROOT)
    subprocess.run([*build, "-o", str(probe)], check=True, cwd=ROOT)
    actual = subprocess.run([str(probe)], input=data, stdout=subprocess.PIPE, check=True, cwd=ROOT).stdout
    check_output(actual, cases)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--toolchain", choices=("1.85.0", "1.85.1"), default="1.85.1")
    parser.add_argument("--integer-bits", type=int, choices=(2048, 4096), default=4096)
    parser.add_argument("--u32-limbs", action="store_true")
    args = parser.parse_args()
    data, cases = fixtures()
    projection = "".join(
        f"{case.name}\t{case.rank}\t{case.determinant if case.determinant is not None else '-'}\n"
        for case in cases
    ).encode("ascii")
    if sha256(data).hexdigest() != INPUT_SHA256 or sha256(projection).hexdigest() != RESULT_SHA256:
        raise RuntimeError("P20a fixture identities changed")
    settings = []
    if args.integer_bits == 2048:
        settings.extend(("--cfg", "d1_compact"))
    if args.u32_limbs:
        settings.extend(("--cfg", "d1_u32_limbs"))
    with TemporaryDirectory(prefix="encabulator-p20a-") as work:
        for opt in (0, 3):
            replay(args.toolchain, opt, Path(work), settings, data, cases)
    print(f"P20a passed {len(cases)} exact determinant and rank-certificate cases on Rust {args.toolchain}, "
          f"{args.integer_bits}-bit integers and {32 if args.u32_limbs else 64}-bit limbs in both build profiles.")


if __name__ == "__main__":
    main()
