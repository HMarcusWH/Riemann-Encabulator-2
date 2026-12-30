"""Replay each v1 proof in a relocated directory without its producer."""
import argparse
from copy import deepcopy
import csv
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[3]
CHECKER = ROOT/"verification/check_linked_workflow.py"
sys.path.insert(0, str(CHECKER.parent))
import check_linked_workflow as linked


def replay(q, evidence, prefix=None, *, reject=False):
    with tempfile.TemporaryDirectory() as work:
        directory = Path(work)
        args = [sys.executable, "-IB", str(CHECKER)]
        for flag, value in (("question", q), ("evidence", evidence), ("resume", prefix)):
            if value is not None:
                target = directory / (flag+".json")
                target.write_bytes(linked.v.raw(value))
                args += ["--" + flag, str(target)]
        output = subprocess.run(args, cwd=work, capture_output=True, timeout=180)
        if reject:
            if output.returncode == 0 or b"Traceback" in output.stderr:
                raise AssertionError((output.returncode, output.stdout[:120], output.stderr[:120]))
            return dict(refused=True, diagnostic_sha256=sha256(output.stderr).hexdigest())
        if output.returncode:
            raise AssertionError((output.returncode, output.stderr[:400]))
        return json.loads(output.stdout)


def campaign(args):
    with (ROOT/"qa/calculus/interface-plan.csv").open(newline="", encoding="utf-8-sig") as src:
        plan = {(r["fixture"], r["operation"]):r for r in csv.DictReader(src) if r["group"] == "offline_journey"}
    args.inputs.mkdir(exist_ok=True, parents=True)
    for name in linked.PATHS:
        choices = []
        for folder in args.archive.glob(name+"-*"):
            review = linked.read(folder/"review.json")
            if review["pending"] or name == "J07" and review["status"] != "replayed":
                continue
            if name == "J08" and review["records"][-1]["claim"]["status"] != "satisfied":
                continue
            choices.append(folder)
        source, = choices
        question, proof, expected = (linked.read(source/(file+".json")) for file in ("question", "evidence", "review"))
        slots = linked.manifest(question)
        # One-step journeys admit the empty initial segment, then one real step.
        half = {slot: proof[slot] for slot in slots[:-1]}
        complete = replay(question, proof)
        stopped = replay(question, half)
        resumed = replay(question, proof, stopped)
        assert linked.v.raw(complete) == linked.v.raw(expected) == linked.v.raw(resumed)
        assert stopped["status"] == "stopped" and stopped["pending"] == [slots[-1]]
        altered = deepcopy(proof)
        first = altered[slots[0]]
        if name == "J04":
            first["target"] = "0"*64
        elif name == "J05":
            first["files"].pop(next(iter(first["files"])))
        elif name == "J07":
            first["conclusion"] = "absent"
        else:
            first["candidate"]["nodes"][0]["goal_sha256"] = "0"*64
        rejection = replay(question, altered, reject=True)
        args.inputs.joinpath("v1-"+name+".json").write_bytes(linked.v.raw(dict(question=question, proof=proof)))
        for action, result in (("complete", complete), ("ordered_prefix", stopped),
                               ("resume", resumed), ("changed_parent", rejection)):
            row = plan[name, action]
            yield dict(row, passed=True, outcome=result.get("status", "rejected"), result_sha256=linked.v.digest(result),
                       request_sha256=linked.v.digest(question), obligations=result.get("obligations", []))
        print("PASS", name, complete["status"], len(complete["records"]), flush=True)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O")
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--archive", type=Path, required=True, help="test_linked_workflow.py --out directory")
    args.add_argument("--inputs", type=Path, required=True)
    args.add_argument("--out", type=Path, required=True)
    opts = args.parse_args()
    with opts.out.open("xb") as log:
        for record in campaign(opts):
            log.write(linked.v.raw(record))
