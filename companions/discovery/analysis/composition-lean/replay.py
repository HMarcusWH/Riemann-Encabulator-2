"""Build the frozen Lean statements and replay the proof in a separate process."""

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
TARGETS = "6fc37d61cbe998481d4366c2781c5ea5515a8f6c007047b966728a4e5ff8d2ed"
DECLARATIONS = (
    "noCycles",
    "inheritsTransitiveAssumptions",
    "conditionalSound",
    "closedSound",
)
PHASES = {
    "targets": ["-DwarningAsError=true", "Targets.lean"],
    "compile": ["-DwarningAsError=true", "-o", "Proof.olean", "Proof.lean"],
    "recheck": ["--verbose", "Proof"],
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(data):
    return sha256(data).hexdigest()


def sources():
    targets = (ROOT / "Targets.lean").read_bytes()
    require(digest(targets) == TARGETS == (ROOT / "Targets.sha256").read_text().strip(),
            "Formal statements differ from their commitment")
    proof = targets.rstrip() + b"\n\n" + (ROOT / "Proofs.txt").read_bytes()
    require(not re.search(rb"\b(?:sorry|admit|axiom|unsafe|native_decide|implemented_by)\b", proof),
            "Unchecked proof construct")
    require(re.findall(rb"^(?:public )?import (.*)$", proof, re.M) == [b"Init"],
            "Unexpected import")
    require(json.loads((ROOT / "dependencies.json").read_bytes()) ==
            {"lean": REVISION, "imports": ["Init"], "packages": []},
            "Unexpected proof dependency lock")
    return targets, proof


def audit_logs(logs):
    expected = [
        f"'EncabulatorComposition.{name}' does not depend on any axioms"
        for name in DECLARATIONS
    ]
    require(logs["targets"] == "", "Frozen target elaboration emitted diagnostics")
    require(logs["compile"].splitlines() == expected, "Unexpected axiom output")
    require("replaying Proof" in logs["recheck"], "Kernel replay marker missing")


def audit(receipts):
    targets, proof = sources()
    report = json.loads((receipts / "runs.json").read_bytes())
    require(REVISION in report["lean"], "Wrong Lean revision")
    require(report["targets_sha256"] == digest(targets), "Wrong statements in receipt")
    require(report["proof_sha256"] == digest(proof), "Wrong proof in receipt")
    require(report["dependencies_sha256"] == digest((ROOT / "dependencies.json").read_bytes()),
            "Wrong dependency lock in receipt")
    require(report["replay_sha256"] == digest(Path(__file__).read_bytes()),
            "Wrong replay driver in receipt")
    require([entry["name"] for entry in report["phases"]] == list(PHASES),
            "Replay order differs")
    logs = {}
    for entry in report["phases"]:
        name = entry["name"]
        data = (receipts / (name + ".log")).read_bytes()
        require(entry["sha256"] == digest(data), f"Invalid {name} log")
        require(entry["exit"] == 0 and entry["wall_ns"] > 0, f"Failed {name} phase")
        require(entry["flags"] == PHASES[name], f"Wrong {name} command")
        logs[name] = data.decode("utf-8")
    audit_logs(logs)
    print(f"Audited {len(DECLARATIONS)} exact axiom-free composition theorems.")


def execute(lean, receipts):
    lean = lean.resolve()
    checker = lean.with_name("leanchecker" + lean.suffix)
    env = dict(os.environ)
    env.pop("LEAN_SYSROOT", None)
    env.pop("LEAN_SRC_PATH", None)
    version = subprocess.check_output([lean, "--version"], env=env, encoding="utf-8").strip()
    require(REVISION in version and checker.is_file(), "Expected the pinned Lean and leanchecker")
    targets, proof = sources()
    report = {
        "utc": datetime.now(timezone.utc).isoformat(),
        "lean": version,
        "targets_sha256": digest(targets),
        "proof_sha256": digest(proof),
        "dependencies_sha256": digest((ROOT / "dependencies.json").read_bytes()),
        "replay_sha256": digest(Path(__file__).read_bytes()),
        "phases": [],
    }
    receipts.mkdir(parents=True, exist_ok=False)
    with TemporaryDirectory(prefix="encabulator-composition-") as directory:
        workspace = Path(directory)
        env["LEAN_PATH"] = str(workspace)
        (workspace / "Targets.lean").write_bytes(targets)
        (workspace / "Proof.lean").write_bytes(proof)
        for name, flags in PHASES.items():
            executable = checker if name == "recheck" else lean
            start = perf_counter_ns()
            result = subprocess.run(
                [executable, *flags], cwd=workspace, env=env, timeout=60, capture_output=True,
            )
            elapsed = perf_counter_ns() - start
            output = (result.stdout + result.stderr).decode("utf-8").replace("\r\n", "\n")
            for path, replacement in ((workspace, "[scratch]"), (lean.parent, "[tools]")):
                output = output.replace(str(path), replacement).replace(path.as_posix(), replacement)
            data = output.encode("utf-8")
            (receipts / (name + ".log")).write_bytes(data)
            report["phases"].append({"name": name, "flags": flags, "exit": result.returncode,
                                     "wall_ns": elapsed, "sha256": digest(data)})
            (receipts / "runs.json").write_bytes((json.dumps(report, indent=2) + "\n").encode())
            if output:
                print(output, end="")
            require(result.returncode == 0, f"{name} failed")
    audit(receipts)


def main():
    parser = ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    check = modes.add_parser("audit")
    check.add_argument("receipts", nargs="?", type=Path, default=ROOT / "verified")
    run = modes.add_parser("run")
    run.add_argument("lean", type=Path)
    run.add_argument("receipts", type=Path)
    args = parser.parse_args()
    if args.mode == "audit":
        audit(args.receipts)
    else:
        execute(args.lean, args.receipts)


if __name__ == "__main__":
    main()
