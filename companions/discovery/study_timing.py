"""One-process paired timing and checked reuse trials on development structures."""
from argparse import ArgumentParser
from collections import defaultdict
import json
from math import ceil
from pathlib import Path
from statistics import median
from time import perf_counter_ns, process_time_ns

from campaign_archive import admission, sources
from campaign_cases import ADMISSION, BITS, CAPS, LANES, digest, generate, groups, require, wire
from campaign_v3 import origin, revision
from campaign_worker import trial
import discover
from strategy import check, engine
from strategy.common import Budget


def distribution(values):
    values = sorted(values)
    return dict(n=len(values), median=median(values), p95=values[ceil(.95 * len(values)) - 1])


def rotations():
    """Retain case pairs and rotate each lane through every position twice."""
    raw, summary = [], []
    for key in groups("sentinel"):
        problem, expected = generate(key)
        for cap in CAPS:
            by_lane, identities = defaultdict(list), {}
            for cycle in range(12):
                offset = cycle % len(LANES)
                order = LANES[offset:] + LANES[:offset]
                if cycle >= len(LANES):
                    order = order[::-1]
                for index, lane in enumerate(order):
                    record, proofs, timing = trial(problem, expected, lane, cap)
                    identity = digest([record, proofs])
                    require(identities.setdefault(lane, identity) == identity, "repeat disagreed")
                    raw.append(dict(case=key, cap=cap, cycle=cycle, position=index, lane=lane,
                                    status=record["status"], identity=identity, warmup=cycle < 2,
                                    **{k: timing[k] for k in ("wall_ns", "cpu_ns", "rss", "check_ns")}))
                    if cycle >= 2:
                        by_lane[lane].append(timing["wall_ns"])
            for lane, samples in by_lane.items():
                reference = by_lane["direct" if lane in LANES[:3] else "qualified"]
                ratios = [v / r for v, r in zip(samples, reference, strict=True)]
                summary.append(dict(case=key, cap=cap, lane=lane, wall_ns=distribution(samples),
                                    paired_ratio=distribution(ratios)))
    return dict(warmups=2, repeats=10, raw=raw, summary=summary)


def setup(problem):
    goal = discover.quotient_goal(problem)
    built = engine.solve(goal, "auto", CAPS[-1], BITS)
    require(built["status"] == "verified", "quotient setup failed")
    admission_check = check.admit(goal, built["evidence"], Budget(ADMISSION, BITS))
    require(admission_check["result"] == built["result"], "setup result differs")
    return wire(engine.quotient_knowledge(problem, built["evidence"]))


def evaluate(pair, cache):
    start, cpu = perf_counter_ns(), process_time_ns()
    goal, expected = pair
    report = engine.solve(json.loads(wire(goal)), "auto", CAPS[-1], BITS,
                          policy="quotient-auto", knowledge=json.loads(cache) if cache else None)
    require(report["status"] == "verified" and report["result"]["value"] == expected
            and report.get("auxiliary"), "unverified batch result")
    require(any(s["step"] == "restore_quotient" for s in report["stages"]) == bool(cache),
            "unexpected reuse path")
    replayed = admission(goal, expected, "quotient-auto", report["evidence"], report["auxiliary"])
    proof = wire([report["evidence"], report["auxiliary"]])
    return dict(cpu_ns=process_time_ns() - cpu, wall_ns=perf_counter_ns() - start,
                evidence_bytes=len(proof), work=report["metrics"]["work"],
                auxiliary_work=replayed["auxiliary_work"], fresh_work=replayed["work"],
                identity=digest([goal, report["evidence"], report["auxiliary"]]))


def batches(key, repetitions=5):
    """Reuse only the quotient. Each changed word and RHS gets a new admission."""
    pairs = [generate(key, variant=i) for i in range(64)]
    raw = []
    sizes = (1, 4, 16, 64)
    for cycle in range(repetitions):
        start = perf_counter_ns()
        cache = setup(pairs[0][0])
        setup_ns = perf_counter_ns() - start
        runs = {"fresh": [], "reuse": []}
        for i, pair in enumerate(pairs):
            order = ("fresh", "reuse") if (cycle + i) % 2 == 0 else ("reuse", "fresh")
            for mode in order:
                runs[mode].append(evaluate(pair, cache if mode == "reuse" else None))
            require(runs["fresh"][-1]["identity"] == runs["reuse"][-1]["identity"],
                    "reused proof differs")
        raw.append(dict(setup_ns=setup_ns, entry_bytes=len(cache), **runs))
    totals = []
    for size in sizes:
        def elapsed(row, mode):
            return sum(sample["wall_ns"] for sample in row[mode][:size])
        fresh = [elapsed(row, "fresh") for row in raw]
        warm = [elapsed(row, "reuse") for row in raw]
        combined = [row["setup_ns"] + w for row, w in zip(raw, warm, strict=True)]
        delta = [a - b for a, b in zip(fresh, combined, strict=True)]
        totals.append(dict(size=size, fresh_ns=distribution(fresh), warm_ns=distribution(warm),
                           including_setup_ns=distribution(combined), saved_ns=distribution(delta)))
    return dict(case=key, repeats=repetitions, raw=raw, totals=totals,
                setup_ns=distribution([row["setup_ns"] for row in raw]),
                first_paying_size=next((x["size"] for x in totals if x["saved_ns"]["median"] > 0), None))


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    require(not args.out.exists(), "choose a new timing file")
    identity = dict(origin=origin(), revision=revision(), sources=sources())
    rotation = rotations()
    batch = [batches((0, rank, True, 48, 512, "original")) for rank in (2, 3)]
    require(sources() == identity["sources"] and revision() == identity["revision"], "source drift")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("xb") as stream:
        stream.write(wire(dict(identity=identity, rotation=rotation, batches=batch)) + b"\n")
    print("Paired rotations and checked reuse completed", len(rotation["raw"]),
          [(row["case"][1], row["first_paying_size"]) for row in batch])


if __name__ == "__main__":
    main()
