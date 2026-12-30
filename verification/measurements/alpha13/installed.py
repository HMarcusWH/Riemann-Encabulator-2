"""Reproduce the installed Python and MCP panels from a clean Alpha 13 checkout."""
import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import time

from encabulator_mcp import __version__, backends

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
MCP = ROOT/"companions/mcp/tests"
SOLVER = ROOT/"companions/solver/tests"
sys.path.insert(0,str(ROOT/"verification"))
from alpha13_compatibility import compatibility


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def git(*args):
    return subprocess.check_output(["git","-C",ROOT,*args],text=True).strip()


def require(value, reason):
    if not value:
        raise ValueError(reason)


def plan(solver, rounds):
    yield "integrated", MCP/"benchmark_integrated.py", "--rounds",str(rounds)
    yield "shtuka", MCP/"benchmark_shtuka.py"
    yield "worker", MCP/"benchmark.py"
    yield "stages", MCP/"stage_benchmark.py"
    for label in ("checked_batches","goal_batches","recurrence_batch"):
        yield label, MCP/("benchmark_"+label+".py"), "--repeats", str(rounds)
    yield "holdout", SOLVER/"adaptive_holdout.py", solver
    yield "retrieval", HERE.parent/"workflows/retrieval.py", "--check"
    yield "recurrence", MCP/"recurrence_benchmark.py"
    for key in ("guide","typed","unconstrained"):
        yield "listing-"+key, MCP/"listing_benchmark.py",key


def check_integration(result):
    reference = json.loads((HERE.parent/"alpha12/integrated.json").read_bytes())
    require(result["corpus_sha256"]==reference["corpus_sha256"] and
            result["workloads"].keys()==reference["workloads"].keys(),"integrated inputs changed")
    hashes = {}
    for case,record in result["workloads"].items():
        old = reference["workloads"][case]["samples"]
        require(record["samples"].keys()==old.keys(),"grouping changed")
        observed = {row["expanded_sha256"] for rows in old.values() for row in rows}
        require(len(observed)==1,"old witnesses disagree")
        for group, samples in record["samples"].items():
            require(len(samples)==result["rounds"] and
                    all(x["expanded_sha256"] in observed for x in samples), (case,group,"proof drift"))
        hashes[case] = observed.pop()
    return hashes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--solver",type=Path,default=os.environ.get("ENCABULATOR_SOLVER"))
    parser.add_argument("--rounds",type=int,default=5,choices=range(5,21))
    parser.add_argument("--only",nargs="+")
    args = parser.parse_args()
    require(sys.flags.isolated and Path(backends.__file__).resolve().is_relative_to(Path(sys.prefix).resolve()),
            "run the installed wheel using -IB")
    backends.configure()
    solver = (args.solver or Path(os.environ["ENCABULATOR_NATIVE"]).with_name(
        "encabulator-solver"+(".exe" if os.name=="nt" else ""))).resolve(strict=True)
    components = compatibility(ROOT,solver)
    info = backends.native_identity()
    require(__version__==components["current"]["mcp"] and info["solver"]==components["expected"],"mixed installation")
    native = Path(os.environ["ENCABULATOR_NATIVE"])
    os.environ["OPENBLAS_NUM_THREADS"] = "1"
    os.environ["ENCABULATOR_SOLVER"] = str(solver)
    steps = list(plan(solver,args.rounds))
    require(not args.only or set(args.only)<={x[0] for x in steps},"unknown benchmark")
    require(not git("status","--porcelain","--untracked-files=no"),"use a clean checkout")
    d = args.out.resolve()
    d.mkdir(parents=True,exist_ok=False)
    report = dict(format="installed-panels/v1",commit=git("rev-parse","HEAD"),tree=git("rev-parse","HEAD^{tree}"),
                  started=datetime.now(timezone.utc).isoformat(),os=platform.system(),machine=platform.machine(),
                  python=platform.python_version(),run=os.getenv("GITHUB_RUN_ID"),attempt=os.getenv("GITHUB_RUN_ATTEMPT"),
                  components=components, native_sha256=digest(native), rounds=args.rounds, panels={},complete=False)

    def save():
        (d/"index.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n",encoding="utf-8",newline="\n")

    save()
    for label, script, *flags in steps:
        if args.only and label not in args.only:
            continue
        print("Measuring",label,flush=True)
        path = d/(label+(".md" if label=="listing-guide" else ".json"))
        row = report["panels"][label] = dict(source=script.relative_to(ROOT).as_posix(),source_sha256=digest(script),path=path.name)
        save()
        start = time.monotonic_ns()
        with path.open("xb") as file, (d/(label+".log")).open("xb") as log:
            proc = subprocess.run([sys.executable,"-IB",script,*flags],cwd=ROOT,stdout=file,stderr=log)
        row.update(elapsed_ns=time.monotonic_ns()-start,returncode=proc.returncode,output_sha256=digest(path))
        save()
        require(proc.returncode==0, f"{label} failed, see its log")
        if label == "listing-guide":
            rows = path.read_text(encoding="utf-8").splitlines()
            guide = (MCP.parent/"README.md").read_text(encoding="utf-8").splitlines()
            require(len(rows)==len(set(rows))==7 and all(line in guide for line in rows),
                    "generated profile table differs from the installation guide")
            row["verified"] = True
            save()
            continue
        payload = json.loads(path.read_bytes())
        if label in ("listing-typed","listing-unconstrained"):
            require(payload["mode"] == label.removeprefix("listing-")
                    and {k:v["tools"] for k,v in payload.items() if isinstance(v,dict)}
                    == {"full":157,"solver-composition":12,"solver":9,"linear":27,
                        "analysis":27,"formal":18,"laws":30}, "listing coverage")
        if label == "integrated":
            row["matched_alpha12"] = check_integration(payload)
        if label == "holdout":
            require(payload["count"]==72 and not payload["regressions"],"lost decisions")
        row["verified"] = True
        save()
    require(git("rev-parse","HEAD")==report["commit"] and digest(native)==report["native_sha256"] and
            compatibility(ROOT,solver)==components and not git("status","--porcelain","--untracked-files=no"),
            "source or runtime changed")
    report["complete"] = len(report["panels"])==len(steps)
    save()
    print("Verified",len(report["panels"]),"panels")


if __name__=="__main__":
    main()
