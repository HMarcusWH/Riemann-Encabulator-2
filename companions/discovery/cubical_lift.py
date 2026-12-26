"""Generate cold R2 evidence and optionally a finite gap for a caller-owned B3 lift."""

import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "verification"))
sys.path.insert(0, str(ROOT / "companions/discovery"))
import check_cubical_lift as lift
import enlargement


def propose(goal, binary, budget, gap=False):
    seq, J = lift.operands(goal)
    result = enlargement.run(seq, binary, budget)
    if result["aborted"] is not None:
        raise ValueError(f"stage {result['aborted']} interrupted: {result['error']}")
    evidence = {"certificates": result["certificates"]}
    if gap:
        remaining = result["remaining_work"]
        if remaining <= 0:
            raise ValueError("no remaining gap budget")
        with tempfile.TemporaryDirectory() as work:
            j, s, out = (Path(work) / name for name in ("J", "S", "gap"))
            j.write_bytes(lift.matrix(J).canonical())
            s.write_bytes(lift.matrix(seq["stages"][-1]["S"]).canonical())
            task = subprocess.run([binary, "gap", j, s, "--budget", str(remaining), "--out", out],
                                  capture_output=True, timeout=60, check=True)
            work_used = json.loads(task.stdout)["work"]
            if type(work_used) is not int or not 0 <= work_used <= remaining:
                raise ValueError("unaccounted gap work")
            evidence["gap"] = lift.cube.strict_load(out.read_bytes())
    return evidence, lift.check_lift(goal, evidence)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("goal", type=Path)
    parser.add_argument("--binary", default="encabulator-linear")
    parser.add_argument("--budget", type=int, required=True)
    parser.add_argument("--gap", action="store_true")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.goal.stat().st_size > 64 << 20:
            raise ValueError("oversize goal")
        evidence, report = propose(lift.cube.strict_load(args.goal.read_bytes()), args.binary, args.budget, args.gap)
        data = lift.cube.canonical(evidence)
        if len(data) > 64 << 20:
            raise ValueError("oversize evidence")
        with args.out.open("xb") as stream:
            stream.write(data)
        print(json.dumps(report, sort_keys=True))
    except (ValueError, KeyError, TypeError, IndexError, OSError, subprocess.SubprocessError) as error:
        parser.error(str(error))
