"""Build and replay the proof verifier from checkout and its exact Cargo archive."""

import os
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import tomllib


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "companions/proof-verifier/Cargo.toml"
CLI = ROOT / "verification/check_rust_proof_verifier.mjs"
PYTHON_SDK = ROOT / "verification/check_python_proof_sdk.py"


def cargo(manifest, target, verb, *options):
    subprocess.run(
        ["cargo", "+1.85.1", verb, "--manifest-path", str(manifest),
         "--offline", "--locked", *options],
        cwd=ROOT, env={**os.environ, "CARGO_TARGET_DIR": str(target)}, check=True,
    )


def replay(target, profile, source):
    executable = "encabulator-proof-verifier" + (".exe" if os.name == "nt" else "")
    binary = target / profile / executable
    subprocess.run(["node", str(CLI), str(binary)], cwd=ROOT, check=True)
    subprocess.run(
        [sys.executable, "-B", str(PYTHON_SDK), str(binary), str(source)],
        cwd=ROOT, check=True,
    )


def main():
    subprocess.run([sys.executable, "-B", str(PYTHON_SDK), "--unit"], cwd=ROOT, check=True)
    package = tomllib.loads(MANIFEST.read_text(encoding="utf-8"))["package"]
    member = f'{package["name"]}-{package["version"]}'
    with tempfile.TemporaryDirectory(prefix="encab-proof-package-") as temporary:
        work = Path(temporary)
        checkout_target = work / "checkout"
        cargo(MANIFEST, checkout_target, "build")
        replay(checkout_target, "debug", MANIFEST.parent)
        cargo(MANIFEST, checkout_target, "package", "--no-verify")
        with tarfile.open(checkout_target / "package" / f"{member}.crate", "r:gz") as archive:
            archive.extractall(work / "unpacked", filter="data")
        staged = work / "unpacked" / member / "Cargo.toml"
        staged_lock = staged.parent / "Cargo.lock"
        if staged_lock.read_bytes() != MANIFEST.with_name("Cargo.lock").read_bytes():
            raise ValueError("staged proof-verifier lockfile differs from the checked-out lockfile")
        staged_target = work / "staged"
        cargo(staged, staged_target, "build", "--release")
        replay(staged_target, "release", staged.parent)


if __name__ == "__main__":
    main()
