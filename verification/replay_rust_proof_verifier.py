"""Build and replay the proof verifier from checkout and its exact Cargo archive."""

import argparse
import json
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


def replay_guide(binary, output):
    """Run the operator's affine example with an independent goal and a wrong-value control."""
    runtime = ROOT / "companions/proof-runtime"
    examples = runtime / "examples"
    oracle = ROOT / "verification/check_proof_v1.py"
    output.mkdir(parents=True, exist_ok=False)
    proof = output / "proof.json"
    policy = output / "policy.json"
    goal = output / "goal.json"
    wrong_goal = output / "wrong-goal.json"
    expected = json.loads((examples / "affine-quadratic.goal.json").read_bytes())
    if expected["point"] != ["1", "2"] or expected["value"] != "-9/2":
        raise ValueError("the operator guide's expected minimum differs from its fixture")
    for path, target in [(goal, expected), (wrong_goal, {**expected, "value": "-4"})]:
        path.write_bytes((json.dumps(target, indent=2, sort_keys=True) + "\n").encode("utf-8"))
    policy.write_bytes(subprocess.check_output([binary, "policy"]))
    proof.write_bytes(subprocess.check_output([
        "node", runtime / "cli.mjs", "plan", "affine-quadratic", examples / "affine-quadratic.input.json",
    ]))
    inspection = subprocess.check_output([binary, "inspect", proof, policy])
    if json.loads(inspection)["status"] != "inspected":
        raise ValueError("guide proof inspection failed")
    (output / "inspection.json").write_bytes(inspection)
    receipt = subprocess.check_output([binary, "verify", proof, goal, policy])
    result = json.loads(receipt)
    if result["status"] != "established" or result["statement"] != expected:
        raise ValueError("guide proof did not establish the external affine goal")
    (output / "receipt.json").write_bytes(receipt)
    failed = subprocess.run([binary, "verify", proof, wrong_goal, policy], capture_output=True)
    if failed.returncode != 1 or json.loads(failed.stdout)["status"] != "rejected":
        raise ValueError("native verifier failed the guide's wrong-value control")
    (output / "rejection.json").write_bytes(failed.stdout)
    for name, flags in [("python-goal", []), ("python-optimized-goal", ["-O"])]:
        command = [sys.executable, "-B", *flags, oracle, proof]
        replayed = subprocess.check_output([*command, goal])
        if replayed != goal.read_bytes():
            raise ValueError("Fraction replay differs from the independent goal bytes")
        (output / f"{name}.json").write_bytes(replayed)
        failed = subprocess.run([*command, wrong_goal], capture_output=True)
        if failed.returncode != 1 or b"independently supplied goal differs" not in failed.stderr:
            raise ValueError("Fraction replay failed the guide's wrong-value control")
    print("Guide replay established (1, 2) with value -9/2 and rejected -4 in Rust and both Python modes.")


def cargo(manifest, target, verb, *options):
    subprocess.run(
        ["cargo", "+1.100.1", verb, "--manifest-path", str(manifest),
         "--offline", "--locked", *options],
        cwd=ROOT, env={**os.environ, "CARGO_TARGET_DIR": str(target)}, check=True,
    )


def replay(target, profile, source, delivery):
    executable = "encabulator-proof-verifier" + (".exe" if os.name == "nt" else "")
    binary = target / profile / executable
    env = os.environ.copy()
    if "ENCABULATOR_VERIFIER_EVIDENCE" in env:
        env["ENCABULATOR_VERIFIER_EVIDENCE"] = str(
            Path(env["ENCABULATOR_VERIFIER_EVIDENCE"]) / delivery
        )
    subprocess.run(["node", str(CLI), str(binary)], cwd=ROOT, env=env, check=True)
    frames = [sys.executable, "-IBS", ROOT / "verification/measurements/alpha13/frames.py", binary]
    if "ENCABULATOR_VERIFIER_EVIDENCE" in env:
        out = Path(env["ENCABULATOR_VERIFIER_EVIDENCE"])
        out.mkdir(exist_ok=True, parents=True)
        frames.extend(["--out", out / "mixed-frames.json"])
    subprocess.run(frames, cwd=ROOT, check=True)
    subprocess.run(
        [sys.executable, "-B", ROOT / "verification/test_check_conditional_proof.py",
         "--native", str(binary)], cwd=ROOT, check=True,
    )
    subprocess.run(
        [sys.executable, "-B", ROOT / "verification/check_linear_policy.py", str(binary)],
        cwd=ROOT, check=True,
    )
    subprocess.run(
        [sys.executable, "-B", str(PYTHON_SDK), str(binary), str(source)],
        cwd=ROOT, check=True,
    )
    if sys.platform == "linux" and profile == "release":
        comparison = ROOT / "verification/compare_proof_construction.mjs"
        result = subprocess.run(["node", str(comparison), str(binary)], cwd=ROOT,
                                capture_output=True, check=False)
        if result.returncode:
            sys.stderr.buffer.write(result.stderr)
            raise RuntimeError("portable proof construction comparison failed")
        if "ENCABULATOR_VERIFIER_EVIDENCE" in env:
            report = Path(env["ENCABULATOR_VERIFIER_EVIDENCE"]) / "construction-comparison.json"
            report.write_bytes(result.stdout)
        print("Completed the direct, manual, planner and provider comparison.")
    return binary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--guide-smoke", type=Path, metavar="BINARY",
                        help="run just the operator guide with the given native executable")
    parser.add_argument("--out", type=Path, help="fresh output directory for --guide-smoke")
    parser.add_argument("--wheelhouse", type=Path,
                        help="also build and test the isolated Python wheel using these prepared build tools")
    parser.add_argument("--checkout-target", type=Path,
                        help="reuse the checkout's Cargo debug target in this job")
    args = parser.parse_args()
    if args.guide_smoke or args.out:
        if not (args.guide_smoke and args.out) or args.wheelhouse or args.checkout_target:
            parser.error("--guide-smoke and --out are required together")
        replay_guide(args.guide_smoke.resolve(strict=True), args.out)
        return
    subprocess.run([sys.executable, "-B", str(PYTHON_SDK), "--unit"], cwd=ROOT, check=True)
    package = tomllib.loads(MANIFEST.read_text(encoding="utf-8"))["package"]
    member = f'{package["name"]}-{package["version"]}'
    with tempfile.TemporaryDirectory(prefix="encab-proof-package-") as temporary:
        work = Path(temporary)
        checkout_target = args.checkout_target.resolve() if args.checkout_target else work / "checkout"
        cargo(MANIFEST, checkout_target, "build")
        replay(checkout_target, "debug", MANIFEST.parent, "checkout")
        archive_target = work / "package-build"
        cargo(MANIFEST, archive_target, "package", "--no-verify")
        with tarfile.open(archive_target / "package" / f"{member}.crate", "r:gz") as archive:
            archive.extractall(work / "unpacked", filter="data")
        staged = work / "unpacked" / member / "Cargo.toml"
        staged_lock = staged.parent / "Cargo.lock"
        if staged_lock.read_bytes() != MANIFEST.with_name("Cargo.lock").read_bytes():
            raise ValueError("staged proof-verifier lockfile differs from the checked-out lockfile")
        staged_target = work / "staged"
        cargo(staged, staged_target, "build", "--release")
        binary = replay(staged_target, "release", staged.parent, "staged")
        replay_guide(binary, work / "guide")
        if args.wheelhouse:
            evidence = Path(os.environ.get("ENCABULATOR_VERIFIER_EVIDENCE", work))
            minimum = os.environ.get("ENCABULATOR_SDK_MINIMUM_PYTHON")
            subprocess.run([sys.executable, "-I", "-B", ROOT / "verification/replay_python_wheel.py", "replay",
                            "--wheelhouse", args.wheelhouse.resolve(), "--binary", binary,
                            "--verifier-source", staged.parent, "--out", evidence.resolve() / "python-sdk",
                            *(["--minimum-python", minimum] if minimum else [])],
                           cwd=ROOT, check=True)


if __name__ == "__main__":
    main()
