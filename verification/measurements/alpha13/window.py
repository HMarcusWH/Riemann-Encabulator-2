"""Measure a finite action, its ordered blocks and the two level-307 objectives."""
from argparse import ArgumentParser
from datetime import datetime, timezone
from hashlib import sha256
from importlib.metadata import version
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
VERIFY = ROOT/"verification"
TESTS = ROOT/"companions/solver/tests"
DISCOVERY = ROOT/"companions/discovery"


def digest(path):
    with path.open("rb") as f:
        return sha256(f.read()).hexdigest()


def require(ok, label):
    if not ok:
        raise ValueError(label)


def git(*args):
    return subprocess.check_output(["git","-C",ROOT,*args],text=True).strip()


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--kernel",type=Path,required=True)
    parser.add_argument("--solver",type=Path)
    parser.add_argument("--smoke",action="store_true",help="515 coordinates, skips the 307 objectives")
    args = parser.parse_args()
    if not args.smoke and args.solver is None:
        parser.error("--solver is required for the level-307 campaign")
    dest = args.out.resolve()
    dest.mkdir(parents=True,exist_ok=False)
    kernel = args.kernel.resolve(strict=True)
    q,proof,window,blocks = [dest/name for name in ("question.json","action.json","window.json","blocks")]
    contract = VERIFY/"weil_contract.py"
    reviewer = VERIFY/"check_weil_action.py"
    combined = TESTS/"calculus_window_307.py"
    limit = "250000000"
    k,y = (257,64) if args.smoke else (17211,94249)
    report = dict(format="window-campaign/v1",commit=git("rev-parse","HEAD"),tree=git("rev-parse","HEAD^{tree}"),
                  started=datetime.now(timezone.utc).isoformat(),complete=False,smoke=args.smoke,
                  run=os.getenv("GITHUB_RUN_ID"),attempt=os.getenv("GITHUB_RUN_ATTEMPT"),
                  flint=version("python-flint"),psutil=version("psutil"),phases={})

    def save():
        (dest/"index.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n",encoding="utf-8",newline="\n")

    def instrument(name,script,argv,pins,outputs=()):
        info = dest/(name+"-usage.json")
        pins = [contract,script,q,*pins]
        hashes = {p.name:digest(p) for p in pins}
        cmd = [sys.executable,"-IB",HERE/"monitor.py","--out",info]
        for p in pins:
            cmd.extend(["--pin",p])
        for p in outputs:
            cmd.extend(["--track",p])
        cmd.extend(["--","python","-IB",script,*argv])
        print("Measuring",name,flush=True)
        record = report["phases"][name] = dict(success=False)
        save()
        path = dest/(name+".json")
        env = os.environ.copy()
        for key in list(env):
            if key.startswith("ENCABULATOR_"):
                del env[key]
        with path.open("xb") as out,(dest/(name+".log")).open("xb") as log:
            rc = subprocess.call(cmd,cwd=dest,stdout=out,stderr=log,env=env)
        metrics = json.loads(info.read_bytes())
        require(rc==metrics["returncode"]==0 and metrics["commit"]==report["commit"]
                and metrics["pins"]==hashes=={p.name:digest(p) for p in pins}
                and 0<metrics["sampled_peak_sum_rss_bytes"]<2<<30, (name,"run identity, memory or exit status"))
        result = json.loads(path.read_bytes())
        record.update(success=True,result_sha256=digest(path),usage_sha256=digest(info))
        save()
        return result

    save()
    subprocess.run([sys.executable,"-IB",contract,"--out",q,"--log-integer",str(y),"--modes",str(k)],check=True)
    made = instrument("source",DISCOVERY/"weil_action.py",[q,"--kernel",kernel,"--out",proof],
                      [kernel,DISCOVERY/"analysis/weil_source.py"],[proof])
    exported = instrument("export",DISCOVERY/"weil_blocks.py",[q,proof,"--out",blocks,"--max-work",limit],
                          [proof],[blocks])
    checked = instrument("replay",VERIFY/"check_weil_blocks.py",[q,blocks,"--max-work",str(exported["work"])],
                         [reviewer,blocks/"manifest.json"])
    require(made["sha256"]==digest(proof)==checked["proof_sha256"]==exported["proof_sha256"]
            and checked["verified"] is True and checked["positivity"]=="unresolved"
            and checked["coordinates"]==made["coordinates"]==2*k+1 and checked["blocks"]==exported["blocks"]
            and checked["work"]==exported["work"] and checked["max_radius"]==exported["max_radius"]
            and checked["bytes"]==exported["bytes"], "block equivalence")
    report.update(proof_sha256=digest(proof),manifest_sha256=digest(blocks/"manifest.json"))
    if not args.smoke:
        solver = args.solver.resolve(strict=True)
        built = instrument("window-build",combined,["--produce",solver,"--window",window],[solver],[window])
        for request in ("finite_action","complete_spectral_positivity"):
            result = instrument(request,combined,["--review",request,"--window",window,"--action",proof],
                                [reviewer,window,proof,VERIFY/"check_solver_calculus.py"])
            require(result["verified"] is True and result["objective_met"] is (request=="finite_action")
                    and result["checks"]==dict(common_energy=True,c1=False,s5=True)
                    and result["open_obligations"]==["complete_physical_slices"]
                    and result["window_sha256"]==built["window_sha256"]==digest(window)
                    and result["action"]["proof_sha256"]==digest(proof),request)
    require(report["commit"]==git("rev-parse","HEAD") and
            not git("status","--porcelain","--untracked-files=no"),"source changed")
    report["complete"] = True
    save()
    print("Verified",2*k+1,"coordinates and",checked["blocks"],"blocks",checked["proof_sha256"])


if __name__=="__main__":
    main()
