"""Alternate two installed releases on the unchanged four-workload, three-route benchmark."""
from argparse import ArgumentParser
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
from statistics import median
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SCRIPT = ROOT/"companions/mcp/tests/benchmark_integrated.py"
REFERENCE = HERE.parent/"alpha12/integrated.json"
IDS = ("request_bytes","response_bytes","worker_calls","proposals","replays","expanded_sha256")
CLOCKS = ("native_ms","check_ms","warm_handler_ms","isolated_worker_ms")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def git(*args):
    return subprocess.check_output(["git","-C",ROOT,*args],text=True).strip()


def identify(python, native):
    env = {k:v for k,v in os.environ.items() if not k.startswith("ENCABULATOR_")}
    env.update(ENCABULATOR_NATIVE=str(native),OMP_NUM_THREADS="1",OPENBLAS_NUM_THREADS="1")
    inspect = """
import json,platform,sys
from encabulator_mcp import shtuka,backends
from importlib.metadata import version
backends.configure()
if sys.prefix==sys.base_prefix or not shtuka.producer_available(): raise ValueError("unmatched installation")
print(json.dumps(dict(python=platform.python_version(),pydantic=version("pydantic"),identity=shtuka.identities())))
"""
    record = json.loads(subprocess.check_output([python,"-IB","-c",inspect],env=env))
    record["native_sha256"] = digest(native)
    return env,record


def observed(row):
    measures = {key:row[key] for key in CLOCKS}
    if row["rss_kib"]["after_isolated"] is not None:
        measures.update({k+"_kib":v for k,v in row["rss_kib"]["after_isolated"].items()})
    return measures


def summarize(rounds,keys):
    stats = {}
    flagged = []
    for key in keys:
        samples = [r["panels"][key] for r in rounds]
        entry = stats[key] = {}
        for metric in observed(samples[0]["a12"]):
            before,after = ([observed(pair[side])[metric] for pair in samples] for side in ("a12","a13"))
            a,b = median(before),median(after)
            require(a>0 and b>0,"invalid clock")
            entry[metric] = dict(a12=a,a13=b,ratio=b/a,
                                 paired_ratio=median(y/x for x,y in zip(before,after,strict=True)))
            if b/a>1.15:
                flagged.append([key,metric])
    return stats,flagged


def main():
    parser = ArgumentParser(description=__doc__)
    for side in ("a12","a13"):
        parser.add_argument("--"+side,nargs=2,required=True,type=Path,metavar=("PYTHON","NATIVE"))
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--rounds",type=int,default=5,choices=range(5,21))
    parser.add_argument("--smoke",action="store_true",help="one matched pair, no estimates")
    args = parser.parse_args()
    require(not args.out.exists(),"output exists")
    original = json.loads(REFERENCE.read_bytes())
    # The same benchmark code runs under both interpreters.
    prior = "312cd70ce7b1c7e50c802fd6eb198ad41b45606b"
    require(git("rev-parse",prior+":"+SCRIPT.relative_to(ROOT).as_posix())==git("hash-object",str(SCRIPT)),
            "changed integrated driver")
    identities, envs, interpreters = {},{},{}
    for side,package in (("a12","0.10.0"),("a13","0.11.0")):
        interpreters[side],native = [p.absolute() for p in getattr(args,side)]
        envs[side],identities[side] = identify(interpreters[side],native)
        require(identities[side]["identity"]["package"]==package,"wrong version")
    require({k:v for k,v in identities["a12"]["identity"].items() if k!="package"}==
            {k:v for k,v in identities["a13"]["identity"].items() if k!="package"},"different checkers or catalogue")
    require(all(identities["a12"][k]==identities["a13"][k] for k in ("python","pydantic")),"install mismatch")
    keys = [(name,route) for name,v in original["workloads"].items() for route in v["samples"]]
    require(len(keys)==12,"reference panel")
    if args.smoke:
        keys = keys[:1]
    result = dict(format="paired-installs/v1",commit=git("rev-parse","HEAD"),base=prior,tree=git("rev-parse","HEAD^{tree}"),
                  started=datetime.now(timezone.utc).isoformat(),engines=identities,
                  host=platform.platform(),cpu=platform.processor(),logical_cpus=os.cpu_count(),
                  run=os.getenv("GITHUB_RUN_ID"),attempt=os.getenv("GITHUB_RUN_ATTEMPT"),
                  driver_sha256=digest(SCRIPT),corpus_sha256=original["corpus_sha256"],
                  smoke=args.smoke,complete=False,rounds=[])

    def save():
        args.out.write_text(json.dumps(result,indent=2,sort_keys=True)+"\n",encoding="utf-8",newline="\n")

    save()
    for trial in range(1 if args.smoke else args.rounds):
        record = dict(index=trial,panels={})
        result["rounds"].append(record)
        for column,(name,route) in enumerate(keys):
            label = name+"/"+route
            order = ["a12","a13"] if (trial+column)%2==0 else ["a13","a12"]
            rows = record["panels"][label] = dict(order=order)
            expected = original["workloads"][name]["samples"][route][0]
            print(trial,label,*order,flush=True)
            for side in order:
                started = time.monotonic_ns()
                cmd = [interpreters[side],"-IB",SCRIPT,"--sample",name,route]
                row = json.loads(subprocess.check_output(cmd,cwd=ROOT,env=envs[side],timeout=300))
                row["elapsed_ns"] = time.monotonic_ns()-started
                rows[side] = row
                save()
                require(all(row[k]==expected[k] for k in IDS),(name,route,side,"unexpected output"))
        keys = keys[1:]+keys[:1]
    if not args.smoke:
        result["summary"],result["review"] = summarize(result["rounds"],record["panels"])
    for side in envs:
        require(digest(Path(envs[side]["ENCABULATOR_NATIVE"]))==identities[side]["native_sha256"],"engine drift")
    require(git("rev-parse","HEAD")==result["commit"] and digest(SCRIPT)==result["driver_sha256"],"source drift")
    result["complete"] = True
    save()
    print("Verified",len(keys)*2*len(result["rounds"]),"samples")


if __name__=="__main__":
    main()
