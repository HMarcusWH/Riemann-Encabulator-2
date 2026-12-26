"""Fresh positive and negative U9c checks using a pinned Lean binary.

    python3 -IB verification/replay_induction_kernel.py --lean /absolute/path/to/lean
    # Optionally supply a second Lean build with --other-lean.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "companions" / "discovery"))
from induction import GOAL, SOURCE, STATEMENT, check_obligations, kernel, require  # noqa: E402


def reject(lean, source, expected, why):
    try:
        kernel(lean, source, expected)
    except ValueError as err:
        require(why in str(err), f"unexpected refusal: {err}")
        return
    raise ValueError(f"failed to reject {why}")


def run(lean, other):
    with tempfile.TemporaryDirectory() as work:
        out = Path(work) / "path"
        command = [sys.executable, "-IB", ROOT / "companions/discovery/induction.py",
                   "--out", out, "--lean", lean]
        receipt = json.loads(subprocess.check_output(command, cwd=ROOT, timeout=100))
        source = (out / "Path.lean").read_bytes()
        goal = json.loads((out / "goal.json").read_bytes())
        evidence = json.loads((out / "evidence.json").read_bytes())
        finite = check_obligations(GOAL, evidence)
        require(not finite["kernel_general_closed"], "finite seed promotion")
        require(source == SOURCE.encode() and goal == GOAL, "changed statement")
        require(hashlib.sha256(source).hexdigest() == receipt["source_sha256"], "changed Lean bytes")
        require(receipt["kernel_general_closed"] and not receipt["open"] and
                receipt["statement"] == STATEMENT, "no unconditional kernel result")
        reject(lean, SOURCE, STATEMENT.replace("pathDelta 0", "pathDelta 1"), "statement")
        reject(lean, SOURCE.replace("omega", "sorry"), STATEMENT, "source")
        if other is None:
            with patch("induction.subprocess.check_output", return_value="Lean (version 4.37.1)"):
                reject(lean, SOURCE, STATEMENT, "environment")
        else:
            reject(other, SOURCE, STATEMENT, "environment")
        # A real mutation must fail elaboration independently of the source guard.
        forged = Path(work) / "Forged.lean"
        forged.write_text(SOURCE.replace("pathDelta 0 i := pathAll", "pathDelta 1 i := pathAll"))
        bad = subprocess.run([lean, str(forged)], text=True, capture_output=True, timeout=60, cwd=work, env={})
        require(bad.returncode != 0 and "error:" in bad.stdout + bad.stderr, "changed target elaborated")
        return {"receipt": receipt, "wrong_environment": "binary" if other else "simulated",
                "wrong_goal_rejected": True, "placeholder_rejected": True,
                "changed_statement_rejected_by_lean": True}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lean", required=True, type=Path)
    parser.add_argument("--other-lean", type=Path)
    args = parser.parse_args()
    print(json.dumps(run(args.lean.resolve(), args.other_lean.resolve() if args.other_lean else None)))
