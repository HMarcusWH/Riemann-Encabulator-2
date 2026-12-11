"""Replay a discovered spectral core with an independent, caller-owned goal."""

import argparse
import hashlib
import json
import subprocess
from fractions import Fraction
from pathlib import Path


def canonical(value):
    return (json.dumps(value, indent=2, sort_keys=True) + "\n").encode()


def invoke(command):
    return subprocess.run(command, capture_output=True, check=True, timeout=30).stdout


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("companion", type=Path)
    parser.add_argument("verifier", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    runtime = args.baseline.resolve() / "companions/proof-runtime"
    solver = args.companion.resolve() / "spectral.mjs"
    problem_path = args.companion.resolve() / "examples/spectral.json"
    binary = args.verifier.resolve()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)

    problem = json.loads(problem_path.read_bytes())
    goal = {
        "type": "matrixLowerBound",
        "matrix": problem["matrix"],
        "lowerBound": str(-Fraction(problem["epsilon"])),
    }
    report = json.loads(invoke([
        "node", solver, problem_path, "--runtime", runtime,
        "--mode", "p22c",
    ]))
    proof_text = report["routes"]["p22c"]["proof"]
    goal_path = output / "goal.json"
    wrong_goal_path = output / "different-goal.json"
    proof_path = output / "proof.json"
    policy_path = output / "policy.json"
    goal_path.write_bytes(canonical(goal))
    wrong_goal_path.write_bytes(canonical({**goal, "lowerBound": "0"}))
    proof_path.write_bytes(proof_text.encode())
    policy_path.write_bytes(invoke([binary, "policy"]))

    raw_receipt = invoke([binary, "verify", proof_path, goal_path, policy_path])
    receipt = json.loads(raw_receipt)
    if receipt["status"] != "established" or receipt["statement"] != goal:
        raise ValueError("Native replay did not establish the supplied spectral goal")
    if receipt["goalSha256"] != hashlib.sha256(goal_path.read_bytes()).hexdigest():
        raise ValueError("Native replay failed exact goal binding")
    (output / "receipt.json").write_bytes(raw_receipt)
    refusal = subprocess.run(
        [binary, "verify", proof_path, wrong_goal_path, policy_path],
        capture_output=True,
        timeout=30,
    )
    if refusal.returncode != 1 or json.loads(refusal.stdout)["status"] != "rejected":
        raise ValueError("Native replay accepted a different bound")
    (output / "different-goal-refusal.json").write_bytes(refusal.stdout)
    print("Native replay established the original spectral goal and rejected an alternate goal.")


if __name__ == "__main__":
    main()
