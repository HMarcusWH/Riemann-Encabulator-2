"""Repeat the 16 additional seed runs and count distinct questions outside the fixed panel."""
from collections import Counter
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
GENERATOR = HERE.parents[2] / "companions/solver/tests/new_problem_campaign.py"
SEEDS = (0, 1, 4, 5, 6, 71, 127, 136, 341, 2027, 65535, 97415, 910043, 1827353, 812563929, 4294967295)


def run(solver):
    baseline = json.loads((HERE / "results/solver.json").read_bytes())
    original = {r["request_sha256"] for key in ("primary", "control") for r in baseline[key]["cases"]}
    verdicts, counts = {}, Counter()
    for seed in SEEDS:
        command = [sys.executable, "-IBS", GENERATOR, solver, "--samples", "1", "--seed", str(seed)]
        report = json.loads(subprocess.check_output(command))
        if report["totals"]["correct_decisions"] != 24 or report["diagnostics"]["cases"]:
            raise ValueError(f"Unresolved original question at seed {seed}")
        for row in report["cases"]:
            key = row["request_sha256"]
            result = row["kind"], row["status"], row["proof_sha256"]
            if key not in original and key not in verdicts:
                counts[result[:2]] += 1
            if verdicts.setdefault(key, result) != result:
                raise ValueError(f"Inconsistent replay across seeds at {key}")
    return dict(seeds=len(SEEDS), requests=24*len(SEEDS), distinct=len(verdicts),
                additional=sum(counts.values()), additional_by_kind={
                    kind: {status: counts[kind, status] for status in ("certified", "obstructed")}
                    for kind in sorted({kind for kind, _ in counts})})


if __name__ == "__main__":
    print(json.dumps(run(Path(sys.argv[1]).resolve(strict=True)), indent=2))
