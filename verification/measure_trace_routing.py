"""Recheck the public final panel by order and prefix. No fresh holdout claim."""
from collections import defaultdict
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from time import perf_counter_ns

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "companions/mcp/src"), str(ROOT / "research/recurrence-benchmarks")]
import fresh_routes as corpus
# The two standalone programs both have a top-level verify.py. The frozen
# corpus imports its symbols eagerly. Leave the discovery CLI its own name.
if Path(sys.modules["verify"].__file__).resolve() != corpus.ACC / "verify.py":
    raise ValueError("unexpected archive checker")
sys.modules.pop("verify")
sys.path.remove(str(corpus.ACC))
from encabulator_mcp import laws, recurrence_planner, research_math
from encabulator_mcp.failures import Code, ToolFailure
trace = research_math._engine().load_module(
    "_measured_trace", ROOT / "companions/discovery/trace_recurrence.py")


def tally():
    return dict(cases=0, verified=0, timeouts=0, false_promotions=0, open=0, elapsed_ns=0)


def panel():
    key = "9cdeeeb393ddcdd0a48b70b8"
    source, taps, _, _ = laws._generation("08", key)
    recipe = dict(id=key, model=source[key], taps=taps[key], transform="support")
    models, references, _, _ = laws._generation("final", None)
    if len(models) != 50:
        raise ValueError("unexpected archive")
    rows = defaultdict(tally)
    arms = [("auto", dict(source=recipe)), ("transfer_first", dict(source=recipe, routing="transfer_first")),
            ("direct", {})]
    for i, (name, model) in enumerate(sorted(models.items())):
        order = len(references[name]) - 1
        for split, count in (("sufficient", 32), ("short", 2*order-1)):
            for arm, kwargs in arms[i % 3:] + arms[:i % 3]:
                row = rows[split, order, arm]
                row["cases"] += 1
                start = perf_counter_ns()
                try:
                    got = recurrence_planner.native_plan_recurrence(model, 16, count, fit_budget=32, **kwargs)
                    if got["checked"]:
                        replay = research_math.case_replay([got["node"]])
                        if (replay["objectives"]["complete"] and got["taps"] == references[name]
                                and got["node"]["goal"]["model"] == model):
                            row["verified"] += 1
                        else:
                            row["false_promotions"] += 1
                    else:
                        row["open"] += 1
                except ToolFailure as exc:
                    if exc.code != Code.TIMEOUT:
                        raise
                    row["timeouts"] += 1
                row["elapsed_ns"] += perf_counter_ns() - start
    return [dict(split=s, order=d, arm=a, **row) for (s, d, a), row in sorted(rows.items())]


def memory():
    goal = json.loads((ROOT / "companions/discovery/examples/trace-recurrence.json").read_bytes())
    eye = [["1", "0"], ["0", "1"]]
    rows = []
    for probe in (0, 1):
        fresh = dict(goal, probe=probe)
        one = dict(fresh, scope="given_initial_state", initial=eye)
        for previous, target in ((one, fresh), (fresh, one)):
            seed, _ = trace.propose(previous)
            factor = trace.remember(previous, seed)
            for use in (False, True):
                g = dict(target, memory=factor) if use else target
                start = perf_counter_ns()
                proof, route = trace.propose(g)
                reviewed = trace.judge.check_trace(g, proof)
                elapsed = perf_counter_ns() - start
                expected = ["-1", "0", "1"] if target is fresh else ["-1", "1"]
                if reviewed["law"]["taps"] != expected:
                    raise ValueError("wrong trace law")
                rows.append(dict(probe=probe, scope=g["scope"], use=use, hit=route["memory_hit"],
                                 search_work=route["search_work"], elapsed_ns=elapsed,
                                 bytes=len(trace.law.canonical([g, proof]))))
    return rows


def published():
    """One current-code pass on the same three panels as alpha.9.

    The archive carries the exact screened method before each training batch.
    Score each independent full-prefix solve on the actual model.
    """
    banks, controls = corpus.archives()
    followups = list(corpus.fresh(corpus.SEED))
    corpus.require(list(map(corpus.digest, followups)) == corpus.FRESH_PINS, "panel drift")
    corpus.check_fresh(banks, followups)
    key = "9cdeeeb393ddcdd0a48b70b8"
    source, taps, _, _ = laws._generation("08", key)
    recipe = dict(id=key, model=source[key], taps=taps[key], transform="support")
    rows = defaultdict(tally)
    worker = corpus.Native()
    pins = {}
    try:
        for name, batches in zip(("primary", "fresh_a", "fresh_b"), [banks[0], *followups], strict=True):
            pins[name] = corpus.digest(batches)
            for batch, models in enumerate(batches):
                state = controls["methods"][batch if name == "primary" else -1]
                for case in models:
                    model = dict(matrix=[list(map(str, r)) for r in case["A"]],
                                 initial=list(map(str, case["x"])), output=list(map(str, case["c"])))
                    order = len(case["reference"]) - 1
                    for arm in ("auto", "screen_only"):
                        row = rows[name, order, arm]
                        row["cases"] += 1
                        start = perf_counter_ns()
                        try:
                            if arm == "auto":
                                got = recurrence_planner.native_plan_recurrence(
                                    model, 16, 32, fit_budget=32, source=recipe)
                                proposed = got["checked"]
                                verified = (proposed and got["node"]["goal"]["model"] == model
                                            and got["taps"] == list(map(str, case["reference"]))
                                            and research_math.case_replay([got["node"]])["objectives"]["complete"])
                            else:
                                answer = corpus.propose(arm, case["train"], state, worker)
                                proposed = bool(answer["v"])
                                verified = corpus.judge(case, answer)[0]["ok"] and answer["v"] == case["reference"]
                            row["verified" if verified else "false_promotions" if proposed else "open"] += 1
                        except ToolFailure as exc:
                            if exc.code != Code.TIMEOUT:
                                raise
                            row["timeouts"] += 1
                        row["elapsed_ns"] += perf_counter_ns() - start
    finally:
        worker.close()
        worker.p.stdout.close()
    return dict(models_sha256=pins, source_sha256=laws._DIGESTS["08"],
                worker_sha256=sha256(Path(os.environ["ACC_BIN"]).read_bytes()).hexdigest(),
                rows=[dict(panel=p, split="sufficient", order=d, arm=a, **row)
                      for (p, d, a), row in sorted(rows.items())])


if __name__ == "__main__":
    report = dict(public_development=True, new_holdout=False, panel=panel(), trace=memory(),
                  published=published(),
                  script_sha256=sha256(Path(__file__).read_bytes()).hexdigest())
    print(json.dumps(report, indent=2))
    if any(row["false_promotions"] for row in report["panel"] + report["published"]["rows"]):
        raise SystemExit(1)
