"""Compile and test the P17b prototype against an independent Fraction oracle."""

import argparse
from hashlib import sha256
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from oracle import fixtures


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
REQUEST_SHA256 = "437d9688c2089e5c9befb693fd441982f425052df6611f0529e2d839e98f0378"
RESPONSE_SHA256 = "3872d1ddc0a2e9b514d85f02860ddc148745aab910eb5a8181e79c52249bc86b"


def run(toolchain, profile, target, requests, expected):
    release = profile == "release"
    subprocess.run([
        "cargo", f"+{toolchain}", "build", "--offline", "--locked", "--lib",
        "--target-dir", str(target), *(["--release"] if release else []),
    ], check=True, cwd=ROOT)
    baseline = target / profile / "libriemann_encabulator.rlib"
    completion = target / f"libp17b_completion_{profile}.rlib"
    probe = target / f"p17b_probe_{profile}"
    unit_tests = target / f"p17b_probe_tests_{profile}"
    settings = [
        "rustc", f"+{toolchain}", "--edition=2021", "-D", "warnings", "-C",
        f"opt-level={3 if release else 0}", "--extern", f"riemann_encabulator={baseline}",
    ]
    subprocess.run([
        *settings, "--crate-name", "p17b_completion", "--crate-type", "rlib",
        str(HERE / "completion.rs"), "-o", str(completion),
    ], check=True, cwd=ROOT)
    probe_settings = [
        *settings, "--extern", f"p17b_completion={completion}", "-L", f"dependency={target}",
        "-L", f"dependency={target / profile}", str(HERE / "probe.rs"),
    ]
    subprocess.run([*probe_settings, "--test", "-o", str(unit_tests)], check=True, cwd=ROOT)
    subprocess.run([str(unit_tests)], check=True, cwd=ROOT)
    subprocess.run([*probe_settings, "-o", str(probe)], check=True, cwd=ROOT)
    actual = subprocess.run([str(probe)], input=requests, stdout=subprocess.PIPE, check=True, cwd=ROOT).stdout
    if actual != expected:
        for number, (observed, wanted) in enumerate(zip(actual.splitlines(), expected.splitlines()), 1):
            if observed != wanted:
                raise RuntimeError(f"{profile} oracle mismatch on row {number}: {observed!r} != {wanted!r}")
        raise RuntimeError(f"{profile} oracle output length or line endings differ")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--toolchain", choices=("1.85.0", "1.85.1"), default="1.85.1")
    args = cli.parse_args()
    requests, expected, count = fixtures()
    if sha256(requests).hexdigest() != REQUEST_SHA256 or sha256(expected).hexdigest() != RESPONSE_SHA256:
        raise RuntimeError("the independent P17b fixture stream changed")
    with TemporaryDirectory(prefix="encabulator-p17b-") as directory:
        for profile in ("debug", "release"):
            run(args.toolchain, profile, Path(directory), requests, expected)
    print(f"P17b passed {count} exact matrix/pivot cases in debug and release on Rust {args.toolchain}.")


if __name__ == "__main__":
    main()
