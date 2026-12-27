"""Matched offline routes on frozen learning holdouts and polynomial prefixes."""

import argparse
from collections import Counter
from fractions import Fraction
import gzip
import importlib.util
import json
from math import ceil
from pathlib import Path
import platform
from time import perf_counter_ns
import tracemalloc

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("_routes", HERE.parents[1] / "companions/discovery/recurrence_route.py")
solver = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solver)


def archive(path):
    with gzip.open(HERE / (path + ".json.gz")) as f:
        return json.load(f)


def cases(count):
    training = archive("learning/inputs/models")[0]
    # Only training rows contribute taps. No target reference enters a problem.
    bank = [list(map(str, row["reference"])) for row in training[:4]]
    held = archive("learning/inputs/holdout_models")[0][:count]
    for row in held:
        model = {"matrix": [list(map(str, r)) for r in row["A"]],
                 "output": list(map(str, row["c"])), "initial": list(map(str, row["x"]))}
        for scope in ("given_initial_state", "all_states"):
            yield dict(format=solver.judge.PROBLEM, scope=scope, model=model, degree_cap=16,
                       fixed_order=4, stored=bank)
    for row in archive("poly/results/inputs")[:count]:
        yield dict(format=solver.judge.PROBLEM, scope="samples", samples=list(map(str, row["terms"][:32])),
                   degree_cap=16, fixed_order=4, stored=bank)


def control(p, outcome):
    if not outcome["checked"] or p["scope"] != outcome["scope"] or outcome["status"] != (
            "sample_fit" if p["scope"] == "samples" else "verified"):
        return False
    candidate = outcome["law"]
    if p["scope"] == "samples":
        values = list(map(int, p["samples"]))
        if "taps" not in candidate:
            def at(key, i):
                return sum(Fraction(x)*i**j for j, x in enumerate(candidate[key]))
            return (candidate["denominator"][-1] == "1" and p["degree_cap"] >= 1
                    and all(at("denominator", i) and at("numerator", i)*a == at("denominator", i)*b
                            for i, (a, b) in enumerate(zip(values, values[1:]))))
        streams = [values]
    else:
        model = p["model"]
        A = [list(map(int, row)) for row in model["matrix"]]
        c = list(map(int, model["output"]))
        if p["scope"] == "all_states":
            starts = [[int(i == j) for j in range(len(A))] for i in range(len(A))]
        else:
            starts = [list(map(int, model["initial"]))]
        streams = []
        for x in starts:
            trace = []
            for _ in range(2*len(A) + p["degree_cap"]):
                trace.append(sum(a*b for a, b in zip(c, x)))
                x = [sum(a*b for a, b in zip(row, x)) for row in A]
            streams.append(trace)
    taps = list(map(Fraction, candidate["taps"]))
    if not taps or taps[-1] != 1 or len(taps) > min(p["degree_cap"] + 1, len(streams[0])):
        return False
    return all(sum(a*b for a, b in zip(taps, stream[i:])) == 0
               for stream in streams for i in range(len(stream)-len(taps)+1))


def run(count):
    by_arm = {}
    batch = list(cases(count))
    # The proposer only receives the observed prefix. A separate continuation
    # check can fail without invalidating the narrower sample_fit verdict.
    unseen = iter(archive("poly/results/inputs")[:count])
    for p in batch:
        if p["scope"] == "samples":
            values = list(map(str, next(unseen)["terms"]))
            if values[:32] != p["samples"] or len(values) != 80:
                raise ValueError("unexpected polynomial holdout")
            full = dict(p, samples=values)
        for arm in solver.STRATEGIES:
            key = p["scope"] + "/" + arm
            stats = by_arm.setdefault(key, dict(times=[], checked=0, refused=0, proof_bytes=0, peak_bytes=0,
                                                false_promotions=0, inapplicable=0, selected=Counter(),
                                                work_charged=0))
            tracemalloc.start()
            t0 = perf_counter_ns()
            outcome = solver.propose(p, strategy=arm)
            packet = solver.law.canonical(outcome["evidence"]) if outcome["checked"] else b""
            stats["times"].append(perf_counter_ns()-t0)
            stats["peak_bytes"] = max(stats["peak_bytes"], tracemalloc.get_traced_memory()[1])
            tracemalloc.stop()
            stats["proof_bytes"] += len(packet)
            stats["checked"] += int(outcome["checked"])
            stats["refused"] += int(not outcome["checked"])
            stats["work_charged"] += outcome["work_limit"] - outcome["remaining"]
            stats["inapplicable"] += int(outcome.get("reason") == "no_admitted_route")
            if p["scope"] == "samples":
                stats.setdefault("continuations_48", {"matched": 0, "missed": 0})
            if outcome["checked"]:
                stats["selected"][outcome["route"]] += 1
                if not control(p, outcome):
                    stats["false_promotions"] += 1
                elif p["scope"] == "samples":
                    result = "matched" if control(full, outcome) else "missed"
                    stats["continuations_48"][result] += 1
    for stats in by_arm.values():
        times = sorted(stats.pop("times"))
        for k in (50, 95):
            stats[f"p{k}_ns"] = times[ceil(k / 100 * len(times))-1]
    return {"python": platform.python_version(), "cases_sha256": solver.law.digest(batch),
            "cases_per_scope": count, "arms": by_arm}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--count", type=int, default=4, choices=range(1, 21))
    args = parser.parse_args()
    report = run(args.count)
    print(json.dumps(report, indent=2, sort_keys=True))
    if any(row["false_promotions"] for row in report["arms"].values()):
        raise SystemExit(1)
