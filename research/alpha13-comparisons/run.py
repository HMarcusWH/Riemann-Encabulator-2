"""Create new results outside the source tree. No RE2 imports or calls."""
import argparse
import hashlib
from importlib.metadata import version
import json
from pathlib import Path
import platform
import sys
import time

from panel import panel, expect, canonical, challenge_rows
import z3bridge

ROOT = Path(__file__).resolve().parent


def sources():
    names = ["panel.py","run.py","z3bridge.py","b07/peer.py","b11/peer.py",
             "c06/window.py","c06/green.py","c06/peer.py"]
    return {f:hashlib.sha256((ROOT/f).read_bytes()).hexdigest() for f in names}


def measured(samples):
    result = dict(protocol="peer-panel/v1",samples=samples,warmups=1,
                  python=platform.python_version(), system=platform.system(),
                  arch=platform.machine(), platform=platform.platform(),
                  versions=dict(sympy=version("sympy"),flint=version("python-flint"),
                                z3=z3bridge.version),sha256=sources(),cases={})
    for name,peer,q in panel():
        print(name,file=sys.stderr,flush=True)
        proof = peer.produce(q)
        outcome = peer.review(q,json.loads(canonical(proof)))
        expect(name,q,outcome)
        rejected = []
        if name in challenge_rows():
            for kind,other,wrong in peer.controls(q,proof):
                try:
                    peer.review(other,wrong)
                except ValueError:
                    rejected.append(kind)
                else:
                    raise ValueError("missed substitution "+kind)
        timings = []
        for _ in range(samples):
            t0 = time.perf_counter_ns()
            p = peer.produce(q)
            t1 = time.perf_counter_ns()
            raw = canonical(p)
            moved = json.loads(raw)
            t2 = time.perf_counter_ns()
            verdict = peer.review(q,moved)
            t3 = time.perf_counter_ns()
            if raw!=canonical(proof) or canonical(verdict)!=canonical(outcome):
                raise ValueError("changed result during sampling")
            timings.append([t1-t0,t2-t1,t3-t2])
        result["cases"][name] = dict(question=q,proof=proof,review=outcome,
                                    payload_bytes=len(raw),rejected=rejected,
                                    ns_produce_json_review=timings)
    return result


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--samples",type=int,choices=range(1,32),default=5)
    opts = parser.parse_args()
    if opts.out.exists():
        parser.error("choose a new output file")
    data = measured(opts.samples)
    with opts.out.open("x",encoding="utf-8") as f:
        json.dump(data,f,indent=2,sort_keys=True)
        f.write("\n")
