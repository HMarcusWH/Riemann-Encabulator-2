"""Paired, reproducible recurrence transfer trial on the archived final panel."""

from collections import Counter
import json
from time import perf_counter_ns

from encabulator_mcp import laws, recurrence_planner, research_math
from encabulator_mcp.backends import configure

SOURCE = "9cdeeeb393ddcdd0a48b70b8"  # Earlier generation, fixed for both arms.
BUDGET = dict(degree_cap=16, count=32, fit_budget=32)


def run(target, source):
    start = perf_counter_ns()
    report = recurrence_planner.native_plan_recurrence(target, routing="transfer_first", source=source, **BUDGET)
    solve_ns = perf_counter_ns() - start
    if report["checked"]:
        replay = research_math.case_replay([report["node"]])
        if not replay["objectives"]["complete"] or report["node"]["goal"]["model"] != target:
            raise ValueError("Answer failed the independent model and minimality check")
    elapsed = perf_counter_ns() - start
    return dict(search_and_check_ns=solve_ns, total_with_replay_ns=elapsed,
                status=report["status"], route=report.get("route"), taps=report.get("taps"),
                selection=report["selection"], screen=report.get("support_screen"), attempts=report["attempts"], work=report["work"])


def benchmark():
    source_models, source_laws, _, _ = laws._generation("08", SOURCE)
    source = dict(id=SOURCE, model=source_models[SOURCE], taps=source_laws[SOURCE], transform="support")
    targets, references, _, _ = laws._generation("final", None)
    arms = {"planner": source, "direct": None}
    scores = Counter()
    pairs = []
    for index, (key, target) in enumerate(targets.items()):
        # Alternate order. Neither arm sees a final reference or any other target.
        order = list(arms) if index % 2 == 0 else list(reversed(arms))
        pair = {arm: run(target, arms[arm]) for arm in order}
        for answer in pair.values():
            if answer["status"] == "verified" and answer["taps"] != references[key]:
                raise ValueError("Wrong result for " + key)
        a, b = [pair[arm]["status"] == "verified" for arm in arms]
        scores[{(True, True): "both", (True, False): "planner_only",
                (False, True): "direct_only", (False, False): "both_open"}[a, b]] += 1
        pairs.append(dict(target=key, **pair))
    totals = {}
    for arm in arms:
        runs = [pair[arm] for pair in pairs]
        totals[arm] = {
            "choices": Counter(r["selection"] for r in runs),
            "routes": Counter(r["route"] or "open" for r in runs),
            "search_and_check_ns": sum(r["search_and_check_ns"] for r in runs),
            "total_with_replay_ns": sum(r["total_with_replay_ns"] for r in runs),
            "upper_bound_rows": sum(not r["work"]["counts_exact"] for r in runs),
            "work": {key: sum(r["work"][key] for r in runs) for key in
                     ("systems", "samples_requested", "support_screens", "screen_terms",
                      "portable_fits", "source_checks", "target_checks",
                      "portable_checks")}}
    return dict(source=source, source_sha256=laws._DIGESTS["08"], panel_sha256=laws._DIGESTS["final"],
                budget=BUDGET, comparison={key: scores[key] for key in ("both", "planner_only", "direct_only",
                                                                      "both_open")},
                totals=totals, pairs=pairs)


if __name__ == "__main__":
    configure()
    print(json.dumps(benchmark(), indent=2, sort_keys=True))
