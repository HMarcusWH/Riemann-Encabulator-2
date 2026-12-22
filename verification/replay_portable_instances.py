"""Replay every portable positive case in two Python processes plus CLI controls."""

import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from hosted_lean_replay import CORE_IDS, ROOT, VERIFY


INSTANCE_IDS = CORE_IDS | {"signed-gram-checker"}
# Instances above 24 variables, replayed under their proof policy version 2.
WIDE = {"linear-inconsistency-wide": ROOT / "qa/integration/beilinson-soule/obstruction-d5/policy.json"}


def stage(fixtures, directory):
    if {entry.name for entry in fixtures.iterdir()} != INSTANCE_IDS | set(WIDE):
        raise ValueError("portable instance inventory differs from the kernel fixtures")
    goals = []
    for index, name in enumerate(sorted(INSTANCE_IDS)):
        for kind in ("proof", "goal"):
            data = (fixtures / name / (kind + ".json")).read_bytes()
            (directory / f"{index}.{kind}").write_bytes(data)
            if kind == "goal":
                goals.append(data)
    return goals


def check_results(rows, goals):
    if not isinstance(rows, list) or len(rows) != len(goals):
        raise ValueError("incomplete batch replay")
    for name, result, goal in zip(sorted(INSTANCE_IDS), rows, goals, strict=True):
        if not isinstance(result, str) or result.encode("utf-8") != goal:
            raise ValueError(f"portable replay failed or changed goal bytes for {name}")


def replay(fixtures):
    with tempfile.TemporaryDirectory() as work:
        goals = stage(fixtures, Path(work))
        for flags in ([], ["-O"]):
            raw = subprocess.check_output([sys.executable, "-B", *flags, VERIFY / "check_proof_v1_batch.py",
                                           work, str(len(goals))])
            check_results(json.loads(raw), goals)
    for name, policy in sorted(WIDE.items()):
        proof, goal = fixtures / name / "proof.json", fixtures / name / "goal.json"
        for flags in ([], ["-O"]):
            checked = subprocess.check_output([sys.executable, "-B", *flags, VERIFY / "check_proof_v1.py",
                                               proof, goal, "--linear-policy", policy])
            if checked != goal.read_bytes():
                raise ValueError(f"policy version 2 replay failed or changed goal bytes for {name}")
        refused = subprocess.run([sys.executable, "-B", VERIFY / "check_proof_v1.py", proof, goal],
                                 capture_output=True)
        if refused.returncode != 1 or refused.stdout:
            raise ValueError(f"{name} was accepted without its version 2 policy")
    cli = [sys.executable, "-B", VERIFY / "check_proof_v1.py", fixtures / "signed-gram/proof.json"]
    goal = fixtures / "signed-gram/goal.json"
    if subprocess.check_output([*cli, goal]) != goal.read_bytes():
        raise ValueError("CLI altered the signed Gram goal")
    bad = subprocess.run([*cli, fixtures / "shifted-factor/goal.json"], capture_output=True)
    if bad.returncode != 1 or bad.stdout or b"independently supplied goal differs" not in bad.stderr:
        raise ValueError("expected CLI rejection of a mismatched goal")
    print(f"Replayed {len(goals)} portable goals and {len(WIDE)} policy version 2 goal byte-for-byte "
          "in both modes and checked CLI controls.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixtures", type=Path)
    replay(parser.parse_args().fixtures)
