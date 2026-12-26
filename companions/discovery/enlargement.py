"""R2 cold native runner. Propose on finite operands and replay every prefix independently."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "verification"))
from check_enlargement import check_sequence, stage_data  # noqa: E402


def run(goal, binary, budget, timeout=60):
    certificates = []
    report = None
    if not 1 <= len(goal["stages"]) <= 256:
        raise ValueError("expected 1..256 stages")
    for i, stage in enumerate(goal["stages"]):
        try:
            if budget <= 0:
                raise ValueError("work exhausted")
            S, T = stage_data(stage)
            with tempfile.TemporaryDirectory() as d:
                paths = [Path(d) / name for name in ("S", "T", "proof")]
                paths[0].write_bytes(S.canonical())
                paths[1].write_bytes(T.canonical())
                task = subprocess.run([binary, "reduce", *paths[:2], "--budget", str(budget),
                                       "--out", paths[2]], capture_output=True, timeout=timeout, check=True)
                work = json.loads(task.stdout)["work"]
                if type(work) is not int or not 0 <= work <= budget:
                    raise ValueError("invalid native cost")
                budget -= work
                candidate = json.loads(paths[2].read_bytes())
            prefix = dict(goal, stages=goal["stages"][:i+1], transitions=goal["transitions"][:i])
            report = check_sequence(prefix, {"certificates": certificates + [candidate]})
            certificates.append(candidate)
            if goal["stop_on_success"] and report["stages"][-1]["residual_dimension"] == 0:
                break
        except (ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError) as error:
            return dict(completed=report, aborted=i, error=str(error), certificates=certificates)
    report = check_sequence(goal, {"certificates": certificates})
    return dict(completed=report, aborted=None, remaining_work=budget, certificates=certificates)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("goal", type=Path)
    parser.add_argument("--binary", default="encabulator-linear")
    parser.add_argument("--budget", type=int, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    result = run(json.loads(args.goal.read_bytes()), args.binary, args.budget)
    with args.out.open("x") as f:
        json.dump({"certificates": result.pop("certificates")}, f)
    print(json.dumps(result))
    sys.exit(0 if result["aborted"] is None else 1)
