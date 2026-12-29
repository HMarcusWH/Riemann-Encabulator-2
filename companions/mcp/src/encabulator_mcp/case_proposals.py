"""Finite research proposals with an independent, input-bound replay before delivery."""
from typing import Any, Literal

from . import limits, research_math
from .failures import Code, ToolFailure
from .registry import ROOT, tool

Adapter = Literal["recurrence_route", "operator_words", "law_min_support", "distinguish_models",
                  "graph_chain_translate", "prime_transfer", "disjoint_translate_rank",
                  "integer_sum_window", "graph_periods", "signed_cubical_trace", "laurent_product",
                  "joint_face_cancellation", "descent_witness", "support_enlargement", "cubical_lift",
                  "reduction_obligations", "gain_exclusion", "simultaneous_lifts", "flag_descent", "trace_recurrence"]
_DISCOVERY = ROOT / "companions/discovery"


_CLI = ("-m encabulator_mcp._engine.companions.discovery.case_producers" if ROOT.name == "_engine"
        else "companions/discovery/case_producers.py")
OFFLINE = (f"python3 -IB {_CLI} --request REQUEST.json --request-sha256 REQUEST_SHA256 "
           "--sha256 EVIDENCE_SHA256 --out EVIDENCE.json")


@tool
def case_propose(adapter: Adapter, goal: dict[str, Any], seeds: list[dict[str, Any]] | None = None,
                 source_revision: str | None = None) -> dict:
    """Construct and independently check finite evidence for one research goal.
    Use case_adapters for goal fields. For reduction_obligations include consecutive seeds and the source SHA.
    Support enlargement and cubical lifts use native batch reduction. A finite fit does not prove a universal law.
    For offline delivery save the original arguments as REQUEST.json and use delivery.route.
    Inspect assumptions before sending evidence and the original goal to case_replay.
    """
    rc = research_math._engine()
    try:
        research_math._preflight([goal, seeds])
        node = dict(id="proposal", adapter=adapter, goal=goal, evidence={})
        research_math._prepare(rc, node)
        producers = rc.load_module("_case_producers", _DISCOVERY / "case_producers.py")
        request = producers.request(adapter, goal, dict(seeds=seeds, source_revision=source_revision))
        meter = {}
        evidence, route = producers.produce(rc, request, preflight=research_math._preflight, meter=meter)
        if evidence is None:
            return dict(status="open", adapter=adapter, checked=False, route=route,
                        effort=rc.effort(adapter, None, meter))
        node["evidence"] = evidence
        research_math._preflight(node)
        try:
            conclusion, assumptions, work = rc.ADAPTERS[adapter].check(goal, evidence, {}, {}, {})
        except rc.Rejected as error:
            raise ToolFailure(Code.REJECTED, str(error)) from None
        answer = dict(status="checked", adapter=adapter, checked=True, conclusion=conclusion,
                      assumptions=assumptions, work=work, evidence=evidence, effort=rc.effort(adapter, conclusion, meter))
        if route is not None:
            answer["route"] = route
        # The caller must explicitly authorize assumptions on replay, never infer them from the proof.
        node["allowed_assumptions"] = assumptions
        replay = dict(nodes=[node], requested=None, max_work=100_000)
        sizes, blocked = limits.replay_budget("case_replay", replay)
        size = sizes["worker_bytes"]
        answer["delivery"] = {"status": "inline", "replay_bytes": size}
        if (blocked or work > 100_000 or
                len(limits.encode(evidence)) > limits.DETAIL_LIMIT or limits.result_bytes(answer) > limits.RESULT_LIMIT):
            del answer["evidence"]
            answer["evidence_sha256"] = rc.sha256(rc.canonical(evidence))
            digest = rc.sha256(rc.canonical(request))
            command = OFFLINE.replace("REQUEST_SHA256", digest).replace("EVIDENCE_SHA256", answer["evidence_sha256"])
            sizes.update(route=command, replay_sha256=rc.sha256(rc.canonical(replay)))
            answer["delivery"] = {"status": "offline", "replay_bytes": size, "request_sha256": digest,
                                  "route": command, "transport": sizes}
            if limits.result_bytes(answer) > limits.RESULT_LIMIT:
                del answer["delivery"]["transport"]
        return answer
    except research_math._CaseLimit as exc:
        raise ToolFailure(Code.LIMIT, f"{exc.reason}. No checked proposal was delivered. "
                          "Offline recovery requires the request and evidence digests of a checked proposal.") from exc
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
