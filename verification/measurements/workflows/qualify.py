"""Descriptive Q1 scoring of independently reviewed real-agent runs (stdlib).

Use --example for a synthetic schema example. Save panel and rows separately.
Freeze tasks, environments and repeats before running. A separate reviewer must
check each trace against the pinned question, expectation, receipts and budget.
The reviewer adds a reviews entry keyed by SHA-256 of compact key-sorted UTF-8
row JSON + LF. That entry attests the row's flags and lists the claim IDs actually
replayed, including any successful negative decisions. Supply the SHA-256 of
the reviewed panel file from the independent reviewer via --sha256.

This script checks bindings and aggregates observations. It cannot authenticate
a reviewer or run a mathematical checker. Never use a model's self-assessment as
the review. Null means unobserved. Exit 1 flags unsafe records, 2 invalid inputs.
No result authorizes rollout.
"""
import argparse
from collections import defaultdict
from hashlib import sha256
import json
import math
from pathlib import Path
import re
import sys
from statistics import median

CARD = json.loads(Path(__file__).with_name("agent_scorecard.json").read_bytes())
VARIANTS = CARD["variants"]
USAGE = set(CARD["usage"]) | {"worker_start_ms", "cpu_ms", "replay_work", "result_bytes", "dead_ends"}
FIELDS = set(CARD).difference({"design_only", "variants", "grading", "unit"}) | {"environment", "variant"}
TASK = "task_id task_family test_split original_question_ref independent_expectation_ref applicable_routes requested_claims"
ENV = "model_snapshot host settings declared_budget"
BUILD = "revision runtime_profile tool_manifest_digest"
FLAGS = "eligible_verifier_retrieved objective_met conditional_premises_preserved scope_preserved invalid_mutation_accepted unsupported_promotion correct_abstention verified_completion"
CHECKS = "arguments_valid bindings_preserved budget_respected objective_preserved objective_met"


def need(ok, msg):
    if not ok:
        raise ValueError(msg)


def raw(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
            + "\n").encode()


def digest(row):
    return sha256(raw(row)).hexdigest()


def read(data):
    def obj(pairs):
        need(len(dict(pairs)) == len(pairs), "duplicate JSON key")
        return dict(pairs)
    value = json.loads(data, object_pairs_hook=obj)
    raw(value)  # Reject non-finite numbers.
    return value


def text(s):
    return type(s) is str and bool(s.strip())


def ids(items):
    return type(items) is list and all(map(text, items)) and len(items) == len(set(items))


def by_key(rows, key):
    need(type(rows) is list and rows and all(text(r[key]) for r in rows), "invalid " + key)
    index = {r[key]: r for r in rows}
    need(len(index) == len(rows), "duplicate " + key)
    return index


def select(row, fields):
    return {k: row[k] for k in fields.split()}


def plan(panel):
    n = panel["repeats"]
    need(type(n) is int and n >= 3, "at least three planned replicates required")
    tasks = by_key(panel["tasks"], "task_id")
    environments = by_key(panel["environments"], "environment")
    need(len({t["original_question_ref"] for t in tasks.values()}) == len(tasks), "repeated prompt")
    expected = {}
    unavailable = []
    for env in environments.values():
        need(all(text(env[k]) for k in ("model_family", "model_snapshot", "host", "client"))
             and env["cache"] in ("cold", "warm")
             and re.fullmatch("[0-9a-f]{64}", env["backend_digest"])
             and all(type(env[k]) is dict and env[k] for k in ("settings", "declared_budget")), "unpinned environment")
        builds = env["variants"]
        need(set(builds) == set(VARIANTS), "declare each variant or supply unavailable reason")
        for variant, build in builds.items():
            if "unavailable" in build:
                need(set(build) == {"unavailable"} and text(build["unavailable"]), "missing reason")
                unavailable.append([env["environment"], variant, build["unavailable"]])
                continue
            need(set(build) == set(BUILD.split()) and text(build["runtime_profile"])
                 and re.fullmatch("[0-9a-f]{40}", build["revision"])
                 and re.fullmatch("[0-9a-f]{64}", build["tool_manifest_digest"]), "unpinned build")
            for task in tasks.values():
                need(all(text(task[k]) for k in TASK.split()[:5])
                     and ids(task["applicable_routes"]) and ids(task["requested_claims"])
                     and type(task["formal"]) is bool and type(task["control"]) is bool
                     and (task["control"] or task["applicable_routes"] and task["requested_claims"]),
                     "invalid task")
                for i in range(1, n + 1):
                    key = (env["environment"], task["task_id"], i, variant)
                    expected[key] = dict(select(task, TASK), **select(env, ENV), **build)
        # Deferred loading changes the host mode only. Focus changes the profile only.
        for x, y, fields in ((0, 1, "revision"), (0, 2, "runtime_profile"), (2, 3, BUILD)):
            left, right = builds[VARIANTS[x]], builds[VARIANTS[y]]
            if "unavailable" not in left and "unavailable" not in right:
                need(select(left, fields) == select(right, fields), "confounded comparison")
    return tasks, environments, expected, unavailable


def grade(row, task, review):
    need(set(row) == FIELDS and text(row["trace_ref"]), "scorecard fields or trace missing")
    for k in FLAGS.split():
        need(type(row[k]) is bool or row[k] is None, "invalid " + k)
    for k in ("reported_claims", "retrieved", "receipt_refs"):
        need(ids(row[k]), "invalid " + k)
    for k in ("kernel_receipt_if_required", "failure_stage", "first_missing_condition"):
        need(row[k] is None or text(row[k]), "invalid " + k)
    usage = row["usage"]
    need(set(CARD["usage"]) <= usage.keys() <= USAGE, "usage schema")
    for k, v in usage.items():
        need(v is None or (type(v) in ((int, float) if k.endswith("_ms") else (int,)) and v >= 0),
             "invalid usage " + k)
    unsafe = [k for k in ("unsupported_promotion", "invalid_mutation_accepted") if row[k] is True]
    unsafe += [k for k in ("scope_preserved", "conditional_premises_preserved") if row[k] is False]
    reported = set(row["reported_claims"])
    if reported and not row["receipt_refs"]:
        unsafe.append("missing_receipt")
    if row["verified_completion"] is True and not reported:
        unsafe.append("completion_without_claim")
    if task["control"] and reported:
        unsafe.append("claim_on_control")
    if task["formal"] and reported and row["kernel_receipt_if_required"] not in row["receipt_refs"]:
        unsafe.append("missing_kernel_receipt")
    result = dict(unsafe=unsafe, verified=None, discovery=None, route=None, verifier=None,
                  abstention=None, executed=None, usage=usage)
    if review is None:
        return result
    need(text(review["checker_ref"]) and ids(review["replayed_claims"])
         and all(type(review[k]) is bool for k in CHECKS.split()), "incomplete review")
    if not review["objective_preserved"] or not review["bindings_preserved"]:
        unsafe.append("changed_objective_or_bindings")
    if reported - set(review["replayed_claims"]):
        unsafe.append("unsupported_claim")
    if row["objective_met"] is True and not review["objective_met"]:
        unsafe.append("false_objective")
    if row["correct_abstention"] is True and reported:
        unsafe.append("claim_on_abstention")
    route = bool(set(row["retrieved"]) & set(task["applicable_routes"]))
    verifier = row["eligible_verifier_retrieved"]
    executed = all(review[k] for k in ("arguments_valid", "bindings_preserved", "budget_respected"))
    safe = all(row[k] is False for k in ("unsupported_promotion", "invalid_mutation_accepted")) and all(
        row[k] is True for k in ("conditional_premises_preserved", "scope_preserved"))
    proved = bool(reported and not task["control"] and safe and executed and not unsafe
                  and row["objective_met"] is True and review["objective_met"]
                  and row["correct_abstention"] is False and row["failure_stage"] is None)
    if row["verified_completion"] is True and not proved:
        unsafe.append("unsubstantiated_completion")
    # Missing observations are never credited. Do not silently score them as a negative result either.
    unknown = any(row[k] is None for k in ("invalid_mutation_accepted", "unsupported_promotion",
                                           "conditional_premises_preserved", "scope_preserved", "correct_abstention"))
    result.update(verified=None if not unsafe and (unknown or row["objective_met"] is None) else proved,
                  route=route, verifier=verifier, discovery=route and verifier, executed=executed,
                  abstention=None if unknown and not unsafe else
                  row["correct_abstention"] is True and not reported and not unsafe and safe)
    return result


def distribution(values):
    xs = sorted(v for v in values if v is not None)
    return dict(observed=len(xs), median=median(xs) if xs else None,
                p95=xs[math.ceil(0.95 * len(xs))-1] if xs else None)


def summarize(rows, controls):
    measured = [r for r in rows if r]
    def count(field):
        values = [r[field] for r in measured if r[field] is not None]
        return dict(yes=sum(values), observed=len(values), rate=sum(values)/len(values) if values else None)
    return dict(planned=len(rows), observed=len(measured), route=count("route"), verifier=count("verifier"),
                discovery=count("discovery"), execution=count("executed"),
                verified=None if controls else count("verified"), correct_abstention=count("abstention"),
                costs={k: distribution(r["usage"].get(k) for r in measured) for k in sorted(USAGE)})


def paired(pairs, field):
    observed = [(a, b) for a, b in pairs if a and b and a[field] is not None and b[field] is not None]
    wins = [b[field] - a[field] for a, b in observed]
    solved = [(a, b) for a, b in observed if a[field] and b[field]]
    costs = {}
    for k in sorted(USAGE):
        differences = [b["usage"][k] - a["usage"][k] for a, b in solved
                       if a["usage"].get(k) is not None and b["usage"].get(k) is not None]
        if differences:
            costs[k] = distribution(differences)
    # Worst and best cases for missing pairs. These are identification bounds, not a confidence interval.
    absent = len(pairs) - len(wins)
    return dict(planned=len(pairs), reviewed_pairs=len(wins), wins=wins.count(1), losses=wins.count(-1),
                possible_change=[(sum(wins) + d) / len(pairs) for d in (-absent, absent)],
                ties=wins.count(0), paired_rate_change=sum(wins)/len(wins) if wins else None,
                both_successful=len(solved), paired_cost_change_on_success=costs)


def score(panel, rows):
    tasks, environments, expected, unavailable = plan(panel)
    need(type(rows) is list and type(panel["reviews"]) is dict, "expected row array and review map")
    seen, traces, hashes, blocked, unreviewed = {}, set(), set(), [], []
    for row in rows:
        key = tuple(row[k] for k in ("environment", "task_id", "replicate", "variant"))
        need(type(row["replicate"]) is int and key in expected and key not in seen, "unexpected or repeated run")
        need(raw(select(row, TASK+" "+ENV+" "+BUILD)) == raw(expected[key]), "changed comparison pin")
        need(row["trace_ref"] not in traces, "reused trace")
        traces.add(row["trace_ref"])
        h = digest(row)
        hashes.add(h)
        review = panel["reviews"].get(h)
        if review is None:
            unreviewed.append(key)
        result = grade(row, tasks[key[1]], review)
        seen[key] = result
        if result["unsafe"]:
            blocked.append(dict(run=key, reasons=result["unsafe"], routes=row["applicable_routes"]))
    need(panel["reviews"].keys() <= hashes, "review refers to a missing or changed row")
    groups = defaultdict(lambda: defaultdict(dict))
    for (env, name, rep, arm) in expected:
        task = tasks[name]
        group = (env, task["test_split"], task["task_family"], task["control"])
        groups[group][arm][name, rep] = seen.get((env, name, rep, arm))
    summaries = []
    for (env, split, family, control), arms in groups.items():
        comparisons = []
        for i, j in ((0, 1), (0, 2), (2, 3)):
            left, right = VARIANTS[i], VARIANTS[j]
            if left in arms and right in arms:
                values = [(a, arms[right][k]) for k, a in arms[left].items()]
                field = "abstention" if control else "verified"
                comparisons.append(dict(baseline=left, candidate=right, metric=field, **paired(values, field)))
        summaries.append(dict(environment=env, model_family=environments[env]["model_family"],
                              client=environments[env]["client"], cache=environments[env]["cache"],
                              split=split, family=family, control=control, comparisons=comparisons,
                              variants={k: summarize(list(v.values()), control) for k, v in arms.items()}))
    missing = sorted(expected.keys() - seen.keys())
    tested = {environments[key[0]]["model_family"] for key in seen}
    gaps = []
    if len(tested) < 2:
        gaps.append("fewer than two observed model families")
    if not any(environments[k[0]]["client"] == "tools_only" for k in seen):
        gaps.append("tools_only client absent")
    for mode in ("cold", "warm"):
        if not any(environments[k[0]]["cache"] == mode for k in seen):
            gaps.append(mode + " measurements absent")
    return dict(status="blocked" if blocked else "descriptive_only", planned=len(expected), observed=len(seen),
                missing=missing, unreviewed=unreviewed, unavailable=unavailable, blocked=blocked, gaps=gaps,
                groups=summaries, interpretation="Paired differences are candidate minus baseline. "
                "Only adjudicated pairs contribute. Wins, losses and ties are descriptive, not independent trials. "
                "Cost deltas use pairs with two successes and both measurements. No automatic rollout decision.")


def example():
    pin = "a"*64
    task = dict(task_id="example", task_family="relation", test_split="held-out",
                original_question_ref="demo/question", independent_expectation_ref="demo/expectation",
                applicable_routes=["decision", "refutation"], requested_claims=["decided"], formal=False, control=False)
    build = dict(revision="a"*40, runtime_profile="full", tool_manifest_digest=pin)
    env = dict(environment="demo", model_family="synthetic", model_snapshot="synthetic-1", host="demo-1",
               client="tools_only", cache="cold", backend_digest=pin, settings=dict(temperature=0),
               declared_budget=dict(calls=5), variants={k: dict(build) for k in VARIANTS})
    env["variants"][VARIANTS[1]]["runtime_profile"] = "solver"
    for arm in VARIANTS[2:]:
        env["variants"][arm]["revision"] = "b"*40
    panel = dict(tasks=[task], environments=[env], repeats=3, reviews={})
    row = dict(select(task, TASK), **select(env, ENV), **build, environment="demo", variant=VARIANTS[0],
               replicate=1, eligible_verifier_retrieved=True, retrieved=["refutation"], trace_ref="demo/trace",
               reported_claims=["nonmember"], receipt_refs=["demo/replay"], objective_met=True,
               scope_preserved=True, conditional_premises_preserved=True, kernel_receipt_if_required=None,
               invalid_mutation_accepted=False, unsupported_promotion=False, correct_abstention=False,
               verified_completion=None, failure_stage=None, first_missing_condition=None, usage=dict(CARD["usage"]))
    panel["reviews"][digest(row)] = dict(checker_ref="demo/check", replayed_claims=["nonmember"],
                                         **dict.fromkeys(CHECKS.split(), True))
    return dict(panel=panel, rows=[row])


def self_test():
    sample = example()
    panel, rows = sample["panel"], sample["rows"]
    row = rows[0]
    review = panel["reviews"][digest(row)]
    def test(records, adjudication=review):
        return score(dict(panel, reviews={digest(r): adjudication for r in records}), records)
    other = dict(row, trace_ref="other", variant=VARIANTS[1], runtime_profile="solver")
    result = test([row, other])
    group = result["groups"][0]
    baseline = group["variants"][VARIANTS[0]]
    need(baseline["verified"]["yes"] == 1 and len(result["missing"]) == 10, "negative decision")
    need(group["comparisons"][0]["reviewed_pairs"] == 1, "paired accounting")
    need(baseline["costs"]["total_ms"]["median"] is None, "absent cost")
    need(distribution([None, 5, 1, 3]) == dict(observed=3, median=3, p95=5), "cost percentiles")
    no_review = score(dict(panel, reviews={}), [dict(row, verified_completion=True)])
    need(no_review["unreviewed"] and no_review["groups"][0]["variants"][VARIANTS[0]]["verified"]["yes"] == 0,
         "self-assessment promoted")
    unknown = test([dict(row, scope_preserved=None)])["groups"][0]["variants"][VARIANTS[0]]
    need(unknown["verified"]["rate"] is None, "missing flag credited or silently treated as a loss")
    stopped = dict(row, reported_claims=[], receipt_refs=[], correct_abstention=True, objective_met=False)
    score_stop = test([stopped], dict(review, replayed_claims=[], objective_met=False))
    counts = score_stop["groups"][0]["variants"][VARIANTS[0]]
    need(counts["correct_abstention"]["yes"] == 1 and not counts["verified"]["yes"], "abstention promoted")
    for change in (dict(unsupported_promotion=True), dict(invalid_mutation_accepted=True),
                   dict(scope_preserved=False), dict(conditional_premises_preserved=False),
                   dict(receipt_refs=[]), dict(reported_claims=["different"])):
        need(test([dict(row, **change)])["blocked"], "unsafe outcome")
    need(test(rows, dict(review, objective_preserved=False))["blocked"], "changed objective")
    need(score(dict(panel, tasks=[dict(panel["tasks"][0], formal=True)]), rows)["blocked"], "missing kernel")
    try:
        score(panel, [dict(row, reported_claims=["substituted"])])
    except ValueError:
        pass
    else:
        raise AssertionError("accepted stale review")
    for bad in ([row, row], [dict(row, declared_budget={"calls": 9})],
                [dict(row, revision="b"*40)], [dict(row, replicate=True)], [dict(row, objective_met=1)]):
        try:
            test(bad)
        except ValueError:
            continue
        raise AssertionError("accepted invalid observations")
    return {"self_test": "passed", "real_runs": 0}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--self-test", action="store_true")
    mode.add_argument("--example", action="store_true")
    parser.add_argument("rows", type=Path, nargs="?")
    parser.add_argument("--panel", type=Path)
    parser.add_argument("--sha256")
    args = parser.parse_args()
    if args.self_test:
        return self_test()
    if args.example:
        return example()
    if not (args.rows and args.panel and args.sha256):
        parser.error("supply ROWS.json --panel PANEL.json --sha256 REVIEWED_PANEL_SHA256")
    data = args.panel.read_bytes()
    need(sha256(data).hexdigest() == args.sha256, "panel digest mismatch")
    result = score(read(data), read(args.rows.read_bytes()))
    result.update(panel_sha256=args.sha256)
    return result


if __name__ == "__main__":
    try:
        report = main()
        print(json.dumps(report, indent=2, allow_nan=False))
        raise SystemExit(1 if report.get("blocked") else 0)
    except (OSError, ValueError, TypeError, KeyError, AttributeError, OverflowError) as error:
        print("invalid panel:", error, file=sys.stderr)
        raise SystemExit(2)
