"""Run the offline calculus campaign and independently replay its evidence.

Default is a five-variant smoke check. --full adds all variant and composition
controls, both operator archives, continuous windows, the projected-cell sweep
and the linked regressions, including level 307 in both layouts. The full
run needs jsonschema and the matching installed MCP wheel. Use --out with
a new directory to retain evidence.
The large canonical direct-source benchmark is a separate numerical experiment.
"""
import argparse
from datetime import datetime, timezone
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
VERIFY = ROOT / "verification"
sys.path.insert(0, str(VERIFY))
import alpha13_acceptance as audit


def steps(binary, lean, full):
    yield "components", VERIFY/"alpha13_compatibility.py", "--solver", binary
    yield "catalogue", VERIFY/"render_calculus.py", "--check"
    yield "review-controls", VERIFY/"test_alpha13_acceptance.py"
    if not full:
        yield ("variants", HERE/"calculus.py", binary, "--only", "V01","V02","V03","V04","V05",
               "--out","@variants.json","--observations","@variants.jsonl")
        return
    yield "domains", HERE/"calculus_domains.py", binary
    yield "invariants", HERE/"calculus_invariants.py", binary
    yield "window-domains", HERE/"calculus_window_domains.py", binary
    yield ("variants", HERE/"calculus.py", binary, "--out", "@variants.json",
           "--observations", "@variants.jsonl")
    yield ("compositions", HERE/"calculus_composition.py", binary, "--lean", lean, "--out",
           "@compositions.json", "--observations", "@compositions.jsonl", "--installed-schemas")
    yield ("reconcile", VERIFY/"alpha13_acceptance.py", "--solver", binary, "--out",
           "@semantic.json", "@variants.jsonl", "@compositions.jsonl")
    for test, name in (("archives","archived-operators"), ("windows","windows"),
                       ("projection","projected")):
        yield test, HERE/f"calculus_{test}.py", binary, "--out", f"@{name}.json"
    for test in ("analytic", "transfer", "green", "shared_window"):
        yield test, HERE/f"calculus_{test}.py", binary
    yield ("bernoulli", HERE/"calculus_bernoulli.py", "--produce", binary, "--out",
           "@bernoulli", "--installed-schemas")
    yield "bernoulli-review", HERE/"calculus_bernoulli.py", "--review", "@bernoulli"
    yield "lag-tail", HERE/"test_lag_tail.py"
    yield "direct-sum", HERE/"test_nonseparation.py", binary, "--out", "@direct-sum.json"
    yield "lean", ROOT/"companions/boardman/tests/test_nonseparation_lean.py", lean
    yield "sharp", HERE/"sharp_sum.py", binary, "--out", "@sharp.json"
    yield "sharp-check", VERIFY/"check_sharp_sum.py", ROOT/"qa/calculus/sharp_sum_01.json", "@sharp.json"


def run(binary, lean, full, directory):
    identity = audit.identity(binary)
    if audit.git("status","--porcelain","--untracked-files=no"):
        raise ValueError("use a clean checkout for measurements")
    record = dict(identity, full=full, complete=False, first_failure=None, steps={},
                  started=datetime.now(timezone.utc).isoformat())
    if full:
        record["lean_sha256"] = audit.file_sha(lean)
    path = directory/"campaign.json"

    def save():
        path.write_bytes(audit.raw(record) + b"\n")

    save()
    stage = "start"
    try:
        for stage, script, *args in steps(binary, lean, full):
            log = directory/f"{stage}.log"
            files = [str(directory/a[1:]) if isinstance(a,str) and a.startswith("@") else str(a)
                     for a in args]
            command = [sys.executable,"-IBu",str(script),*files]
            item = record["steps"][stage] = dict(source=script.relative_to(ROOT).as_posix(),
                source_sha256=audit.file_sha(script), returncode=None)
            save()
            print("Running",stage,file=sys.stderr,flush=True)
            start = time.perf_counter_ns()
            with log.open("xb") as stream:
                status = subprocess.run(command, cwd=ROOT, stdout=stream, stderr=subprocess.STDOUT)
            item.update(elapsed_ns=time.perf_counter_ns()-start, returncode=status.returncode,
                        log_sha256=audit.file_sha(log))
            save()
            if status.returncode:
                print(log.read_text(encoding="utf-8",errors="replace")[-2000:], file=sys.stderr)
                raise ValueError(f"{stage} failed with status {status.returncode}")
        stage = "identity"
        audit.require(audit.identity(binary) == identity, "source or binary changed during replay")
        audit.require(not audit.git("status","--porcelain","--untracked-files=no"), "tracked edits")
        if full:
            audit.require(record["lean_sha256"] == audit.file_sha(lean), "Lean changed during replay")
        expected = audit.plan()
        files = [directory/"variants.jsonl"]
        if full:
            files.append(directory/"compositions.jsonl")
        else:
            expected = {key:row for key,row in expected.items() if key[:3] in
                        {"V01","V02","V03","V04","V05"}}
        stage = "observations"
        record["semantic"] = audit.reconcile(files, expected, identity)
        record["outputs"] = {
            f.relative_to(directory).as_posix():dict(bytes=f.stat().st_size, sha256=audit.file_sha(f))
            for f in directory.rglob("*") if f.is_file() and f != path}
        record["complete"] = True
    except BaseException as exc:
        record["first_failure"] = dict(stage=stage, error=type(exc).__name__)
        raise
    finally:
        save()
        print(audit.raw(record).decode())
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("solver",type=Path)
    parser.add_argument("--full",action="store_true")
    parser.add_argument("--lean",type=Path,default=os.getenv("ENCABULATOR_LEAN") or shutil.which("lean"))
    parser.add_argument("--out",type=Path)
    args = parser.parse_args()
    binary = args.solver.resolve(strict=True)
    if args.full and args.lean is None:
        parser.error("--full needs --lean or ENCABULATOR_LEAN for the formal children")
    lean = args.lean.resolve(strict=True) if args.full else None
    if args.out:
        args.out.mkdir(parents=True,exist_ok=False)
        run(binary,lean,args.full,args.out.resolve())
    else:
        with tempfile.TemporaryDirectory() as tmp:
            run(binary,lean,args.full,Path(tmp))


if __name__ == "__main__":
    main()
