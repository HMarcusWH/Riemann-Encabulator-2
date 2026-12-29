"""Compare standalone and batched plans on the same 50 archived targets.

Run from the checkout with the installed wheel and its native bridge configured:
    python -IB companions/mcp/tests/benchmark_recurrence_batch.py --repeats 4
"""

import argparse
from collections import Counter
import json
from statistics import median
from time import perf_counter_ns

from encabulator_mcp import laws, limits, recurrence_planner as planner, research_math
from encabulator_mcp.backends import configure

SOURCE = "9cdeeeb393ddcdd0a48b70b8"
BUDGET = dict(degree_cap=16, count=32, fit_budget=32)
ARMS = ("direct", "transfer_first", "batch_auto", "batch_transfer_first")


def trial(arm, source, targets, references):
    models = list(targets.values())
    start = perf_counter_ns()
    if arm.startswith("batch_"):
        result = planner.native_plan_recurrence_batch(
            models, source=source, routing=arm.removeprefix("batch_"), **BUDGET)
        solved = perf_counter_ns()
        rows = result["results"]
        work = result["work"]
        if limits.result_bytes(result) > limits.RESULT_LIMIT or result["verified_count"] != len(targets):
            raise AssertionError("incomplete batch")
    else:
        hint = None if arm == "direct" else source
        rows = [planner.native_plan_recurrence(target, routing="transfer_first", source=hint, **BUDGET) for target in models]
        solved = perf_counter_ns()
        work = planner._total_work([r["work"] for r in rows])
    replay_start = perf_counter_ns()
    replays = [research_math.case_replay([r["node"]]) for r in rows]
    end = perf_counter_ns()
    if not all(replay["objectives"]["complete"] for replay in replays):
        raise AssertionError("independent target replay failed")
    for key, row in zip(targets, rows, strict=True):
        if (row["node"]["goal"]["model"] != targets[key] or row["taps"] != references[key]
                or row["scope"] != "given_initial_state" or not row["minimal"] or not row["checked"]):
            raise AssertionError((arm, key, "target mismatch"))
    expected = {"direct": 0, "transfer_first": len(targets)}.get(arm, 1)
    if work["source_checks"] != expected or work["portable_checks"] != len(targets):
        raise AssertionError("inconsistent source or target replay count")
    search, replay = solved - start, end - replay_start
    timing = dict(search_and_check_ns=search, replay_ns=replay, total_ns=search+replay)
    summary = dict(routes=Counter(r["route"] for r in rows), work=work)
    return timing, summary, rows


def compare(repeats):
    models, taps, _, _ = laws._generation("08", SOURCE)
    source = dict(id=SOURCE, model=models[SOURCE], taps=taps[SOURCE], transform="support")
    targets, references, _, _ = laws._generation("final", None)
    if len(targets) != 50:
        raise AssertionError("wrong panel")
    samples = {arm: [] for arm in ARMS}
    totals = {}
    for i in range(-1, repeats):
        # One unmeasured pass, then rotate the first arm each round.
        offset = i % len(ARMS)
        reports = {}
        for arm in ARMS[offset:] + ARMS[:offset]:
            timing, summary, reports[arm] = trial(arm, source, targets, references)
            if totals.setdefault(arm, summary) != summary:
                raise AssertionError("nondeterministic planner work")
            if i >= 0:
                samples[arm].append(timing)
        for single, batch in zip(reports["transfer_first"], reports["batch_transfer_first"], strict=True):
            # Admission and the signed history move to the batch envelope.
            single.pop("handoff")
            single["work"]["source_checks"] = 0
            if single != batch:
                raise AssertionError("batch changed an explicit transfer report")
    for arm, runs in samples.items():
        totals[arm]["median_ns"] = {key: median(r[key] for r in runs) for key in runs[0]}
    return dict(panel_sha256=laws._DIGESTS["final"], source_sha256=laws._DIGESTS["08"], source=SOURCE,
                budget=BUDGET, targets=len(targets), totals=totals, runs=samples)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repeats", type=int, default=4, choices=range(1, 21))
    args = parser.parse_args()
    configure()
    print(json.dumps(compare(args.repeats), indent=2, sort_keys=True))
