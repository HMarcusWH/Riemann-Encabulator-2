"""Recheck the protected panel or record opt-in, equal-limit paired strategy trials.

A fresh interpreter per sample isolates high-water RSS. The parent records
process elapsed time including interpreter startup, separately from the
worker's input preparation, search, admission and independent recheck.
No dispatch policy or baseline is updated by this tool.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import platform
from statistics import median
import subprocess
import sys
from time import perf_counter_ns

ROOT = Path(__file__).resolve().parents[1]
PANEL = ROOT / "qa/integration/comparisons/strategy.json"
PROTECTED = ROOT / "qa/integration/strategies/protected.json"
sys.path.insert(0, str(ROOT / "companions/discovery"))

from strategy import check, engine, research_budget
from strategy.common import Budget, digest, require, wire


def protected():
    import strategy_study as study
    baseline = json.loads(PROTECTED.read_bytes())
    require(baseline["corpus"] == study.CORPUS and baseline["searchWork"] == study.CAP,
            "changed protected corpus or limits")
    rows = []
    for case in study.archived_cases():
        expected = case["routes"][0]["evidence"]["certificate"]["value"]
        rows.append({"case": case["case_id"], "family": case["family"],
                     **{p: study.strategy(case["problem"], expected, p, study.CAP)
                        for p in study.POLICIES}})
    counts = study.gate(rows)
    ids = {p: [r["case"] for r in rows if r[p]["status"] == "verified"] for p in study.POLICIES}
    require(ids == baseline["completed"], "protected completion identities changed")
    return {"cases": len(rows), "work": study.CAP, "counts": counts, "completed": ids,
            "corpus": study.CORPUS}


def peak_rss():
    try:
        import resource
    except ImportError:
        # Never substitute Python allocation counters for process RSS.
        return None
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return peak if sys.platform == "darwin" else peak * 1024


def solve(goal, item, mode, known=None):
    return engine.solve(goal, mode, item["max_work"], item["max_bits"], knowledge=known,
                        max_attempts=item["max_attempts"], policy=item["policy"])


def worker(name, mode):
    start = perf_counter_ns()
    rows = json.loads(PANEL.read_bytes())["cases"]
    item, = [r for r in rows if r["id"] == name]
    goal = item["goal"]
    identity = digest(goal)
    known = None
    seed_work = 0
    seed_ns = 0
    if item["retained"]:
        seed_start = perf_counter_ns()
        seed = solve(goal, item, "auto")
        require(seed["status"] == "verified", "cannot seed the retained case")
        known = json.loads(wire(research_budget.knowledge(goal, seed["evidence"], item["policy"])))
        seed_work = seed["metrics"]["aggregate_work"]
        seed_ns = perf_counter_ns() - seed_start
    prepared = perf_counter_ns()
    run = solve(goal, item, mode, known)
    solved = perf_counter_ns()
    require(digest(goal) == identity and run["status"] == item["status"][mode], "status or input")
    m = run["metrics"]
    require(m["work"] <= item["max_work"] and m["attempts"] <= item["max_attempts"] and
            m["aggregate_work"] == m["work"] + m["verified_work"] + m["auxiliary_work"],
            "unreconciled work")
    proof_hash = None
    if run["status"] == "verified":
        receipt = check.admit(goal, run["evidence"], Budget(m["fresh_admission_work"], item["max_bits"]))
        require(receipt["result"] == run["result"] and receipt["result"]["value"] == item["answer"]
                and receipt["metrics"]["work"] == m["fresh_admission_work"], "independent replay")
        proof_hash = digest(run["evidence"])
    else:
        require(run["status"] == "open" and "result" not in run and "evidence" not in run,
                "unexpected partial result")
    end = perf_counter_ns()
    attempts = [a for a in run["trace"] if a["phase"] == "strategy"]
    if name == "ordered-fallback" and mode == "auto":
        require(any(a["status"] == "rejected" and a["route"] == "grouped_words" for a in attempts)
                and attempts[-1]["route"] == "ordered_words", "missing ordered fallback")
    if item["retained"] and mode == "auto":
        require(attempts[-1]["route"] == "research_replay", "expected retained evidence")
    return {"id": name, "goal": identity, "mode": mode, "status": run["status"],
            "result": run.get("result"), "proof": proof_hash, "reason": run.get("reason"),
            "metrics": m, "attempts": attempts, "stages": run["stages"],
            "preparation_ns": prepared-start-seed_ns, "seed_ns": seed_ns, "seed_work": seed_work,
            "retained_sha256": digest(known) if known else None,
            "search_and_admission_ns": solved-prepared,
            "independent_recheck_ns": end-solved, "total_ns": end-start, "peak_rss_bytes": peak_rss()}


def sample(name, mode):
    started = perf_counter_ns()
    data = subprocess.check_output([sys.executable, "-B", str(Path(__file__).resolve()),
                                    "--worker", name, mode], cwd=ROOT, timeout=60)
    duration = perf_counter_ns() - started
    return dict(json.loads(data), process_ns=duration)


def compare():
    manifest = PANEL.read_bytes()
    panel = json.loads(manifest)
    cases = panel["cases"]
    require(panel["pairs"] == 16 and len({c["id"] for c in cases}) == len(cases) == 6,
            "paired panel inventory changed")
    old = protected()
    observations = []
    for item in cases:
        name = item["id"]
        modes = ["direct", "auto"]
        warmup = {mode: sample(name, mode) for mode in modes}
        pairs = []
        for i in range(panel["pairs"]):
            pair = [sample(name, mode) for mode in (modes if i % 2 == 0 else modes[::-1])]
            for trial in pair:
                require(trial["goal"] == digest(item["goal"]) and
                        trial["proof"] == warmup[trial["mode"]]["proof"], "input or proof drift")
            pairs.append(pair)
        medians = {mode: median(r["total_ns"] for pair in pairs for r in pair if r["mode"] == mode)
                   for mode in modes}
        observations.append({"id":name, "warmup":warmup, "pairs":pairs,
                             "comparable":item["status"]["direct"] == item["status"]["auto"] == "verified",
                             "median_total_ns":medians})
    require(PANEL.read_bytes() == manifest, "panel changed during measurement")
    return {"format":"encabulator/paired-research-results/1", "protected":old,
            "panel_sha256":sha256(manifest).hexdigest(), "panel":panel, "observations":observations,
            "python":sys.version, "host":platform.platform(), "promotion":"none"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--protected", action="store_true", help="recheck all 24 frozen controls")
    mode.add_argument("--output", type=Path, help="new output file for the full paired panel")
    mode.add_argument("--worker", nargs=2, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.worker:
        print(json.dumps(worker(*args.worker)))
    elif args.protected:
        print(json.dumps(protected()))
    else:
        require(not args.output.exists(), "choose a new output file")
        report = compare()
        with args.output.open("x", encoding="utf-8", newline="\n") as out:
            json.dump(report, out, sort_keys=True, separators=(",",":"))
            out.write("\n")
        print("Verified 24 protected inputs and 6 x 16 paired trials. No promotion.")


if __name__ == "__main__":
    main()
