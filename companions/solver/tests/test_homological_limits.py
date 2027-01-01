"""Hard input caps, resumable work stops and free summands on the solver CLI."""

from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "verification"))
import check_solver_homological as reviewer


def homology(n):
    return dict(format="encabulator/solver-goal-v1", kind="chain.homology", ring="Z",
                method="based_homology", complex=dict(grading="chain", degrees=[0] * n,
                                                      d=[["0"] * n for _ in range(n)]))


def presentation(n, m):
    return dict(format="encabulator/solver-goal-v1", kind="k.presentation", ring="Z",
                method="grothendieck_smith", generators=[f"g{i}" for i in range(n)],
                relations=[["0"] * n for _ in range(m)])


def run(cli):
    def solve(goal, *, reject=False, work=1_000_000):
        scope = "finite_complex" if goal["kind"] == "chain.homology" else "finite_presentation"
        request = dict(goal=goal, mode="auto",
                       objective=dict(scope=scope, conclusion={"type": goal["method"]},
                                      allowed_assumptions=[]),
                       limits=dict(construct_work=work, replay_work=1_000_000,
                                   max_bits=1024, max_attempts=1))
        with tempfile.TemporaryDirectory() as tmp:
            path, case = Path(tmp) / "request.json", Path(tmp) / "case"
            path.write_text(json.dumps(request))
            p = subprocess.run([cli, "solve", "--request", path, "--out", case],
                               capture_output=True, timeout=30)
            if reject:
                assert p.returncode == 2 and not p.stdout and not case.exists(), p
                return json.loads(p.stderr)
            assert p.returncode == 0, p.stderr
            receipt = json.loads(p.stdout)
            if work == 1:
                assert receipt["status"] == "open" and receipt["reason"] == "budget"
                assert (case / "checkpoint.json").is_file()
                return
            assert receipt["status"] == "checked" and receipt["objective_met"]
            checked = subprocess.check_output([cli, "check", "--case", case, "--expect", path])
            assert json.loads(checked)["verified"]
            answer = json.loads((case / "answer.json").read_bytes())["evidence"]["result"]
            reviewer.check(goal, answer)
            return answer

    assert solve(homology(24))["conclusion"]["groups"][0]["group"]["free"] == 24
    solve(homology(24), work=1)
    for n in (25, 35):
        error = solve(homology(n), reject=True)
        assert error["max_generators"] == 24 and "24" in error["error"]

    assert solve(presentation(32, 48))["conclusion"]["free"] == 32
    dense = presentation(33, 1)
    dense["relations"][0] = ["1"] * 33
    named = presentation(1, 0)
    del named["relations"]
    named.update(dimensions=[1], exact=[{}], isomorphisms=[{}] * 48)
    for goal in (presentation(3, 86), presentation(1, 49), presentation(129, 1), dense, named):
        error = solve(goal, reject=True)
        assert error["max_generators"] == 32 and error["max_relations"] == 48
        assert error["max_total_generators"] == 128 and error["error"] != "generator names"
    bad = presentation(2, 1)
    bad["generators"] = ["x", "x"]
    assert solve(bad, reject=True) == {"error": "generator names"}

    assert solve(presentation(128, 0))["conclusion"]["free"] == 128
    edge = presentation(128, 48)
    for j in range(32):
        edge["relations"][j][4 * j] = "1"
    assert solve(edge)["conclusion"]["free"] == 96
    sparse = presentation(51, 9)
    sparse["relations"][0][1] = "2"
    sparse["relations"][8][50] = "6"
    result = solve(sparse)
    assert result["proof"]["active_rows"] == [1, 50]
    assert result["conclusion"]["free"] == 49 and result["conclusion"]["torsion"] == ["2", "6"]
    for field in ("active_rows", "free", "source"):
        goal, altered = deepcopy(sparse), deepcopy(result)
        if field == "active_rows":
            altered["proof"]["active_rows"][0] = True
        elif field == "free":
            altered["conclusion"]["free"] = 0
        else:
            goal["relations"][0][0] = "1"
        try:
            reviewer.check(goal, altered)
        except ValueError:
            continue
        raise AssertionError(f"accepted altered {field}")
    print("PASS homological size limits, budget checkpoint and inactive free generators")


if __name__ == "__main__":
    run(Path(sys.argv[1]).resolve())
