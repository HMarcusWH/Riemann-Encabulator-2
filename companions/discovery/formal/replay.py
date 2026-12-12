"""Rebuild and audit the discovery theorems against a prebuilt Mathlib."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
from datetime import datetime, timezone
from time import perf_counter_ns

ROOT = Path(__file__).resolve().parent
THEOREMS = (
    "fibre_criterion", "word_sound", "compose_sound",
    "minimal_reduction", "evidence_sound", "inconsistency_sound",
)
AXIOMS = {"propext", "Classical.choice", "Quot.sound"}
TARGET = "a505c3ba59e32d619d19d6a1a140e3ea2f3747cd12f3c0e621f4df8deb3eefc7"


def digest(contents):
    return hashlib.sha256(contents).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lean", type=Path, help="compiler path inside the toolchain")
    parser.add_argument("packages", type=Path, help="prebuilt Lake package directory")
    parser.add_argument("out", type=Path, help="new directory for replay receipts")
    args = parser.parse_args()
    lean = args.lean.resolve()
    checker = lean.with_name("leanchecker" + lean.suffix)
    packages = args.packages.resolve()
    out = args.out.resolve()
    version = subprocess.check_output([lean, "--version"], text=True).strip()
    if "commit d8b18978322de05a8f3dba51ef03cf5461676c17" not in version:
        raise ValueError(f"Unexpected Lean version: {version}")
    dependencies = json.loads((ROOT / "dependencies.json").read_text(encoding="utf-8"))
    for package in dependencies:
        revision = subprocess.check_output(
            ["git", "-C", packages / package["name"], "rev-parse", "HEAD"], text=True
        ).strip()
        if revision != package["revision"]:
            raise ValueError(f"Unexpected {package['name']} revision: {revision}")
    deps = sorted(packages.glob("*/.lake/build/lib/lean"))
    if not any((p / "Mathlib" / "LinearAlgebra" / "Isomorphisms.olean").is_file() for p in deps):
        raise ValueError("A prebuilt Mathlib is required")
    target = (ROOT / "Targets.lean").read_bytes()
    if digest(target) != TARGET or (ROOT / "Targets.sha256").read_text().strip() != TARGET:
        raise ValueError("Target declarations changed")
    source = target.rstrip() + b"\n\n" + (ROOT / "Proofs.txt").read_bytes()
    if re.search(rb"\b(?:sorry|admit|axiom|unsafe|native_decide|implemented_by)\b", source):
        raise ValueError("Found prohibited declaration or tactic")
    out.mkdir(parents=True, exist_ok=False)
    (out / "Proof.lean").write_bytes(source)
    receipt = {
        "utc": datetime.now(timezone.utc).isoformat(),
        "toolchain": version,
        "target_sha256": TARGET,
        "dependencies_sha256": digest((ROOT / "dependencies.json").read_bytes()),
        "source_sha256": digest(source),
        "replay_sha256": digest(Path(__file__).read_bytes()),
        "stages": [],
    }
    with tempfile.TemporaryDirectory() as temp_dir:
        temp = Path(temp_dir)
        (temp / "Proof.lean").write_bytes(source)
        env = dict(os.environ, LEAN_PATH=os.pathsep.join(map(str, [temp, *deps])))
        for stage, runner, flags in (
            ("compile", lean, ["-j2", "-DwarningAsError=true", "-o", "Proof.olean", "Proof.lean"]),
            ("recheck", checker, ["--verbose", "Proof"]),
        ):
            start = perf_counter_ns()
            try:
                proc = subprocess.run(
                    [runner, *flags], capture_output=True, timeout=180, cwd=temp, env=env
                )
                raw, status = proc.stdout + proc.stderr, proc.returncode
            except subprocess.TimeoutExpired as failure:
                raw = (failure.stdout or b"") + (failure.stderr or b"")
                status = "timeout"
            elapsed = perf_counter_ns() - start
            log = raw.decode("utf-8", "replace")
            for path, replacement in ((temp, "[scratch]"), (packages, "[packages]"), (lean.parent, "[tools]")):
                log = log.replace(str(path), replacement)
            (out / f"{stage}.log").write_text(log, encoding="utf-8", newline="\n")
            run = {"stage": stage, "args": flags, "exit": status, "wall_ns": elapsed,
                   "log_sha256": digest((out / f"{stage}.log").read_bytes())}
            receipt["stages"].append(run)
            (out / "runs.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
            print(log)
            if status != 0:
                raise SystemExit(1)
            if stage == "compile":
                for name in THEOREMS:
                    pattern = rf"'EncabulatorDiscovery\.{name}' depends on axioms: \[([^]]*)\]"
                    match = re.search(pattern, log)
                    if not match or not set(filter(None, match[1].split(", "))) <= AXIOMS:
                        raise ValueError(f"Unexpected axiom output for {name}")
            elif "replaying Proof" not in log:
                raise ValueError("Replay marker absent")


if __name__ == "__main__":
    main()
