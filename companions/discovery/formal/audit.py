"""Verify the stored Lean source, commitments, and replay receipts offline."""
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parent
RECEIPT = ROOT / "attempt01"
TARGET = "a505c3ba59e32d619d19d6a1a140e3ea2f3747cd12f3c0e621f4df8deb3eefc7"
EXPECTED = {
    "fibre_criterion": ["propext", "Classical.choice", "Quot.sound"],
    "word_sound": ["propext", "Quot.sound"],
    "compose_sound": ["propext", "Quot.sound"],
    "minimal_reduction": ["propext", "Classical.choice", "Quot.sound"],
    "evidence_sound": ["propext", "Quot.sound"],
    "inconsistency_sound": ["propext", "Quot.sound"],
}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(condition, explanation):
    if not condition:
        raise ValueError(explanation)


def audit(receipt):
    metadata = json.loads((receipt / "runs.json").read_text(encoding="utf-8"))
    require("commit d8b18978322de05a8f3dba51ef03cf5461676c17" in metadata["toolchain"],
            "Compiler revision")
    target = ROOT / "Targets.lean"
    require(digest(target) == metadata["target_sha256"] == TARGET
            == (ROOT / "Targets.sha256").read_text().strip(), "Target commitment")
    source = target.read_bytes().rstrip() + b"\n\n" + (ROOT / "Proofs.txt").read_bytes()
    require(source == (receipt / "Proof.lean").read_bytes(), "Checked source")
    require(digest(receipt / "Proof.lean") == metadata["source_sha256"], "Source digest")
    require(digest(ROOT / "replay.py") == metadata["replay_sha256"], "Runner digest")
    require(digest(ROOT / "dependencies.json") == metadata["dependencies_sha256"],
            "Dependency manifest")
    require(not re.search(rb"\b(?:sorry|admit|axiom|unsafe|native_decide|implemented_by)\b", source),
            "Prohibited syntax in proof source")
    stages = {"compile": ["-j2", "-DwarningAsError=true", "-o", "Proof.olean", "Proof.lean"],
              "recheck": ["--verbose", "Proof"]}
    require([run["stage"] for run in metadata["stages"]] == list(stages), "Replay order")
    for run in metadata["stages"]:
        stage = run["stage"]
        log_path = receipt / f"{stage}.log"
        require(run["exit"] == 0 and run["wall_ns"] > 0 and run["args"] == stages[stage],
                f"Run status for {stage}")
        require(digest(log_path) == run["log_sha256"], f"Log digest for {stage}")
        log = log_path.read_text(encoding="utf-8")
        if stage == "compile":
            expected = [
                f"'EncabulatorDiscovery.{name}' depends on axioms: [{', '.join(axioms)}]"
                for name, axioms in EXPECTED.items()
            ]
            require(log.splitlines() == expected, "Exact axiom closure")
        else:
            require("replaying Proof" in log, "Independent replay marker")
    print("Verified source commitments and receipts for six theorems. No fresh Lean execution.")


if __name__ == "__main__":
    audit(Path(sys.argv[1]) if len(sys.argv) > 1 else RECEIPT)
