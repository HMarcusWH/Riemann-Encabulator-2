"""Six semantic controls per calculus operation using a real solver and external review."""
import argparse
from copy import deepcopy
import csv
from fractions import Fraction
import json
import os
import runpy
import shutil
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "verification"))
import check_solver as reviewer
from alpha13_acceptance import Journal, INSUFFICIENT, INDETERMINATE
inspect_outputs = runpy.run_path(str(Path(__file__).with_name("calculus_outputs.py")))["inspect"]
tamper = runpy.run_path(str(Path(__file__).with_name("calculus_mutations.py")))["tamper"]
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


def isolate(directory):
    root = Path(directory)
    verification = root/"verification"
    verification.mkdir()
    for file in (ROOT/"verification").glob("check_solver*.py"):
        shutil.copyfile(file,verification/file.name)
    target = root/"companions/solver/data"
    target.mkdir(parents=True)
    for name in ("catalogue.json","calculus.json"):
        shutil.copyfile(ROOT/"companions/solver/data"/name,target/name)
    script = root/"read_only.py"
    script.write_text("""
import json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent/"verification"))
import check_solver as checker
node, = json.loads(Path(sys.argv[1]).read_bytes())["nodes"]
c, work = checker.check(node["goal"],node["evidence"],max_work=int(sys.argv[2]))
print(checker.digest(c),checker.digest(node["evidence"]),work)
""", encoding="utf-8")
    return script


def reference(exe, key, req, c, evidence):
    from decimal import Decimal, localcontext

    def inside(pair,x):
        lo,hi = map(Fraction,pair)
        assert lo <= Fraction(x) <= hi, (key,pair,x)

    with localcontext() as ctx:
        ctx.prec = 70
        two = Decimal(2).ln()
        if key=="V01":
            for value,expected in (("1",0),("2",two)):
                other = dict(req,goal=dict(req["goal"],argument=value))
                reply = invoke(exe,"solve",other)
                check, _ = reviewer.check(other["goal"],reply["evidence"],max_work=req["limits"]["replay_work"])
                inside(check["enclosure"],expected)
                if value=="1":
                    assert check["enclosure"]==["0","0"]
            inside(c["enclosure"],2*two)
        if key=="V04":
            assert evidence["result"]["proof"]["witness"]["tie"] is True
        if key=="V05":
            assert c["dimension"]==34423
        if key=="V08" and req["goal"]["window"]["level"]==307:
            assert c["cell_counts"]["cells"]==1787533 and Fraction(c["positive"][1]) < Fraction(c["full"][0])
        if key=="V11":
            inside(c["moment"],two)
        if key=="V14":
            inside(c["upper"],4*two)
        if key=="V25":
            assert c["even"]["dimension"]==2 and c["odd"]["dimension"]==1
        if key=="V40":
            inside(c["sum"],Decimal(12).ln())


def exercise(exe, v, item, *, audit=None, script=None):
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
        inspect_outputs(conclusion)
        reference(exe,v["id"],req,conclusion,ev)
        if audit:
            audit.done("A","replay_and_match",req,ev,cost,objective_met=result["objective_met"],
                       conclusion_sha256=reviewer.digest(conclusion))
        wrong = deepcopy(req)
        wanted = wrong["objective"]["conclusion"]
        key = "cutoff" if "cutoff" in wanted else next(iter(wanted))
        wanted[key] = 17210 if key == "cutoff" else changed(wanted[key])
        negative = invoke(exe, "solve", wrong)
        assert negative["status"] == "checked" and not negative["objective_met"] and negative["evidence"] == ev
        if audit:
            audit.done("B","replay_objective_false",wrong,negative["evidence"],cost,objective_met=negative["objective_met"])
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
        bad = tamper(v["id"],ev)
        refused(req,bad)
        if audit:
            audit.done("C","reject_evidence",req,bad,cost,rejected=True)
        invalid = dict(req, goal=dict(goal, **item["invalid"]))
        if boundary := item.get("boundary"):
            edge = invoke(exe, "solve", invalid)
            assert edge["status"]=="checked" and edge["conclusion"]["assessment"]==boundary
            assert not edge["objective_met"]
            _,boundary_cost = reviewer.check(invalid["goal"],edge["evidence"],max_work=req["limits"]["replay_work"])
            assert v["id"] in INDETERMINATE
            if v["id"]=="V20":
                assert edge["conclusion"]["margin"]=="0" and edge["conclusion"]["sign"]=="unresolved"
                negative = deepcopy(invalid)
                negative["goal"]["costs"]["source"] = "-1"
                invoke(exe, "solve", negative, fail=True)
            broken = deepcopy(edge["evidence"])
            broken["result"]["conclusion"]["assessment"] = "exact"
            refused(invalid, broken)
        else:
            invoke(exe, "solve", invalid, fail=True)
        if audit:
            if boundary:
                audit.done("D","unresolved_or_singular",invalid,edge["evidence"],boundary_cost,objective_met=False,
                           assessment=edge["conclusion"]["assessment"])
            else:
                status = "insufficient_premises" if v["id"] in INSUFFICIENT else "refuse_unsupported_input"
                audit.done("D",status,invalid,None,0,objective_met=False,exit_code=2)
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
        if audit:
            short = dict(req, limits=dict(req["limits"], replay_work=cost-1))
            audit.done("E","resource_limit",short,ev,cost,limit=cost-1,equality_passed=True)
        moved = path.rename(Path(tmp)/"moved")
        node, = read(moved/"replay.json")["nodes"]
        assert node["goal"] == goal and node["objective"] == req["objective"]
        if script is not None:
            clean = {k:v for k,v in os.environ.items() if not k.startswith(("ENCABULATOR_","PYTHON"))}
            clean["PATH"] = ""
            out = subprocess.run([sys.executable, "-IBS", script, (moved/"replay.json").resolve(),
                                  str(req["limits"]["replay_work"])], env=clean, cwd=script.parent,
                                 capture_output=True,timeout=600)
            assert not out.returncode, out.stderr[:1000]
            assert out.stdout.decode().split()==[reviewer.digest(conclusion),reviewer.digest(ev),str(cost)]
        else:
            checked, _ = reviewer.check(node["goal"], node["evidence"], max_work=req["limits"]["replay_work"])
            assert reviewer.raw(checked) == reviewer.raw(conclusion)
        if audit:
            assert script is not None
            audit.done("F","replay_and_match",req,node["evidence"],cost,producer_removed=True)
        return dict(cases=[v["id"]+x for x in "ABCDEF"], work=cost, proof_bytes=len(reviewer.raw(ev)),
                    digest=reviewer.digest(ev))


def main():
    if not __debug__:
        raise RuntimeError("Enable assertions for qualification")
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("binary", type=Path)
    ap.add_argument("--only", nargs="+")
    ap.add_argument("--out", type=Path)
    ap.add_argument("--observations",type=Path)
    args = ap.parse_args()
    examples = read(QA/"examples.json")
    with (QA/"variants.csv").open(encoding="utf-8", newline="") as stream:
        variants = list(csv.DictReader(stream))
    report = {}
    audit = Journal(args.observations,args.binary)
    with tempfile.TemporaryDirectory() as tmp:
        script = isolate(tmp)
        for v in variants:
            key = v["id"]
            if args.only and key not in args.only:
                continue
            item = examples[key]
            if key == "V08":
                # Keep the separate inline fixture small. The semantic plan specifies the real window.
                item["input"]["window"] = dict(level=307,Y=94249,X=28934443)
                item["want"] = dict(full=["113463697109/250000000000000","453854788437/1000000000000000"],
                                    positive=["154053878289/500000000000000","308107756579/1000000000000000"])
                item["limits"] = dict(construct_work=10**9,replay_work=10**9)
            with audit.start(key):
                report[key] = exercise(args.binary.resolve(), v, item, audit=audit, script=script)
            print("PASS", key, v["kind"], v["op"], report[key]["work"], flush=True)
    assert set(report) == (set(args.only) if args.only else set(examples))
    if args.out:
        args.out.write_bytes(reviewer.raw(report)+b"\n")


if __name__ == "__main__":
    main()
