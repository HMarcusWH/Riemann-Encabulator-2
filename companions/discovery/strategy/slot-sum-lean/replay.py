"""Audit the recorded composition theorems or replay them from source with the pinned kernel."""

from argparse import ArgumentParser
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from time import perf_counter_ns

ROOT = Path(__file__).resolve().parent
REVISION = "d8b18978322de05a8f3dba51ef03cf5461676c17"
TARGETS = "b75002ff8a8de8abb31a81d819c4b3df0db07e0de18a6a1483c5666c8169e711"
THEOREMS = (
    "slotSumSound", "mixFirstSound", "stateSumSound", "stateCheckSound",
    "denseSplitSound", "splitEnumerationSound",
)
CONTROLS = ("Trials.stateTrial", "Trials.denseTrial", "Trials.noncommutation")
PHASES = (
    ("targets", ["-j1", "--trust=0", "-DwarningAsError=true", "Targets.lean"], []),
    ("compile", ["-j1", "--trust=0", "-DwarningAsError=true", "-o", "Proof.olean", "Proof.lean"],
     [f"'EncabulatorSlotSum.{name}' does not depend on any axioms" for name in THEOREMS + CONTROLS]),
    ("recheck", ["--verbose", "Proof"], ["replaying Proof"]),
)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return sha256(data).hexdigest()


def sources():
    targets = (ROOT / "Targets.lean").read_bytes()
    require(digest(targets) == TARGETS == (ROOT / "Targets.sha256").read_text().strip(),
            "Changed slot theorem statement")
    lock = (ROOT / "dependencies.json").read_bytes()
    require(json.loads(lock) == {"lean": REVISION, "imports": ["Init"], "packages": []},
            "Unexpected Lean dependency")
    controls = (ROOT / "Controls.txt").read_bytes()
    proof = b"\n\n".join((targets.rstrip(), (ROOT / "Proofs.txt").read_bytes().rstrip(), controls))
    require(re.findall(rb"\bimport\s+([^\n]+)", proof) == [b"Init"], "Expected only Init")
    require(not re.search(rb"\b(?:sorry|admit|axiom|unsafe|native_decide|implemented_by)\b", proof),
            "Unchecked proof construct")
    hashes = dict(targets_sha256=TARGETS, proof_sha256=digest(proof),
                  controls_sha256=digest(controls), dependencies_sha256=digest(lock),
                  replay_sha256=digest(Path(__file__).read_bytes()))
    return targets, proof, hashes


def audit(receipts):
    _, _, hashes = sources()
    report = json.loads((receipts / "runs.json").read_bytes())
    require(REVISION in report["lean"], "Wrong Lean revision")
    require(all(report.get(k) == v for k, v in hashes.items()), "Receipt source mismatch")
    for entry, (name, flags, expected) in zip(report["phases"], PHASES, strict=True):
        data = (receipts / (name + ".log")).read_bytes()
        require(entry["name"] == name and entry["flags"] == flags, "Unexpected Lean command")
        require(entry["exit"] == 0 and entry["wall_ns"] > 0, f"Failed {name} phase")
        require(entry["sha256"] == digest(data) and data.decode().splitlines() == expected,
                f"Invalid {name} log")
    print(f"Audited {len(THEOREMS)} axiom-free ordered composition theorems and {len(CONTROLS)} controls.")


def execute(lean, receipts):
    lean = lean.resolve(strict=True)
    checker = lean.with_name("leanchecker" + lean.suffix)
    env = {k: v for k, v in os.environ.items() if k not in {"LEAN_PATH", "LEAN_SYSROOT", "LEAN_SRC_PATH"}}
    version = subprocess.check_output([lean, "--version"], env=env, encoding="utf-8").strip()
    require(REVISION in version and checker.is_file(), "Expected the pinned Lean and leanchecker")
    targets, proof, hashes = sources()
    report = dict(utc=datetime.now(timezone.utc).isoformat(), lean=version, phases=[], **hashes)
    receipts.mkdir(parents=True, exist_ok=False)
    with TemporaryDirectory(dir=receipts) as scratch:
        workspace = Path(scratch).resolve()
        env["LEAN_PATH"] = str(workspace)
        (workspace / "Targets.lean").write_bytes(targets)
        (workspace / "Proof.lean").write_bytes(proof)
        for name, flags, expected in PHASES:
            tool = checker if name == "recheck" else lean
            start = perf_counter_ns()
            run = subprocess.run([tool, *flags], cwd=workspace, env=env,
                                 capture_output=True, timeout=60)
            elapsed = perf_counter_ns() - start
            data = (run.stdout + run.stderr).replace(b"\r\n", b"\n")
            (receipts / (name + ".log")).write_bytes(data)
            report["phases"].append(dict(name=name, flags=flags, exit=run.returncode,
                                         wall_ns=elapsed, sha256=digest(data)))
            if data:
                print(data.decode(), end="")
            require(run.returncode == 0 and data.decode().splitlines() == expected, f"{name} failed")
    (receipts / "runs.json").write_bytes((json.dumps(report, indent=2) + "\n").encode())
    audit(receipts)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    modes.add_parser("audit").add_argument("receipts", nargs="?", type=Path, default=ROOT / "verified")
    run_parser = modes.add_parser("run")
    run_parser.add_argument("lean", type=Path)
    run_parser.add_argument("receipts", type=Path)
    args = parser.parse_args()
    if args.mode == "audit":
        audit(args.receipts)
    else:
        execute(args.lean, args.receipts)
