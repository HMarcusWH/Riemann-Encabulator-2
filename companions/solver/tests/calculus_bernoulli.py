"""Verify the integrated Bernoulli branch and the common-window selection.

Compare Green, both layouts and a progression at 307. Check shared proofs
at both endpoints. Keep each original question and proof for fresh replay.
The rank-one spectral source used for C06 is synthetic.
"""
from argparse import ArgumentParser
from fractions import Fraction as Q
import json
from pathlib import Path
import sys
import time

sys.path.insert(0,str(Path(__file__).resolve().parent))
from calculus_composition import v, api, read, object_of, ROOT
from calculus_outputs import applications, discovery


def question(name, level):
    kind = "green_budget" if name=="C03" else "common_window"
    folder = "inline" if name in ("shared","selected","shared289","shared400") else "composition"
    req = read(ROOT/"companions/solver/examples"/folder/(kind+".json"))
    s = object_of(req)
    s["data"].update(method="finite_bernoulli",epsilon="1/16")
    if name=="C03":
        s["data"]["level"] = level
        s["target"]["value"] = "97/500" if level==307 else "1"
    else:
        s["data"].update(selection=dict(origin=level,stride=3,after_X=0,cap=level),n=8)
        if name=="selected":
            # 207 meets the aperture but lies outside the method.
            s["data"]["selection"].update(origin=7,stride=100)
    req["limits"].update(replay_work=10**9,construct_work=10**9,max_request_bytes=8<<20,max_result_bytes=16<<20)
    return req


def run(args):
    folder = args.out if args.produce else args.review
    if args.produce:
        folder.mkdir(parents=True,exist_ok=False)
        native = api.backend(args.produce.resolve(strict=True),timeout=900)
    validate = discovery() if args.installed_schemas else None
    claims, report = {}, {}
    for name,level in (("C03",307), ("shared",307), ("expanded",307), ("selected",307),
                       ("shared289",289), ("shared400",400)):
        req = question(name,level)
        qfile,pfile = folder/(name+".request.json"),folder/(name+".proof.json")
        start = time.perf_counter()
        if args.produce:
            qfile.write_bytes(v.raw(req))
            result = api.solve(req,native)
            assert result["status"]=="checked" and result["objective_met"] is True, name
            proof,receipt = result["proof"],result["verification"]
            pfile.write_bytes(v.raw(proof))
        else:
            assert qfile.read_bytes()==v.raw(req)
            proof = read(pfile)
            receipt = v.check(req,proof)
        elapsed = time.perf_counter()-start
        assert receipt["status"]=="verified" and receipt["objective_met"] is True
        assert receipt["proof_sha256"]==v.digest(proof)
        applications(proof)
        c = claims[name] = receipt["conclusion"]
        assert c["level"]==level and c["qualified"] is True
        assert 0 < Q(c["upper"]) <= (Q(97,500) if level==307 else Q(1))
        if name=="C03":
            assert c["method"]=="finite_bernoulli" and c["M"]==5539
            assert Q(c["local"])+Q(c["short"])==Q(c["upper"])
        else:
            assert c["canonical"] is False and c["source_kind"]=="synthetic_rank_one"
            assert c["open_obligations"]==["canonical_source"]
            if level==307:
                for field in ("upper","full"):
                    assert c[field]==claims["C03"][field]
        item = report[name] = dict(seconds=elapsed,proof_bytes=len(v.raw(proof)),proof=v.digest(proof),
                                   request=v.digest(req),claim=c)
        if args.produce:
            item["work"] = result["work"]
        if validate:
            item["schema_checks"] = validate(proof)
            assert item["schema_checks"]>0
        print(name,item["proof_bytes"],elapsed,flush=True)
    assert v.raw(claims["shared"])==v.raw(claims["expanded"])==v.raw(claims["selected"])
    assert report["shared"]["proof_bytes"]<report["expanded"]["proof_bytes"]
    if args.produce:
        (folder/"observed.json").write_bytes(v.raw(report))
    else:
        original = read(folder/"observed.json")
        for name,entry in report.items():
            for field in ("request","proof","claim","proof_bytes"):
                assert v.raw(original[name][field])==v.raw(entry[field])
    print(json.dumps(report,sort_keys=True))


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions for qualification")
    p = ArgumentParser(description=__doc__)
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--produce",type=Path)
    mode.add_argument("--review",type=Path)
    p.add_argument("--out",type=Path)
    p.add_argument("--installed-schemas",action="store_true")
    args = p.parse_args()
    if bool(args.produce)!=bool(args.out):
        p.error("--produce requires --out, --review reads an existing directory")
    run(args)
