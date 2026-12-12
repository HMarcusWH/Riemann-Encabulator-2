"""Generate replayable analytical receipts, mutation controls and raw comparison rows."""
import argparse
import csv
import json
from fractions import Fraction
from pathlib import Path
import random
import sys
from time import perf_counter_ns, process_time_ns
from statistics import median
import tracemalloc

import analysis_cli as api
from test_rankbound import direct_rank

# The script directory is analysis/, while strategy/ is its sibling.
DISCOVERY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DISCOVERY))
from strategy import engine, check
from strategy.common import MAX_BITS, wire


def save(path, obj):
    path.write_bytes(api.wire(obj))


def table(path, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def cases(out):
    folder = out / "samples"
    folder.mkdir()
    records = []
    goals = api.samples()
    for i, goal in enumerate(goals, 1):
        prefix = folder / ("%02d-" % i + goal["kind"])
        save(prefix.with_suffix(".goal.json"), goal)
        original = api.read(prefix.with_suffix(".goal.json"), api.GOAL_BYTES)
        cpu = process_time_ns()
        begin = perf_counter_ns()
        evidence = api.construct(original)
        middle = perf_counter_ns()
        result = api.replay(original, evidence)
        end = perf_counter_ns()
        cpu = process_time_ns() - cpu
        save(prefix.with_suffix(".proof.json"), evidence)
        save(prefix.with_suffix(".result.json"), result)
        reread = api.read(prefix.with_suffix(".proof.json"), api.EVIDENCE_BYTES)
        if api.replay(original, reread) != result:
            raise RuntimeError("replay changed across serialization")
        bad = json.loads(api.wire(evidence))
        bad["proofs"][api.digest(goal)]["unrecognized_premise"] = 1
        try:
            api.replay(goal, bad)
        except ValueError:
            pass
        else:
            raise RuntimeError("accepted unexpected evidence")
        tracemalloc.start()
        api.replay(original, reread)
        _, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        records.append({"id": prefix.name, "status": result["status"],
                        "input_sha256": api.digest(goal), "proof_bytes": len(api.wire(evidence)),
                        "construction_ns": middle - begin, "replay_ns": end - middle,
                        "total_cpu_ns": cpu, "warm_replay_python_peak_bytes": peak,
                        "additional_field": "rejected"})
    table(out / "samples.csv", records)
    return {state: sum(r["status"] == state for r in records)
            for state in ("established", "conditional")}


def rank_cases():
    for seed in (1789, 8161, 22717):
        rng = random.Random(seed)
        for n in (4, 8, 12):
            for i in range(8):
                def population(rows):
                    return [[str(Fraction(rng.randint(-5, 5), rng.randint(1, 5))) for _ in range(n)]
                            for _ in range(rows)]

                def axes(start, end, magnitude):
                    return [[str(magnitude if j == k else 0) for j in range(n)]
                            for k in range(start, end)]

                base = {"kind": "trace-rank", "dimension": n}
                r = rng.randint(1, n - 1)
                yield seed, "separated", i, dict(base, signal=axes(0, r, 1),
                    plus=axes(r, n, rng.randint(2, 8)), minus=[])
                signal = population(r)
                yield seed, "mixed", i, dict(base, signal=signal, plus=population(rng.randint(0, n)),
                    minus=population(rng.randint(0, n)))
                yield seed, "cancellation", i, dict(base, signal=signal, plus=[], minus=signal)


def rank_controls(out):
    rows = []
    for seed, family, i, goal in rank_cases():
        start = perf_counter_ns()
        evidence = api.construct(goal)
        proposed = perf_counter_ns()
        result = api.replay(goal, evidence)["results"][0]
        checked = perf_counter_ns()
        exact = direct_rank(goal)
        end = perf_counter_ns()
        if not result["fixed_lemma_lower"] <= result["optimized_scale_lower"] <= result["rank_lower"] <= exact:
            raise RuntimeError("rank comparison violated")
        if result["aggregate_optimum"]["minimum_rank"] != result["rank_lower"]:
            raise RuntimeError("aggregate mismatch")
        rows.append({"seed": seed, "family": family, "n": goal["dimension"], "case": i,
                     "input_sha256": api.digest(goal), "fixed": result["fixed_lemma_lower"],
                     "scale": result["optimized_scale_lower"], "equal": result["equal_weight_lower"],
                     "minimum": result["aggregate_optimum"]["minimum_rank"], "factor_rank": exact,
                     "build_ns": proposed-start, "verify_ns": checked-proposed, "factor_rank_ns": end-checked,
                     "proof_bytes": len(api.wire(evidence))})
    table(out / "rank.csv", rows)
    summary = {}
    for family in sorted(set(row["family"] for row in rows)):
        group = [row for row in rows if row["family"] == family]
        summary[family] = {
            "cases": len(group),
            "stronger_than_scale": sum(row["minimum"] > row["scale"] for row in group),
            "attained_by_supplied_signal": sum(row["minimum"] == row["factor_rank"] for row in group),
            "median_build_and_replay_ns": median(row["build_ns"] + row["verify_ns"] for row in group),
            "median_direct_factor_rank_ns": median(row["factor_rank_ns"] for row in group),
        }
    return summary


def policy_controls(out):
    path = DISCOVERY / "strategy/examples/late-coupling.json"
    rows, panel = [], []
    for weight in ("1", "-2", "7/3"):
        goal = json.loads(path.read_bytes())
        goal["vector_field"][0][-1]["coef"] = weight
        for policy in engine.POLICIES:
            run = engine.solve(goal, "auto", 2_000_000, MAX_BITS, policy=policy)
            proof_bytes = fresh = None
            if run["status"] == "verified":
                proof = wire(run["evidence"])
                proof_bytes = len(proof)
                fresh = check.admit(goal, json.loads(proof))["metrics"]["work"]
            row = {"coefficient": weight, "policy": policy, "status": run["status"],
                   "work": run["metrics"]["work"], "replay": run["metrics"]["verified_work"],
                   "selected": run.get("result", {}).get("selected_coefficients", 0)}
            if policy in ("qualified", "refine"):
                rows.append(row)
            panel.append({**row, "reason": run.get("reason", ""), "proof_bytes": proof_bytes,
                          "fresh_admission": fresh})
    table(out / "policies.csv", rows)
    table(out / "policy-panel.csv", panel)
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    out = parser.parse_args().destination
    out.mkdir(parents=True, exist_ok=False)
    result = {"samples": cases(out), "rank": rank_controls(out), "policies": policy_controls(out)}
    save(out / "summary.json", result)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
