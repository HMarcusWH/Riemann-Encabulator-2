"""Alternate separate peer and installed RE2 processes on the frozen 17-question panel."""
import argparse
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

import psutil

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from candidate import KINDS, ROOT, need, request, score
from paired_worker import canonical, raw

REFERENCE = ROOT / "verification/measurements/2026-12-30-peers/peer.json"
PIN = "666eb3bbfa6dfd76695675048eeacb35d639a6e55338fcf9d0d3efa55516cbe0"
WORKER = HERE/"paired_worker.py"
OPEN = {"C06-no-hit":["no_common_hit"], "B11-missing":["input_base"]}


def digest_file(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def original():
    need(digest_file(REFERENCE)==PIN, "wrong panel")
    cases = read(REFERENCE)["cases"]
    need(len(cases)==17,"incomplete panel")
    return cases


def prepare():
    routes = read(HERE/"catalogue/routes.json")
    inline = read(ROOT/"companions/solver/examples/inline/common_window.json")
    questions = {}
    for key, ref in sorted(original().items()):
        q = ref["question"]
        item = request(key,q)
        subject = item["objects"][item["subject"]]
        contract, = [v for v in routes.values() if v["id"]==key[:3]]
        need(subject["kind"]==contract["contract"]==KINDS[key[:3]], "subject")
        need(item["objective"]["required_rule"]==contract["rule"] and
             contract["rule"] in item["policy"]["allowed_operations"],"rule")
        need(all(item["objective"][k]==v for k,v in contract["subject"].items()),"objective")
        if key.startswith("C06"):
            subject["layout"] = inline["objects"][inline["subject"]]["layout"]
        # The online copy changes only the resource limits.
        questions[key] = dict(peer=q,re2=item,online=dict(item,limits=inline["limits"]))
    return questions


def launch(command, logfile, env):
    started = time.perf_counter_ns()
    totals = []
    personal = {}
    with logfile.open("xb") as log:
        proc = psutil.Popen(command,cwd=HERE,env=env,stdout=log,stderr=subprocess.STDOUT)
        try:
            while proc.poll() is None:
                try:
                    children = proc.children(recursive=True)
                except psutil.NoSuchProcess:
                    break
                rss = 0
                for item in [proc,*children]:
                    try:
                        value = item.memory_info().rss
                        key = f"{item.pid}@{item.create_time()}"
                    except (psutil.NoSuchProcess,psutil.AccessDenied):
                        continue
                    rss += value
                    personal[key] = max(personal.get(key,0),value)
                totals.append(rss)
                time.sleep(.05)
        finally:
            rc = proc.wait()
    return dict(elapsed_ns=time.perf_counter_ns()-started, returncode=rc,
                rss_samples=len(totals), peak_sum_rss_bytes=max(totals,default=None),
                peak_process_rss_bytes=max(personal.values(),default=None),
                log_sha256=digest_file(logfile))


def inspect(folder, side, questions, include_wire):
    peer = side=="peer"
    references = original()
    phases = ["build","replay"] + (["wire"] if include_wire else [])
    files = {phase:read(folder/(phase+".json"))["cases"] for phase in phases}
    for values in files.values():
        need(set(values)==set(questions),"lost call")
    result = {}
    for key, targets in questions.items():
        ref = references[key]
        build,replay = files["build"][key],files["replay"][key]
        need(build["input_sha256"]==replay["input_sha256"]==sha256(canonical(targets[side],peer)).hexdigest(),key)
        need(raw(build["review"])==raw(replay["review"]),(key,"independent review"))
        need(build["proof_sha256"]==replay["proof_sha256"],"different proof")
        if peer:
            need(raw(build["review"])==raw(ref["review"]) and
                 raw(read(folder/(key+".json")))==raw(ref["proof"]),(key,"peer verdict"))
            decision = "matched_reference"
        else:
            decision = score(key,ref,build["review"])
            if key in OPEN:
                need(build["missing"]==OPEN[key] and build["status"]=="open" and
                     not build["proof_sha256"],(key,"open result"))
            else:
                need(build["review"]["proof_sha256"]==build["proof_sha256"],key)
        row = dict(decision=decision, proof_sha256=build["proof_sha256"],
                   proof_bytes=build["proof_bytes"],construct_ns=build["construct_ns"],
                   encode_decode_ns=build["encode_decode_ns"],local_review_ns=build["review_ns"],
                   fresh_review_ns=replay["review_ns"],rejected=replay.get("rejected",[]))
        if not peer:
            row.update(work=build["work"],objective_met=None if key in OPEN else build["review"]["objective_met"])
        if include_wire:
            online = files["wire"][key]
            row.update(wire_status=online["status"],solve_ns=online["solve_ns"],
                       check_ns=online.get("check_ns"),wire_rejected=online.get("rejected",[]))
            key2 = "peer" if peer else "online"
            need(sha256(canonical(targets[key2],peer)).hexdigest()==online["input_sha256"],key)
            if peer:
                need(online["proof_sha256"]==build["proof_sha256"] and
                     raw(online["review"])==raw(build["review"]),key+" wire mismatch")
            elif online["status"]=="offline_required":
                need(key.startswith("C06") and key not in OPEN and build["review"] is not None,key)
            elif key in OPEN:
                need(online["status"]=="open" and online["missing"]==OPEN[key],key)
            else:
                need(online["status"]=="checked" and score(key,ref,online["review"])==decision,key)
                need(raw(online["review"]["conclusion"])==raw(build["review"]["conclusion"]),key)
                need(online["review"]["proof_sha256"]==online["proof_sha256"],key)
        result[key] = row
    return result


def git(*args):
    return subprocess.check_output(["git","-C",ROOT,*args],text=True).strip()


def samples(report):
    result = {}
    for side in ("peer","re2"):
        result[side] = {}
        for case in report["questions"]:
            values = [r["sides"][side]["cases"][case] for r in report["rounds"]]
            for k in ("proof_sha256","proof_bytes","decision","wire_status","objective_met","work"):
                need(all(raw(row.get(k))==raw(values[0].get(k)) for row in values),(case,k))
            timers = {}
            for k in ("construct_ns","encode_decode_ns","local_review_ns","fresh_review_ns","solve_ns","check_ns"):
                data = [v[k] for v in values[1:] if v.get(k) is not None]
                if data:
                    need(len(data)==report["samples"] and min(data)>0,k)
                    center = median(data)
                    timers[k] = dict(median=center,mad=median(abs(x-center) for x in data),samples=len(data))
            result[side][case] = timers
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--python", type=Path, required=True, help="comparison environment with installed RE2 wheel")
    parser.add_argument("--out",type=Path, required=True)
    parser.add_argument("--samples",type=int,choices=range(5,32),default=5)
    parser.add_argument("--smoke",action="store_true",help="one trial, no performance estimates")
    parser.add_argument("--only",nargs="+",help="select questions for a smoke run")
    parser.add_argument("--offline-only",action="store_true")
    args = parser.parse_args()
    need(not args.only or args.smoke,"selection requires smoke mode")
    if not args.smoke:
        need(not git("status","--porcelain","--untracked-files=no"),"use a clean checkout")
    questions = prepare()
    if args.only:
        questions = {k:questions[k] for k in args.only}
    d = args.out.resolve()
    d.mkdir(parents=True,exist_ok=False)
    (d/"questions.json").write_bytes(raw(questions)+b"\n")
    python = args.python.absolute()
    environ = os.environ.copy()
    for k in ("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS","LEAN_NUM_THREADS","RAYON_NUM_THREADS"):
        environ[k]="1"
    metadata = subprocess.check_output([python,"-IB","-c",
        'import json,platform;from importlib.metadata import version;print(json.dumps(dict(python=platform.python_version(),'
        'versions={k:version(k) for k in ("mcp","sympy","python-flint","z3-solver","riemann-encabulator-mcp")})))'])
    versions = json.loads(metadata)
    need(versions["versions"]["riemann-encabulator-mcp"]=="0.11.0", "installed wheel")
    pins = {k:digest_file(Path(environ["ENCABULATOR_"+k])) for k in ("NATIVE","SOLVER","LEAN")}
    report = dict(format="matched-17/v1",commit=git("rev-parse","HEAD"),tree=git("rev-parse","HEAD^{tree}"),
                  started=datetime.now(timezone.utc).isoformat(),panel_sha256=PIN,inputs=digest_file(d/"questions.json"),
                  scripts={p.name:digest_file(p) for p in (Path(__file__),WORKER,HERE/"candidate.py")},
                  engines=pins,platform=platform.platform(),cpu=platform.processor(),logical_cpus=os.cpu_count(),
                  memory=psutil.virtual_memory().total,threads=1,questions=list(questions),warmups=1,
                  samples=0 if args.smoke else args.samples,wire=not args.offline_only,rounds=[],
                  complete=False,**versions)
    phases = ["build","replay"] + (["wire"] if report["wire"] else [])

    def save():
        (d/"report.json").write_bytes(raw(report)+b"\n")

    save()
    for i in range(report["samples"]+1):
        order = ["peer","re2"] if i%2==0 else ["re2","peer"]
        row = dict(index=i,warmup=i==0,order=order,sides={})
        report["rounds"].append(row)
        for side in order:
            folder = d/f"{i}-{side}"
            folder.mkdir()
            block = row["sides"][side] = dict(stages={})
            for phase in phases:
                print(i,side,phase,flush=True)
                env = environ.copy()
                if phase=="replay" or side=="peer":
                    for k in ("NATIVE","SOLVER","LINEAR","SOURCE"):
                        env.pop("ENCABULATOR_"+k,None)
                cmd = [python,"-IBu",WORKER,"--questions",d/"questions.json","--out",folder/(phase+".json"),
                       "--side",side,"--phase",phase]
                if i==0:
                    cmd.append("--challenge")
                measured = block["stages"][phase] = launch(cmd,folder/(phase+".log"),env)
                save()
                need(measured["returncode"]==0, (i,side,phase,"see the retained log"))
                measured["output_sha256"] = digest_file(folder/(phase+".json"))
            block["cases"] = inspect(folder,side,questions,report["wire"])
            save()
    if not args.smoke:
        report["summary"] = samples(report)
        need(not git("status","--porcelain","--untracked-files=no") and
             git("rev-parse","HEAD")==report["commit"],"checkout changed during sampling")
    for k, expected in pins.items():
        need(digest_file(Path(environ["ENCABULATOR_"+k]))==expected,"engine changed")
    report["complete"] = True
    save()
    print("Verified",len(questions),"questions,",report["samples"],"measured repetitions")


if __name__=="__main__":
    main()
