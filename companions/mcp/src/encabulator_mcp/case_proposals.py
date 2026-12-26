"""Finite research proposals with an independent, input-bound replay before delivery."""
from typing import Any, Literal

from . import limits, linear, research_math
from .failures import Code, ToolFailure
from .registry import ROOT, tool

Adapter = Literal["recurrence_route", "operator_words", "law_min_support", "distinguish_models",
                  "graph_chain_translate", "prime_transfer", "disjoint_translate_rank",
                  "integer_sum_window", "graph_periods", "signed_cubical_trace", "laurent_product",
                  "joint_face_cancellation", "descent_witness", "support_enlargement", "cubical_lift",
                  "reduction_obligations", "gain_exclusion", "simultaneous_lifts", "flag_descent"]
_DISCOVERY = ROOT / "companions/discovery"


def _stages(rc, sequence):
    """Reuse the bounded Rust bridge with a shared work budget and no client file paths."""
    check = rc.load_module("_stage_replay", ROOT / "verification/check_enlargement.py")
    stages = sequence["stages"]
    if not isinstance(stages, list) or not 1 <= len(stages) <= 16:
        research_math._limit("Inline support enlargement accepts one to sixteen stages")
    certs = []
    remaining = 30_000_000_000
    for stage in stages:
        check.stage_data(stage)
        if remaining <= 0:
            research_math._limit("Stage work exhausted")
        request = dict(S=stage["S"], T=stage["T"], detail=True, work=remaining)
        out = linear._call("reduce", request)
        if "certificate" not in out:
            research_math._limit("Stage certificate requires offline delivery")
        remaining -= out["work"]
        certs.append(out["certificate"])
        if sequence["stop_on_success"] and out["residual_dimension"] == 0:
            break
    return {"certificates": certs}


def _produce(rc, name, goal, seeds, source_revision):
    def module(key):
        return rc.load_module("_proposal_" + key, _DISCOVERY / (key + ".py"))

    if name != "reduction_obligations" and (seeds is not None or source_revision is not None):
        raise ToolFailure(Code.INVALID, "Only reduction_obligations takes seeds and source_revision")
    if name == "reduction_obligations":
        return module("induction").extract(seeds, source_revision), None
    if name in ("gain_exclusion", "simultaneous_lifts", "flag_descent"):
        evidence = rc.ADAPTERS[name].try_propose(goal)
        return evidence, None if evidence is not None else {"reason": "bounded search open"}
    if name == "recurrence_route":
        route = module("recurrence_route").propose(goal)
        return route.pop("evidence", None), route
    if name in ("operator_words", "law_min_support", "distinguish_models"):
        return module("law_support" if name == "law_min_support" else name).propose(goal), None
    if name in ("graph_chain_translate", "prime_transfer"):
        producer = module("graph_chain" if name == "graph_chain_translate" else name)
        return producer.solve(goal)[0], None
    if name == "disjoint_translate_rank":
        if goal.get("mode") != "rank_only" or {"witness", "dependence"} & goal.keys():
            raise ToolFailure(Code.INVALID, "Supply the rank_only goal and separate the witnesses")
        for key in ("A", "T"):
            doc = goal[key]
            if max(doc["rows"], doc["columns"]) > 512:
                research_math._limit("Translate search exceeds 512 rows or columns")
            linear._checker().Matrix(doc)
        case, _ = module("translate_rank").propose(goal["A"], goal["T"], goal["n"], goal["inputs"])
        return {key: case[key] for key in ("witness", "dependence") if key in case}, None
    if name == "joint_face_cancellation":
        return {}, None
    if name in ("support_enlargement", "cubical_lift"):
        sequence = goal
        if name == "cubical_lift":
            lift = rc.load_module("_lift_operands", ROOT / "verification/check_cubical_lift.py")
            sequence, _ = lift.operands(goal)
            research_math._preflight(sequence)
        return _stages(rc, sequence), None
    if name in ("integer_sum_window", "graph_periods", "signed_cubical_trace", "laurent_product", "descent_witness"):
        return rc.ADAPTERS[name].propose(goal, {}, {}), None
    raise ToolFailure(Code.INVALID, "Unknown proposal. Inspect case_adapters for replay-only operations.")


@tool
def case_propose(adapter: Adapter, goal: dict[str, Any], seeds: list[dict[str, Any]] | None = None,
                 source_revision: str | None = None) -> dict:
    """Construct and independently check finite evidence for one research goal.
    Use case_adapters for goal fields. For reduction_obligations include consecutive seeds and the source SHA.
    Support enlargement and cubical lifts use native batch reduction. A finite fit does not prove a universal law.
    Inspect assumptions before sending evidence and the original goal to case_replay.
    """
    rc = research_math._engine()
    try:
        research_math._preflight([goal, seeds])
        node = dict(id="proposal", adapter=adapter, goal=goal, evidence={})
        research_math._prepare(rc, node)
        evidence, route = _produce(rc, adapter, goal, seeds, source_revision)
        if evidence is None:
            return dict(status="open", adapter=adapter, checked=False, route=route)
        node["evidence"] = evidence
        research_math._preflight(node)
        try:
            conclusion, assumptions, work = rc.ADAPTERS[adapter].check(goal, evidence, {}, {}, {})
        except rc.Rejected as error:
            raise ToolFailure(Code.REJECTED, str(error)) from None
        answer = dict(status="checked", adapter=adapter, checked=True, conclusion=conclusion,
                      assumptions=assumptions, work=work, evidence=evidence)
        if route is not None:
            answer["route"] = route
        # The caller must explicitly authorize assumptions on replay, never infer them from the proof.
        node["allowed_assumptions"] = assumptions
        size = limits.call_bytes("case_replay", dict(nodes=[node], requested=None, max_work=100_000))
        if (size > limits.REQUEST_LIMIT or work > 100_000 or
                len(limits.encode(evidence)) > limits.DETAIL_LIMIT or limits.result_bytes(answer) > limits.RESULT_LIMIT):
            del answer["evidence"]
            answer["evidence_sha256"] = rc.sha256(rc.canonical(evidence))
            answer["delivery"] = {"status": "offline", "replay_bytes": size, "route": research_math._OFFLINE}
        else:
            answer["delivery"] = {"status": "inline", "replay_bytes": size}
        return answer
    except ToolFailure:
        raise
    except (rc.Unavailable, ImportError, OSError) as exc:
        raise ToolFailure(Code.UNAVAILABLE, str(exc)) from None
    except (ValueError, KeyError, TypeError, IndexError, AttributeError, ArithmeticError) as exc:
        raise ToolFailure(Code.INVALID, str(exc)) from None


EXAMPLES = {"case_propose": {"adapter": "recurrence_route", "goal": {
    "format": "encabulator/recurrence-route-problem-v1", "scope": "given_initial_state",
    "degree_cap": 2, "model": {"matrix": [["2", "0"], ["0", "3"]], "output": ["1", "1"],
                               "initial": ["1", "0"]}, "stored": [["-5", "1"]]}}}
