"""Reproduce the external C06 panel without reading an answer into a constructor."""
from copy import deepcopy
from fractions import Fraction as Q
import argparse
import json
from math import ceil
from pathlib import Path
import sys
import time

sys.path.insert(0,str(Path(__file__).resolve().parent))
from calculus_analytic import Driver
from calculus import ROOT, invoke, read, request, reviewer, refused

GRID = 10**12
PEER = ROOT/"verification/measurements/2026-12-30-peers/sweep.json"


def evaluate(d,r):
    scale = dict(level=r,X=r**3,Y=r**2)
    item = deepcopy(d.examples["V61"])
    fields = item["input"]
    fields["scale"] = fields["parents"]["window"] = scale
    fields["quotient"].update(method="projected_cells",upper="2")
    fields["epsilon"] = "1/4"
    item["want"] = dict(qualified=True)
    req = request(d.variants["V61"],item)
    start = time.perf_counter()
    res = invoke(d.binary,"solve",req)
    native = time.perf_counter()-start
    assert res["objective_met"] and res["status"]=="checked",res
    ev = res["evidence"]
    start = time.perf_counter()
    c,cost = reviewer.check(req["goal"],ev,max_work=req["limits"]["replay_work"])
    review = time.perf_counter()-start
    assert c==res["conclusion"] and c["checks"]==dict(q=True,one_plus_q=True)
    w = ev["result"]["proof"]["witness"]
    p = w["s5"]
    if r in (5,28):
        for key in ["extra","fit","short_squared","long_background","certified_upper"]:
            bad = deepcopy(ev)
            forged = bad["result"]["proof"]["witness"]["s5"]
            if key=="fit":
                forged[key][0] = str(Q(forged[key][0])+Q(1,GRID))
            elif key=="long_background":
                forged[key]="local+short"
            else:
                forged[key]=str(Q(forged[key])-Q(1,GRID))
            refused(req,bad)
    if r==28:
        # Regenerate the whole downstream cost under the *wrong* input.
        bad = deepcopy(ev)
        forged = bad["result"]["proof"]["witness"]["s5"]
        forged["full"] = w["positive"]
        forged["parent_upper"] = str(Q(ceil(Q(w["positive"][1])*GRID),GRID))
        rng = reviewer.load("check_solver_calculus").helper("projection")
        ledger = reviewer.load("check_solver_calculus")
        high = ledger.log_interval(Q(r**3),128)[1]
        span = ledger.log_interval(high,128)[1]*2
        bound = rng.root(span*(Q(forged["parent_upper"])+Q(forged["extra"])))
        forged["local"] = str(bound)
        forged["certified_upper"] = str(rng.tick(bound+Q(forged["short"])))
        assert Q(forged["certified_upper"])<Q(p["certified_upper"])
        refused(req,bad)
    return dict(r=r,full=w["full"],positive=w["positive"],extra=p["extra"],short_squared=p["short_squared"],
                q=p["certified_upper"],proof_sha256=reviewer.digest(ev),proof_bytes=len(reviewer.raw(ev)),
                work=cost,native_seconds=native,independent_seconds=review)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions for qualification")
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("binary",type=Path)
    ap.add_argument("--levels",nargs="+",type=int,default=list(range(5,29)))
    ap.add_argument("--out",type=Path)
    args = ap.parse_args()
    d = Driver(args.binary.resolve())
    data = []
    for r in args.levels:
        row = evaluate(d,r)
        expected = read(PEER)["rows"][r-5]
        for k in ("extra","short_squared","q"):
            assert Q(row[k])*GRID==expected[k],(r,k,row[k],expected[k])
        a,b = map(Q,row["full"])
        assert [int(a*GRID),ceil(b*GRID)]==expected["full"]
        data.append(row)
        print("PASS",r,row["q"],row["work"],round(row["native_seconds"],3),
              round(row["independent_seconds"],3),flush=True)
    if args.out:
        args.out.write_bytes(reviewer.raw(data)+b"\n")
