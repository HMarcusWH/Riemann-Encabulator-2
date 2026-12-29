"""Independent, fail-closed qualification of an exact pre-generated corpus.

The optional producer binary is used only by the coordinator. A second mode
reopens each archived proof without loading the coordinator or any native code.
"""
from collections import Counter
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import argparse
import importlib.util
import json
import runpy
import time

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]


def verifier():
    spec = importlib.util.spec_from_file_location("consumer", REPO/"verification/check_composition.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def mutate(v, q, p, kind):
    q,p=deepcopy(q),deepcopy(p)
    nodes=p["candidate"]["nodes"]
    if kind=="premise":
        edge=dict(id="absent",role="inference",receipt_sha256="0"*64)
        if nodes[-1]["parents"]:
            nodes[-1]["parents"][0]["role"]="schedule"
        else:
            nodes[-1]["parents"].append(edge)
    elif kind=="arithmetic":
        a=nodes[0]["evidence"]
        if "witness" in a:
            a["witness"]["det"][0]=str(1+int(a["witness"]["det"][0]))
        elif "contraction" in a:
            a["root"]["reduced"]["differentials"][0][0][0]="0"
        elif "conditions" in a:
            a["conditions"]["equivalence"]=False
        else:
            a["rhs"][0]=str(1+int(a["rhs"][0]))
        pins={}
        for node in nodes:
            for e in node["parents"]:
                e["receipt_sha256"]=pins[e["id"]]
            pins[node["id"]]=v.digest(node)
        f=p["formal_receipt"]
        if "candidate_sha256" in f:
            f["candidate_sha256"]=v.digest(p["candidate"])
        if "system_sha256" in f:
            f["system_sha256"]=v.digest(a)
    elif kind=="scope":
        s=q["objects"][q["subject"]]
        if "target" in s and s["kind"]=="contracted_convergence" and s["source"].get("assembly")!="direct_sum":
            s["target"]="colimit" if s["target"]=="limit" else "limit"
        else:
            q["objective"]["allowed_assumptions"]=["external"]
        p.update(request_sha256=v.digest(q),subject_sha256=v.digest(s))
    elif kind=="declaration":
        p["formal_receipt"]["declaration"]="RE2.Foreign.unrelated"
    else:
        raise AssertionError(kind)
    return q,p


def decision(row,verification):
    # Discovery can prove an empty condition. Read its exact, instantiated
    # mathematical conclusion rather than equating successful discovery with truth.
    if row["stratum"]=="condition":
        s=row["request"]["objects"]["family"]
        assert s["variables"]==[] and verification["conclusion"]["equivalence"]
        return {"empty":"refuted","certified":"proved"}[verification["conclusion"]["status"]]
    return "proved" if verification["objective_met"] else "refuted"


def evaluate(row,opts,v,solve):
    q=row["request"]
    path=opts.out/(row["id"]+".json")
    t=time.monotonic()
    if solve and not (opts.resume and path.is_file()):
        out=solve(q)
        path.write_bytes(v.raw(out))
    else:
        out=json.loads(path.read_bytes())
    built=time.monotonic()
    summary=dict(id=row["id"],request=v.digest(q),receipt=v.digest(out),controls=[],
                 attempts=out.get("work",{}),expected=row["expected"])
    if out["status"]=="open":
        assert not out.get("proof") and out["missing"],row["id"]
        summary.update(actual="open",missing=out["missing"])
    else:
        assert out["status"]=="checked",out["status"]
        proof=out["proof"]
        check=v.check(q,proof,lean=opts.lean)
        assert check==out["verification"] and check["formal"]
        actual=decision(row,check)
        f=proof["formal_receipt"]
        if row["stratum"]=="condition":
            assert f["declaration"].endswith(".specialized")
        summary.update(actual=actual,proof_bytes=len(v.raw(proof)),theorem=f["declaration"],
                       proof_sha256=v.digest(proof),replay_sha256=v.digest(check))
        for kind in ["arithmetic","premise","scope","declaration"]:
            wrong,candidate=mutate(v,q,proof,kind)
            assert wrong!=q or proof!=candidate
            try:
                v.check(wrong,candidate,lean=opts.lean)
            except ValueError:
                summary["controls"].append(kind)
            else:
                raise AssertionError((row["id"],kind,"accepted wrong evidence"))
    assert summary["actual"]==summary["expected"],(row["id"],summary)
    print(row["id"], summary["actual"], round(built-t,3), round(time.monotonic()-built,3),flush=True)
    return summary


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--corpus",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--solver",type=Path)
    parser.add_argument("--lean",required=True)
    parser.add_argument("--resume",action="store_true")
    parser.add_argument("--archive",type=Path,help="read JSONL submissions with no native producer")
    parser.add_argument("--save",type=Path,help="write all complete responses for independent review")
    parser.add_argument("--only",nargs="+")
    opts=parser.parse_args()
    if not __debug__:
        parser.error("run qualification with assertions enabled")
    if opts.archive and (opts.solver or opts.resume or opts.save):
        parser.error("archive replay takes neither a producer nor cached results")
    if opts.save and (opts.only or not opts.solver):
        parser.error("only full campaigns can emit an archive")
    opts.out.mkdir(exist_ok=True,parents=True)
    data=opts.corpus.read_bytes()
    rows=[json.loads(line) for line in data.splitlines()]
    v=verifier()
    assert len(set(v.digest(r["request"]) for r in rows))==len(rows)==120
    assert len(set(r["id"] for r in rows))==120
    import re
    assert all(re.fullmatch(r"[a-z]+-[0-9]",r["id"]) for r in rows)
    if opts.archive:
        submissions=opts.archive.read_bytes().splitlines()
        for row,line in zip(rows,submissions,strict=True):
            item=json.loads(line)
            assert item["id"]==row["id"] and item["request_sha256"]==v.digest(row["request"])
            result=item["result"]
            assert result["request_sha256"]==item["request_sha256"]
            (opts.out/(row["id"]+".json")).write_bytes(v.raw(result))
    solve=None
    if opts.solver:
        co=runpy.run_path(str(REPO/"companions/discovery/composition.py"))
        native=co["backend"](opts.solver.resolve())
        def solve(q):
            return co["solve"](q,native,lean=opts.lean)
    results=[]
    for row in rows:
        if opts.only and row["stratum"] not in opts.only:
            continue
        results.append(evaluate(row,opts,v,solve))
    report=dict(corpus_sha256=sha256(data).hexdigest(),results=results,
                counts=dict(Counter(r["actual"] for r in results)),
                mutations=sum(len(r["controls"]) for r in results))
    if not opts.only:
        assert report["counts"]==dict(proved=72,refuted=24,open=24) and report["mutations"]==384
        (opts.out/"measurements.json").write_bytes(v.raw(report))
    if opts.save:
        with opts.save.open("xb") as stream:
            for row in rows:
                result=json.loads((opts.out/(row["id"]+".json")).read_bytes())
                stream.write(v.raw(dict(id=row["id"],request_sha256=v.digest(row["request"]),result=result)))
    print(report["counts"],report["mutations"])


if __name__=="__main__":
    main()
