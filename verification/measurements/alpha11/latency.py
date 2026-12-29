"""Matched constructor, arithmetic, formal replay and installed MCP samples (Linux)."""
import argparse
import json
import math
import platform
import resource
import runpy
import statistics
import subprocess
import sys
import tempfile
from pathlib import Path
from time import perf_counter_ns

HERE=Path(__file__).resolve().parent
REPO=HERE.parents[2]
GATE=REPO/"companions/solver/tests/alpha11/stdio_gate.py"


def measure(fn,*args):
    start=perf_counter_ns()
    v=fn(*args)
    return (perf_counter_ns()-start)/1e6,v


def run(opts, row, count):
    h=runpy.run_path(str(GATE))
    co=runpy.run_path(str(REPO/"companions/discovery/composition.py"))
    v=co["v"]
    backend=co["backend"](opts.solver)
    q=row["request"]
    out=json.loads((opts.archive/(row["id"]+".json")).read_bytes())
    proof=out["proof"]
    shape=dict(request=q,candidate=proof["candidate"])
    packet=dict(request=q,action="check",proof=proof)
    record=dict(request_sha256=v.digest(q),proof_sha256=v.digest(proof),work=out["work"],
                proof_bytes=len(v.raw(proof)),check_payload_bytes=len(v.raw(packet)),
                payload_headroom=q["limits"]["max_request_bytes"]-len(v.raw(packet)))
    samples=[]
    with tempfile.TemporaryDirectory() as work:
        start=perf_counter_ns()
        with h["Server"](opts.python,work,opts.lean,opts.native) as server:
            record["initialize_ms"]=(perf_counter_ns()-start)/1e6
            for i in range(count):
                sample={}
                sample["native_solve_ms"],a=measure(backend,"composition","solve",q)
                assert a["candidate"]==proof["candidate"]
                sample["native_review_ms"],b=measure(backend,"composition","check",shape)
                assert b["requires_lean"] and not b["formal"]
                sample["formal_review_ms"],c=measure(lambda:v.check(q,proof,lean=str(opts.lean)))
                assert c==out["verification"] and c["formal"]
                sample["mcp_plan_ms"],p=measure(lambda:server.call(q,plan=True))
                assert p["status"]=="planned" and not p["alternatives"][0]["missing"]
                samples.append(sample)
    record.update(self_peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                  child_max_kib=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,
                  samples=samples)
    return record


def stats(times):
    return dict(median_ms=statistics.median(times),p95_ms=sorted(times)[math.ceil(.95*len(times))-1])


def main():
    parser=argparse.ArgumentParser()
    for arg in ("archive","python","lean","solver","native","out"):
        parser.add_argument("--"+arg,type=Path,required=True)
    parser.add_argument("--one")
    parser.add_argument("--count",type=int)
    parser.add_argument("--only",nargs="+")
    opts=parser.parse_args()
    rows=[json.loads(line) for line in (HERE/"development.jsonl").read_bytes().splitlines()]
    cases={r["stratum"]:r for r in rows if r["id"].endswith("-0")}
    if opts.one:
        print(json.dumps(run(opts,cases[opts.one],opts.count)))
        return
    opts.out.mkdir(exist_ok=True,parents=True)
    for lane,row in cases.items():
        if opts.only and lane not in opts.only:
            continue
        def block(n):
            line=subprocess.check_output([sys.executable,"-IBS",__file__,*sys.argv[1:],
                                          "--one",lane,"--count",str(n)],timeout=400)
            return json.loads(line)
        # Third cold process remains live for all 20 warm measurements.
        data=[block(1),block(1),block(21)]
        cold=[record["samples"][0] for record in data]
        warm=data[-1]["samples"][1:]
        assert len(warm)==20 and len(cold)==3
        assert all(x["proof_sha256"]==data[0]["proof_sha256"] for x in data)
        summary={k:{field:stats([sample[field] for sample in samples]) for field in cold[0]}
                 for k,samples in (("cold",cold),("warm",warm))}
        summary["init"]=stats([r["initialize_ms"] for r in data])
        report=dict(id=row["id"],platform=platform.platform(),python=platform.python_version(),
                    summary=summary,processes=data)
        (opts.out/(lane+".json")).write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
        print(lane,summary["warm"]["formal_review_ms"],flush=True)


if __name__=="__main__":
    main()
