"""Run installed MCP calls and join the retained observations on one checkout."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[3]
MCP = ROOT/"companions/mcp/tests"
SOLVER = ROOT/"companions/solver/tests"


def git(*args):
    return subprocess.check_output(["git","-C",ROOT,*args],text=True).strip()


def require(ok, label):
    if not ok:
        raise ValueError(label)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def campaign(options):
    import encabulator_mcp
    from importlib.metadata import version
    site = Path(encabulator_mcp.__file__).resolve().parent
    require(sys.flags.isolated and site.is_relative_to(Path(sys.prefix).resolve()), "use the installed wheel and -IB")
    current = json.loads((ROOT/"qa/calculus/versions.json").read_bytes())["current"]
    require(encabulator_mcp.__version__ == version("riemann-encabulator-mcp") == current["mcp"],
            "installed MCP version differs from the checkout")
    d = options.out.resolve()
    d.mkdir(parents=True)
    inputs,archive = d/"inputs",d/"journeys"
    if options.installation:
        directory = options.installation.resolve()
        settings = json.loads((directory/"venv/encabulator.json").read_bytes())
        os.environ.update({k:v for k,v in settings.items() if k.startswith("ENCABULATOR_")})
        for name in ("solver","linear"):
            os.environ["ENCABULATOR_"+name.upper()] = str(directory/"bin"/("encabulator-"+name))
    binaries = {name:Path(os.environ["ENCABULATOR_"+name]).resolve(strict=True)
                for name in ("NATIVE","SOLVER","LINEAR","VERIFIER","REFERENCE","SPARSE","ACCUMULATE","LEAN")}
    solver,lean = binaries["SOLVER"],binaries["LEAN"]
    head = git("rev-parse","HEAD")
    require(not git("status","--porcelain","--untracked-files=no"), "uncommitted source")
    payload = {str(p.relative_to(site).as_posix()):digest(p) for p in site.rglob("*")
               if p.is_file() and "__pycache__" not in p.parts}
    checks = {}
    manifest = dict(commit=head,tree=git("rev-parse","HEAD^{tree}"),python=platform.python_version(),
                    os=platform.system(),machine=platform.machine(),run=os.getenv("GITHUB_RUN_ID"),
                    attempt=os.getenv("GITHUB_RUN_ATTEMPT"),module=encabulator_mcp.__version__,
                    installed_sha256=digest_map(payload),engines={k:digest(v) for k,v in binaries.items()},
                    plan=digest(ROOT/"qa/calculus/interface-plan.csv"),membership_only=options.membership_only,
                    steps=checks,complete=False)

    def save():
        (d/"run.json").write_text(json.dumps(manifest,sort_keys=True,indent=2)+"\n",encoding="utf-8")

    def run(name, script, *args):
        t = time.monotonic()
        checks[name] = dict(success=False)
        save()
        print("Running",name, flush=True)
        with (d/(name+".log")).open("xb") as log:
            outcome = subprocess.run([sys.executable,"-IBu",script,*args],cwd=ROOT,
                                     stdout=log,stderr=subprocess.STDOUT)
        checks[name].update(seconds=time.monotonic()-t,success=outcome.returncode == 0,
                            returncode=outcome.returncode)
        save()
        if outcome.returncode:
            print((d/(name+".log")).read_text(encoding="utf-8",errors="replace")[-2000:])
            raise SystemExit(outcome.returncode)

    jobs = ("--jobs",str(options.jobs))
    if options.membership_only:
        run("memberships",MCP/"interface_matrix.py","--out",d/"membership","--groups","membership",*jobs)
        log = (d/"membership/configuration.json").read_bytes()
        require(json.loads(log)["rows"]==2240,"incomplete membership inventory")
    else:
        run("variants",SOLVER/"retain_calculus.py",solver,"--out",inputs)
        run("compositions",SOLVER/"retain_compositions.py",solver,"--lean",lean,"--out",inputs)
        run("linked",SOLVER/"retain_links.py",solver,"--lean",lean,"--out",inputs)
        run("prefixes",SOLVER/"test_linked_workflow.py",solver,"--out",archive)
        run("offline",SOLVER/"offline_journeys.py","--archive",archive,"--inputs",inputs,"--out",d/"offline.jsonl")
        run("handoff",SOLVER/"end_to_end.py",solver,"--out",d/"handoff.jsonl")
        run("registry",SOLVER/"test_composition_handoff.py",solver,lean,"--out",d/"registry.jsonl")
        run("questions",MCP/"journey_steps.py","--out",d/"questions.jsonl","--inputs",inputs)
        run("wire",MCP/"interface_matrix.py","--out",d/"wire","--inputs",inputs,*jobs,"--groups",
            "membership","guide","discovery","resource","completion","case_transfer","inline",
            "composition","linked","legacy_linked")
        run("join",MCP/"interface_results.py",d/"wire",d/"offline.jsonl",d/"handoff.jsonl",d/"registry.jsonl",
            d/"questions.jsonl","--out",d/"results")
        run("confirm",MCP/"interface_results.py",d/"results/observations.jsonl.gz","--verify",d/"results/summary.json")
        manifest["summary_sha256"] = digest(d/"results/summary.json")
    require(git("rev-parse","HEAD") == head and not git("status","--porcelain","--untracked-files=no"),
            "source changed during run")
    require(manifest["engines"]=={k:digest(v) for k,v in binaries.items()}, "engine drift")
    manifest["complete"] = True
    save()


def digest_map(items):
    return sha256(json.dumps(items,sort_keys=True,separators=(",",":")).encode()).hexdigest()


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--installation",type=Path,help="take all provider paths from this full Linux install")
    parser.add_argument("--membership-only",action="store_true")
    parser.add_argument("--jobs",type=int,choices=(1,2,3,4),default=2)
    campaign(parser.parse_args())
