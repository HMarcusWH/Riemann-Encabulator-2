"""Six semantic controls per calculus operation using a real solver and external review."""
import argparse
from copy import deepcopy
import csv
from fractions import Fraction
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "verification"))
import check_solver as reviewer
from calculus_catalogue import FORMAT, LIMITS, QA, read


def invoke(exe, op, request, *, fail=False, out=None):
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "in.json"
        path.write_bytes(reviewer.raw(request))
        cmd = [exe, op, "--request", path]
        if out is not None:
            cmd.extend(["--out", out])
        p = subprocess.run(cmd, capture_output=True, timeout=300)
    if fail:
        assert p.returncode == 2, (cmd, p.stdout[:300], p.stderr[:300])
        return
    assert not p.returncode, (cmd, p.stdout[:300], p.stderr[:300])
    return json.loads(p.stdout)


def request(v, item):
    goal = dict(format=FORMAT, kind=v["kind"], op=v["op"], **item["input"])
    objective = dict(scope=v["scope"], allowed_assumptions=[], conclusion=item["want"])
    return dict(goal=goal, objective=objective, mode="direct", limits=dict(LIMITS, **item.get("limits", {})))


def refused(req, ev):
    try:
        reviewer.check(req["goal"], ev, max_work=req["limits"]["replay_work"])
    except ValueError:
        return
    raise AssertionError("altered calculus proof accepted")


def changed(want):
    if type(want) is bool:
        return not want
    if type(want) is int:
        return want + 1
    if type(want) is list:
        return [changed(want[0]), *want[1:]] if want else ["absent"]
    if type(want) is dict:
        return {k:changed(v) for k,v in want.items()}
    if type(want) is str:
        try:
            return str(Fraction(want)+1)
        except (ValueError, ZeroDivisionError):
            return "exact" if want != "exact" else "enclosed"
    return False


def exercise(exe, v, item):
    req = request(v, item)
    if v["id"] == "V05":
        assert req == read(QA/"scale.request.json")
    goal = req["goal"]
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)/"source"
        assert invoke(exe, "plan", req)["routes"][0]["route"] == v["route"]
        invoke(exe, "solve", req, out=path)
        result = read(path/"answer.json")
        assert result["status"] == "checked" and result["objective_met"] is True, (v, result)
        ev = result["evidence"]
        conclusion, cost = reviewer.check(goal, ev, max_work=req["limits"]["replay_work"])
        assert reviewer.raw(conclusion) == reviewer.raw(result["conclusion"])
        assert set(v["output_fields"].split(", ")) <= set(conclusion), v
        assert all(reviewer.raw(conclusion[k]) == reviewer.raw(x) for k,x in item["want"].items())
        assert invoke(exe, "solve", dict(req, mode="auto"))["evidence"] == ev
        wrong = deepcopy(req)
        wanted = wrong["objective"]["conclusion"]
        key = "cutoff" if "cutoff" in wanted else next(iter(wanted))
        wanted[key] = 17210 if key == "cutoff" else changed(wanted[key])
        negative = invoke(exe, "solve", wrong)
        assert negative["status"] == "checked" and not negative["objective_met"] and negative["evidence"] == ev
        for field in ("goal_sha256", "result"):
            bad = deepcopy(ev)
            if field == "result":
                del bad["result"]["proof"]["witness"]
            else:
                bad[field] = "0"*64
            refused(req, bad)
        bad = deepcopy(ev)
        bad["result"]["conclusion"][key] = wanted[key]
        refused(req, bad)
        invalid = dict(req, goal=dict(goal, **item["invalid"]))
        if boundary := item.get("boundary"):
            edge = invoke(exe, "solve", invalid)
            assert edge["status"]=="checked" and edge["conclusion"]["assessment"]==boundary
            assert not edge["objective_met"]
            reviewer.check(invalid["goal"],edge["evidence"],max_work=req["limits"]["replay_work"])
        else:
            invoke(exe, "solve", invalid, fail=True)
        for budget in (cost-1, cost, cost+1):
            bounded = invoke(exe, "solve", dict(req, limits=dict(req["limits"], replay_work=budget)))
            if budget < cost:
                assert bounded["status"] == "open" and bounded["reason"] == "budget"
                try:
                    reviewer.check(goal, ev, max_work=budget)
                except reviewer.ReplayLimit:
                    pass
                else:
                    raise AssertionError("replay work not enforced")
            else:
                assert bounded["objective_met"]
                reviewer.check(goal, ev, max_work=budget)
        moved = path.rename(Path(tmp)/"moved")
        node, = read(moved/"replay.json")["nodes"]
        assert node["goal"] == goal and node["objective"] == req["objective"]
        checked, _ = reviewer.check(node["goal"], node["evidence"], max_work=req["limits"]["replay_work"])
        assert reviewer.raw(checked) == reviewer.raw(conclusion)
        return dict(cases=[v["id"]+x for x in "ABCDEF"], work=cost, proof_bytes=len(reviewer.raw(ev)),
                    digest=reviewer.digest(ev))


def main():
    if not __debug__:
        raise RuntimeError("Enable assertions for qualification")
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("binary", type=Path)
    ap.add_argument("--only", nargs="+")
    ap.add_argument("--out", type=Path)
    args = ap.parse_args()
    examples = read(QA/"examples.json")
    with (QA/"variants.csv").open(encoding="utf-8", newline="") as stream:
        variants = list(csv.DictReader(stream))
    report = {}
    for v in variants:
        key = v["id"]
        if args.only and key not in args.only:
            continue
        report[key] = exercise(args.binary.resolve(), v, examples[key])
        print("PASS", key, v["target"] if "target" in v else v["kind"], v["op"], report[key]["work"], flush=True)
    assert set(report) == (set(args.only) if args.only else set(examples))
    if args.out:
        args.out.write_bytes(reviewer.raw(report)+b"\n")


if __name__ == "__main__":
    main()
