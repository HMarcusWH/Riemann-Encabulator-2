"""Issue #63. A stateless goal front end and independent replay of native results."""
import json
from typing import Annotated, Any, Literal

from pydantic import ConfigDict, Field, with_config
from typing_extensions import TypedDict

from .bridge import native
from .batches import batched, proposal_cache, shared_import
from .failures import Code, ToolFailure
from .limits import call_bytes, decode, encode, offline, replay_budget, REQUEST_LIMIT, result_bytes, RESULT_LIMIT
from .registry import ROOT, tool
from .research_math import Objective, _CaseLimit, _engine, _preflight, solver_preflight

OPTIONAL = dict.fromkeys(("goal_plan", "goal_solve"), "native solver")
BASE = ROOT / "companions/solver"
OFFLINE_ROUTES = {
    "goal_plan": "encabulator-solver plan --request REQUEST.json",
    "goal_solve": "encabulator-solver solve --request REQUEST.json --out NEW",
}
EXAMPLES = dict.fromkeys(OPTIONAL, json.loads((BASE / "examples/request.json").read_bytes()))


@with_config(ConfigDict(strict=True, extra="forbid"))
class Limits(TypedDict):
    construct_work: Annotated[int, Field(ge=1, le=10_000_000)]
    replay_work: Annotated[int, Field(ge=1, le=100_000)]
    max_bits: Annotated[int, Field(ge=1, le=65536)]
    max_attempts: Annotated[int, Field(ge=1, le=32)]


def describe(kind):
    entries = [r for r in json.loads((BASE / "data/catalogue.json").read_bytes())["routes"]
               if r["goal"] == kind]
    if not entries:
        return None
    samples = {}
    for entry in entries:
        # Only the static registry supplies filenames.
        sample = BASE / "examples" / entry["family"] / (entry["id"] + ".json")
        if sample.is_file():
            samples[entry["id"]] = json.loads(sample.read_bytes())
    expected = json.loads((BASE / "data/expected.json").read_bytes())
    objectives = {e["id"]:dict(scope=e["scope"],conclusion=expected[e["id"]],allowed_assumptions=[])
                  for e in entries if e["id"] in samples}
    extra = {}
    if entries[0]["family"] == "calculus":
        row = json.loads((BASE / "data/calculus.json").read_bytes())["operations"][kind]
        extra.update(schema=row["schema"], variants=row["variants"])
    return {**extra, "kind":kind, "adapter":entries[0]["adapter"], "providers":entries, "examples":samples,
            "example_objectives":objectives}


def _verify(checker, args, reply, op, *, include_transport=False):
    goal, objective = args["goal"], args["objective"]
    limits = args["limits"]
    entry = checker.provider(goal)
    need = checker.need
    need(checker.digest(goal) == reply["goal_sha256"] and checker.digest(objective) == reply["objective_sha256"]
         and entry["scope"] == objective["scope"] == reply["scope"], "request or scope changed")
    search = goal["kind"] == "chain.exact" and "method" not in goal
    need(not search or args["mode"] == "auto", "missing exactness method")
    fallback = search and limits["max_attempts"] >= 2
    floor = 0
    trace = [{"stage": "construct", "route": "minor_pair", "reason": "inconclusive"}]
    has_trace = "trace" in reply
    extra_trace = " trace" if has_trace else ""
    if has_trace:
        need(op == "solve" and entry["id"] == "minor_pair" and "shape" in goal and reply["trace"] == trace,
             "unbound construction trace")
    if reply["status"] == "open":
        checker.exact(reply, "status goal_sha256 objective_sha256 scope objective_met missing reason" + extra_trace)
        if reply["reason"] == "inconclusive":
            need(op == "solve" and reply["objective_met"] is False and reply["missing"] == ["gap_witness"]
                 and entry["id"] == "minor_pair" and not fallback, "bad fallback")
            return
        need(not has_trace or (fallback and reply["missing"] in (["construct"], ["check_leaf"])),
             "unexpected fallback trace")
        need(op == "solve" and reply["objective_met"] is False and reply["reason"] == "budget"
             and reply["missing"] in (["compile_union"], ["construct"], ["check_leaf"]), "invalid open result")
        return
    if op == "plan":
        routes = reply["routes"]
        need(reply["status"] == "planned" and len(routes) == 1 + int(fallback), "invalid preflight")
        route = routes[0]["route"]
    else:
        route = reply["route"]
    checker.provider(goal, route)
    if search:
        need(route == "minor_pair" or (op == "solve" and fallback and route == "gap_witness"), "unplanned fallback")
    if entry["family"] == "relation":
        keys, A, _, floor = checker.compile_rows(goal, limits["max_bits"])
        need(floor <= limits["construct_work"], "construction exceeded budget")
        need(route == checker.select_relation(goal, A, args["mode"]), "ineligible solver route")
        if op == "plan":
            need(reply["shape"] == {"rows":len(keys),"columns":A["columns"],"entries":len(A["entries"])},
                 "preflight shape changed")
    if op == "plan":
        extra = ""
        if args["mode"]=="auto":
            budget = dict(compiled=floor, construct_remaining=limits["construct_work"]-floor,
                          replay_reserved=limits["replay_work"], attempt_limit=limits["max_attempts"])
            need(checker.raw(reply["budget"]) == checker.raw(budget), "budget reservation changed")
            extra = " budget"
        if entry["family"] == "relation":
            checker.exact(reply, "status goal_sha256 objective_sha256 scope routes shape" + extra)
            eligibility, steps = "eligible", ["compile_union","check_leaf","check_original_blocks"]
        else:
            checker.exact(reply, "status goal_sha256 objective_sha256 scope routes prerequisites" + extra)
            need(reply["prerequisites"] == entry["prerequisites"], "stale provider prerequisites")
            eligibility, steps = "unknown", ["validate_domain","construct","replay_source"]
        planned = [dict(route=route,applicability=eligibility,obligations=steps)]
        if fallback:
            planned.append(dict(planned[0],route="gap_witness"))
        need(routes == planned, "invalid plan obligations")
        return
    need(not has_trace or (fallback and route == "gap_witness"), "unexpected fallback trace")
    checker.exact(reply, "status goal_sha256 objective_sha256 scope route conclusion objective_met delivery evidence"
                  + extra_trace)
    need(reply["status"] == "checked" and reply["delivery"] == {"status":"inline"}, "unknown delivery")
    evidence = reply["evidence"]
    if entry["family"] != "relation":
        need(route == evidence["result"]["route"], "route differs from evidence")
    try:
        conclusion, cost = checker.check(goal, evidence, limits["max_bits"],
                                         max_work=limits["replay_work"])
    except checker.ReplayLimit as exc:
        raise ToolFailure(Code.LIMIT, str(exc)) from exc
    need(checker.raw(conclusion) == checker.raw(reply["conclusion"]), "claimed answer differs from replay")
    met = all(k in conclusion and checker.raw(conclusion[k]) == checker.raw(v)
              for k,v in objective["conclusion"].items())
    if conclusion.get("type") == "spectral.flow" and conclusion.get("op") == "bracket":
        met = met and all(conclusion[k] is not None for k in ("existence", "unique")
                          if k in objective["conclusion"])
    if conclusion.get("assessment") in ("conditional", "unresolved"):
        want = objective["conclusion"]
        met = met and want.get("assessment") == conclusion["assessment"]
        if conclusion["assessment"] == "conditional":
            met = met and checker.raw(want.get("obligations")) == checker.raw(conclusion["obligations"])
    need(met is reply["objective_met"], "objective was not evaluated on checked facts")
    node = dict(id="root", adapter=entry["adapter"], adapter_version=1, goal=goal, evidence=evidence,
                expected_goal_sha256=reply["goal_sha256"], parents=[], expected_parents=[],
                objective=objective, allowed_assumptions=[])
    replay = dict(nodes=[node], requested=["root"], max_work=limits["replay_work"])
    _preflight(replay)
    if cost > limits["replay_work"]:
        raise ToolFailure(Code.LIMIT, "Independent replay exceeded the requested work budget")
    sizes, blocked = replay_budget("case_replay", replay, REQUEST_LIMIT)
    recipe = OFFLINE_ROUTES["goal_solve"]
    full = reply
    if include_transport:
        sizes.update(route=recipe, replay_sha256=checker.digest(replay))
        full = dict(reply, delivery=dict(reply["delivery"], transport=sizes))
    output = result_bytes(full)
    if blocked is None and output <= RESULT_LIMIT:
        return full if include_transport else None
    # Only the checker constructs a summary, after verifying the complete
    # evidence and the objective. Reproduction has no remote handle or state.
    constraint = blocked or ("result_limit", output, RESULT_LIMIT)
    summary = {k:reply[k] for k in ("status", "route", "scope", "goal_sha256",
                                   "objective_sha256", "objective_met")}
    if has_trace:
        summary["trace"] = reply["trace"]
    summary.update(delivery=offline(*constraint, route=recipe),
                   request_sha256=checker.digest(args), answer_sha256=checker.digest(reply),
                   evidence_sha256=checker.digest(evidence), conclusion_sha256=checker.digest(conclusion))
    if not include_transport:
        sizes.update(route=recipe, replay_sha256=checker.digest(replay))
    summary["delivery"]["transport"] = sizes
    if result_bytes(dict(summary, conclusion=conclusion)) <= 2048:
        summary["conclusion"] = conclusion
    return summary


@shared_import
def _checker():
    return _engine().load_module("_solver_checker", ROOT / "verification/check_solver.py")


def _execute(op, goal, objective, mode, limits, *, include_transport=False):
    args = dict(goal=goal, objective=objective, mode=mode, limits=limits)
    try:
        _preflight(args)
        solver_preflight(goal)
    except _CaseLimit as exc:
        raise exc.for_route(OFFLINE_ROUTES["goal_" + op]) from exc
    except (TypeError, KeyError) as exc:
        raise ToolFailure(Code.INVALID, "Malformed input during allocation preflight") from exc
    checker = _checker()
    try:
        provider = checker.provider(goal)
        if provider["scope"] != objective["scope"] or objective["allowed_assumptions"] or not objective["conclusion"]:
            raise ValueError("use the provider scope, a nonempty conclusion and no assumed premises")
    except (ValueError, KeyError, TypeError, AttributeError) as exc:
        raise ToolFailure(Code.INVALID, str(exc)) from exc
    # Store only immutable producer output for byte-identical complete
    # requests in this worker call. Independent replay is never skipped.
    proposals = proposal_cache() if op == "solve" else None
    key = encode(args) if proposals is not None else None
    prior = proposals.get(key) if proposals is not None else None
    try:
        answer = native("solver", op, args) if prior is None else decode(prior)
    except ToolFailure as exc:
        if exc.code == Code.FAILED and str(exc) == "Unknown native module":
            raise ToolFailure(Code.UNAVAILABLE, "Rebuild the operator-configured native binary with solver v1.") from exc
        raise
    try:
        summary = _verify(checker, args, answer, op, include_transport=include_transport)
    except _CaseLimit as exc:
        raise exc.for_route(OFFLINE_ROUTES["goal_" + op]) from exc
    except ToolFailure:
        raise
    except (FileNotFoundError, ImportError) as exc:
        raise ToolFailure(Code.UNAVAILABLE, "Independent solver checker unavailable") from exc
    except (ValueError, KeyError, TypeError, ArithmeticError, IndexError, AttributeError) as exc:
        raise ToolFailure(Code.REJECTED, str(exc)) from exc
    if proposals is not None and prior is None and answer["status"] == "checked":
        proposals[key] = encode(answer)
    return answer if summary is None else summary


@tool
def goal_plan(goal: dict[str, Any], objective: Objective, mode: Literal["direct","auto"], limits: Limits) -> dict:
    """Preflight a typed finite goal and its objective. Use case_adapters for accepted methods and examples.

    The labelled relation compiler calculates the exact shape. Domain-specific prerequisites marked
    unknown must pass during construction. A plan supplies no mathematical verdict.
    """
    return _execute("plan", goal, objective, mode, limits)


@tool
@batched
def goal_solve(goal: dict[str, Any], objective: Objective, mode: Literal["direct","auto"],
               limits: Limits, include_transport: bool = False) -> dict:
    """Construct and independently replay a finite answer in the original coordinates.

    Inspect objective_met separately. A certified obstruction may settle a decision while leaving a
    positive request unmet. For offline delivery reproduce the answer and check its digest.
    Retain the original goal, expected parents and objective for case_replay.
    Set include_transport=true for delivery.transport with replay bytes, headroom and the offline route.

    Or pass only batch, a list of 1–8 complete requests. Inspect each ordered item for result or
    failure. Limits apply separately within one worker and each item gets an equal response share.
    """
    return _execute("solve", goal, objective, mode, limits, include_transport=include_transport)
