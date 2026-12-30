"""Opt-in, non-authoritative views of results. No producer fallback.

Use the original tool arguments and a structured response. A view cannot be
used as evidence. Where the certificate is present, the actual checker runs.
Absent or offline evidence never acquires an independently replayed label.
"""

import argparse
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

from . import registry
from .failures import Code, ToolFailure
from .reading_guides import FIELDS, guide

__all__ = ["Reading", "guide", "present"]
FORMAT = "encabulator/result-reading-v1"
Digest = Annotated[str, Field(pattern="^[0-9a-f]{64}$")]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Objective(Strict):
    requested: dict | None
    met: bool | None


class References(Strict):
    encoding: Literal["sorted-json-utf8-lf"]
    arguments_sha256: Digest
    result_sha256: Digest
    evidence_sha256: Digest | None
    reported_offline_sha256: Digest | None
    evidence_location: Literal["arguments", "result", "offline", "absent"]
    persistence: Literal["caller_retained"]


class Recovery(Strict):
    instruction: str
    check: str
    requires: str
    offline_route: str | None


class Reading(Strict):
    format: Literal["encabulator/result-reading-v1"]
    view: Literal["concise", "full", "reference"]
    tool: str
    execution: Literal["completed", "open", "blocked", "failed"]
    evidence: Literal["independently_replayed", "calculation", "proposed", "reported_only",
                      "absent", "rejected"]
    claim: dict | None
    answer_to: Literal["member", "feasible", "strong_convergence", "exact", "image_member",
                       "integral_objective", "recurrence_identity", "sufficient", "consistent", "zero_gap"] | None
    answer: bool | None
    objective: Objective
    scope: str | None
    assumptions: list | None
    open_obligations: list
    delivery: Literal["inline", "offline", "summary", "absent"]
    formal: Literal["not_requested", "incomplete", "verified", "unknown"]
    next_action: str
    recovery: Recovery | None
    missing_input: list[str]
    automatic_retry: Literal[False]
    references: References
    original: dict | None


def require(ok, message="inconsistent or incomplete receipt"):
    if not ok:
        raise ValueError(message)


def raw(obj):
    return (json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"),
                       allow_nan=False) + "\n").encode()


def digest(obj):
    return sha256(raw(obj)).hexdigest()


def same(actual, expected):
    require(raw(actual) == raw(expected), "response differs from replay")


def pin(value):
    require(type(value) is str and re.fullmatch("[0-9a-f]{64}", value))
    return value


def fact(claim):
    """Return only explicit answers to the mathematical predicate."""
    for name in ("member", "feasible", "strong_convergence", "exact", "image_member"):
        if type(claim.get(name)) is bool:
            return (name, claim[name])
    return None


def verified(out, claim, scope, *, answer=None, assumptions=None, obligations=None):
    require(type(claim) is dict)
    predicate, polarity = answer or (None, None)
    out.update(execution="completed", evidence="independently_replayed", claim=claim,
               scope=scope, answer_to=predicate, answer=polarity,
               assumptions=[] if assumptions is None else assumptions,
               open_obligations=[] if obligations is None else obligations, delivery="inline",
               next_action="report_scoped_result")
    if out["assumptions"] or out["open_obligations"]:
        out["next_action"] = "resolve_outstanding_premises"
    elif polarity is False:
        out["next_action"] = "report_negative_answer"


def pending(out, missing, step, delivery="absent"):
    require(type(missing) is list)
    out.update(execution="open", evidence="absent", delivery=delivery, open_obligations=missing,
               next_action=step)


def offline(out, r, name, key):
    # Report the original digest in its original encoding, separately from
    # the canonical JSON identities computed for this presentation.
    require(r["delivery"]["status"] == "offline" and name not in r)
    out.update(execution="blocked", evidence="reported_only", delivery="offline",
               next_action="obtain_original_evidence", missing_input=[name])
    out["references"].update(evidence_location="offline")
    if key in r:
        out["references"]["reported_offline_sha256"] = pin(r[key])


def reference(out, obj, where):
    require(type(obj) in (dict, list))
    out["references"].update(evidence_location=where, evidence_sha256=digest(obj))


def goal(out, a, r):
    from . import solver
    solver._preflight(a)
    solver.solver_preflight(a["goal"])
    api = solver._checker()
    o = a["objective"]
    require(o["allowed_assumptions"] == [] and o["conclusion"] and
            o["scope"] == r["scope"] == api.provider(a["goal"])["scope"])
    out["objective"]["requested"] = o
    out["scope"] = o["scope"]
    if r.get("delivery", {}).get("status") == "offline":
        require(out["tool"] == "goal_solve" and r["status"] == "checked")
        require(r["objective_sha256"] == api.digest(o) and r["goal_sha256"] == api.digest(a["goal"])
                and r["request_sha256"] == api.digest(a))
        for key in ("answer_sha256", "conclusion_sha256", "evidence_sha256"):
            pin(r[key])
        if "conclusion" in r:
            require(r["conclusion_sha256"] == api.digest(r["conclusion"]))
        return offline(out, r, "evidence", "evidence_sha256")
    op = "solve" if out["tool"] == "goal_solve" else "plan"
    solver._verify(api, a, r, op)
    if op == "plan":
        return pending(out, [row["obligations"] for row in r["routes"]], "solve_original_goal")
    out["objective"]["met"] = r["objective_met"]
    if r["status"] == "open":
        return pending(out, r["missing"], "inspect_" + r["reason"])
    reference(out, r["evidence"], "result")
    claim = r["conclusion"]
    verified(out, claim, r["scope"], answer=fact(claim), obligations=claim.get("missing"))


def composition(out, a, r, lean):
    from . import solver_composition as sc
    from pydantic import TypeAdapter
    api = sc._load(sc.CHECKER)
    req = a["request"]
    subject = api.validate(req)
    o = req["objective"]
    out["objective"]["requested"] = o
    out["scope"] = o["scope"]
    require(r["request_sha256"] == api.digest(req))
    if out["tool"] == "composition_plan":
        TypeAdapter(sc.Plan).validate_python(r)
        choices = api.options(req, subject)
        same(r["alternatives"], choices)
        missing = [] if any(not c["missing"] for c in choices) else sorted(
            {m for c in choices if "required_rule" not in c["missing"] for m in c["missing"]})
        same(r["missing"], missing)
        require(r["subject_sha256"] == api.digest(subject) and r["registry_sha256"] == api.digest(api.REGISTRY))
        return pending(out, r["missing"], "solve_original_request")
    action = a.get("action", "solve")
    require(action in ("check", "solve") and (action == "check") == (a.get("proof") is not None))
    if action == "check":
        proof, result = a["proof"], r
    else:
        if r["format"] == "encabulator/composition-delivery-v1":
            require(r["status"] in ("open", "checked") and "verification" not in r)
            require(type(r["objective_met"]) is bool and (r["status"] == "checked" or not r["objective_met"]))
            require((r["status"] == "checked") == ("proof_sha256" in r))
            pin(r["result_sha256"])
            return offline(out, r, "proof", "proof_sha256")
        body = {key: value for key, value in r.items() if key != "delivery"}
        TypeAdapter(sc.Result).validate_python(body)
        if "delivery" in r:
            same(r["delivery"], {"status": "inline"})
        proof, result = r["proof"], r["verification"]
        if r["status"] == "open":
            require(proof is None and result is None and r["objective_met"] is False)
            out["objective"]["met"] = False
            return pending(out, r["missing"], "inspect_open_obligations")
        require(result is not None and result["objective_met"] is r["objective_met"])
    require(type(proof) is dict and proof.get("format") == "encabulator/composition-proof-v1")
    TypeAdapter(sc.Verification).validate_python(result)
    reference(out, proof, "arguments" if action == "check" else "result")
    if o.get("formal") and lean is None:
        # A withheld claim still needs an intact graph and the original question.
        candidate = proof["candidate"]
        choice = api.selected(req, subject, candidate["rule"], candidate["strategy"])
        api.bound_evidence(req, subject, choice, candidate)
        require(type(proof["formal_receipt"]) is dict and result["formal"] is True
                and result["scope"] == o["scope"] and result["assumptions"] == o["allowed_assumptions"]
                and result["rule"] == choice["rule"] and result["proof_sha256"] == api.digest(proof)
                and proof["request_sha256"] == result["request_sha256"] == api.digest(req)
                and proof["subject_sha256"] == api.digest(subject) and proof["plan_sha256"] == api.digest(choice))
        out["missing_input"] = ["lean"]
        pending(out, ["formal_checker"], "replay_offline_with_pinned_lean", "inline")
        out["evidence"] = "reported_only"
        return
    same(result, api.check(req, proof, lean=lean))
    out["objective"]["met"] = result["objective_met"]
    if result["formal"]:
        out["formal"] = "verified"
    claim = result["conclusion"]
    answer = fact(claim)
    if subject["kind"] in api.IC:
        answer = ("integral_objective", {"certified": True, "obstructed": False, "unknown": None}[claim["status"]])
    verified(out, claim, result["scope"], answer=answer,
             assumptions=result["assumptions"], obligations=claim.get("obligations"))
    if claim.get("status") == "unknown":
        out["next_action"] = "inspect_unresolved_objective"


def cases(out, a, r):
    from . import research_math
    if out["tool"] == "case_propose":
        require(r["adapter"] == a["adapter"])
        if r["status"] == "open":
            require(r["checked"] is False and "evidence" not in r and "conclusion" not in r)
            return pending(out, [r["route"]["reason"]], "inspect_generator_limits")
        require(r["status"] == "checked" and r["checked"] is True)
        if r["delivery"]["status"] == "offline":
            require(r["delivery"]["request_sha256"] == digest({k: v for k, v in a.items() if v is not None}))
            pin(r["evidence_sha256"])
            return offline(out, r, "evidence", "evidence_sha256")
        require(r["delivery"]["status"] == "inline")
        rc = research_math._engine()
        node = dict(id="proposal", adapter=a["adapter"], goal=a["goal"], evidence=r["evidence"])
        research_math._preflight(node)
        research_math._prepare(rc, node)
        claim, assumptions, work = rc.ADAPTERS[a["adapter"]].check(a["goal"], r["evidence"], {}, {}, {})
        same([r["conclusion"], r["assumptions"], r["work"]], [claim, assumptions, work])
        reference(out, r["evidence"], "result")
        verified(out, claim, claim.get("scope", "exact_goal"), answer=fact(claim), assumptions=assumptions)
        return
    same(r, research_math.case_replay(**a))
    reference(out, a["nodes"], "arguments")
    goals = {n["id"]: n.get("objective") for n in a["nodes"] if n["id"] in r["requested"]}
    out["objective"] = dict(requested=goals if any(goals.values()) else None, met=r["objectives"]["complete"])
    if not r["replayed"]:
        pending(out, r["unresolved"], "inspect_unresolved_nodes", "inline")
        if any(n["status"] == "rejected" for n in r["nodes"]):
            out["evidence"] = "rejected"
        return
    rows = [n for n in r["nodes"] if n["id"] in r["requested"]]
    require(rows)
    single = len(rows) == 1
    claim = rows[0]["conclusion"] if single else {n["id"]: n["conclusion"] for n in rows}
    assumptions = [h for n in rows for h in n["outstanding"]]
    scope = rows[0].get("verified_scope") if single else "per_requested_node"
    verified(out, claim, scope, answer=fact(claim) if single else None,
             assumptions=assumptions, obligations=assumptions)


def recurrence(out, a, r):
    from . import discovery
    if r["status"] == "open":
        require(type(r["reason"]) is str and "coefficients" not in r)
        return pending(out, [r["reason"]], "inspect_model_and_limits")
    if out["tool"] == "fit_recurrence":
        same(r, discovery.fit_recurrence(**a))
        require(r["status"] == "proposed" and r["scope"] == "sample_only")
        out.update(execution="completed", evidence="proposed", claim=r, scope="sample_only",
                   missing_input=["model"], next_action="check_model_identity", delivery="inline")
        return
    args = a if out["tool"] == "check_recurrence" else dict(a, coefficients=r["coefficients"])
    same(r, discovery.check_recurrence(**args))
    require(r["status"] in ("verified", "rejected"))
    reference(out, r["coefficients"], "arguments" if "coefficients" in a else "result")
    verified(out, r, r["scope"], answer=("recurrence_identity", r["status"] == "verified"))


def _check_graph(graph, arguments, result):
    if arguments.get("scope"):
        api = graph._graphs()
        local = api.leaf.digest(api.checker_dependencies.runtime_environment())
        if result["scope"]["environment_sha256"] != local:
            # The worker has an isolated module search path. The digest only
            # selects a checker. Never import paths from a receipt or strip
            # provenance from the full comparison below.
            import asyncio
            from concurrent.futures import ThreadPoolExecutor
            from .worker import execute

            # present() is synchronous, including for callers with a running loop.
            with ThreadPoolExecutor(max_workers=1) as pool:
                return pool.submit(asyncio.run, execute("check_analysis_graph", arguments)).result()
    return graph.check_analysis_graph(**arguments)


def analysis(out, a, r):
    from . import analytic, composition as graph
    tool = out["tool"]
    if tool in ("prove_analysis", "signed_comb", "compose_analysis") and r.get("status") == "open":
        require(type(r["reason"]) is str and "evidence" not in r and "conclusion" not in r)
        return pending(out, [r["reason"]], "inspect_model_and_limits")
    if tool == "psd_budget":
        same(r, analytic.psd_budget(**a))
        annotated = [r["premise"]]
        verified(out, r, "sufficient_scalar_test", answer=("sufficient", r["sufficient"]), assumptions=annotated,
                 obligations=annotated if r["sufficient"] else ["stronger_bound"])
        out.update(evidence="calculation")
        return
    if tool in ("compose_analysis", "check_analysis_graph"):
        if tool == "compose_analysis":
            # Refinement must match the requested operation on the original graph.
            expected = a["graph"]
            if a.get("refine_steps") is not None:
                expected = graph._refine(graph._graphs(), expected, a["refine_steps"])
            same(r["graph"], expected)
            checked = graph.check_analysis_graph(expected, r["evidence"])
            same(r, dict(checked, graph=expected, evidence=r["evidence"]))
        else:
            same(r, _check_graph(graph, a, r))
        reference(out, a.get("evidence", r.get("evidence")), "arguments" if "evidence" in a else "result")
        verified(out, r["conclusion"], r["rule"], answer=fact(r["conclusion"]),
                 assumptions=r["unresolved"], obligations=r["unresolved"])
        return
    if tool == "verify_analysis":
        same(r, analytic.verify_analysis(**a))
        reference(out, a["evidence"], "arguments")
    else:
        original = dict(kind="signed-comb", query="feasibility/1", **a) if tool == "signed_comb" else a["goal"]
        same(r["goal"], original)
        result = analytic.verify_analysis(original, r["evidence"])
        same(r, dict(result, goal=original, evidence=r["evidence"]))
        reference(out, r["evidence"], "result")
    rows = r["results"]
    require(rows)
    claim = rows[0] if len(rows) == 1 else dict(results=rows)
    premises = [row for row in rows if row["status"] == "conditional"]
    verified(out, claim, claim.get("scope", "specified_analytical_goal"), answer=fact(claim),
             assumptions=premises, obligations=premises)


def linear(out, a, r):
    from . import linear as api
    require(r["verified"] is True and r["checked"] is True)
    if "status" in r:
        same(r["status"], r["replay"]["status"])
    tool = out["tool"]
    if tool == "linear_check":
        check = api.linear_check(**a)
        reference(out, a["certificate"], "arguments")
    else:
        if "certificate" not in r:
            omitted = r.get("delivery") == "omitted" or bool(r.get("certificate_omitted"))
            require(not a.get("detail") or omitted)
            out["references"].update(evidence_location="offline",
                                     reported_offline_sha256=pin(r["certificate_sha256"]))
            out.update(execution="blocked", evidence="reported_only",
                       next_action="recover_certificate_with_detail", missing_input=["certificate"],
                       delivery="offline" if omitted else "summary")
            return
        args = {k: v for k, v in a.items() if k != "detail"}
        if tool == "linear_exactness" and r["kind"] == "gap":
            args["J"] = args.pop("M")
        check = api.linear_check(certificate=r["certificate"], **args)
        reference(out, r["certificate"], "result")
    # Python and native replay may have different checker labels.
    for key in ("verified", "checked", "kind", "certificate_sha256", "replay", "continuation"):
        if key == "continuation" and key not in r and key not in check:
            continue
        same(r[key], check[key])
    for key, value in check["replay"].items():
        if key in r:
            same(r[key], value)
    verdict = check["replay"]
    answer = None
    if tool == "linear_exactness":
        same(r["exact"], verdict["gap"] == 0)
        answer = ("exact", r["exact"])
    elif r["kind"] == "solve":
        answer = ("consistent", {"consistent": True, "inconsistent": False}[verdict["verdict"]])
    elif r["kind"] in ("gap", "exactness"):
        answer = ("zero_gap", verdict["gap"] == 0)
    claim = dict(kind=r["kind"], **verdict)
    if "continuation" in check:
        claim["continuation"] = check["continuation"]
        reference(out, dict(certificate=a["certificate"], continuation=a["continuation"]), "arguments")
    verified(out, claim, "supplied_operands", answer=answer)


def proof(out, a, r):
    from . import proofs
    if out["tool"] == "verify_proof":
        checked = proofs.verify_proof(**a)
        same(r, checked)
        reference(out, a["proof"], "arguments")
    else:
        if r["status"] in ("open_obligation", "resource_limit", "rejected"):
            require("proof" not in r and type(r["code"]) is str and r["assumptionsUsed"] == [])
            pending(out, r["openObligations"] or [r["code"]], "inspect_planner_obligations")
            if r["status"] == "rejected":
                out["evidence"] = "rejected"
            return
        checked = proofs.verify_proof(r["proof"], a["goal"])
        for key in ("statement", "proofSha256", "goalSha256", "status", "assumptionsUsed"):
            same(r[key], checked[key])
        require(r["openObligations"] == [])
        reference(out, r["proof"], "result")
    if checked["status"] == "rejected":
        out.update(execution="completed", evidence="rejected", delivery="inline",
                   next_action="inspect_rejection", open_obligations=[checked["reason"]])
        return
    require(checked["status"] == "established")
    verified(out, checked["statement"], "supplied_statement", assumptions=checked["assumptionsUsed"])


def interpret(out, arguments, result, lean):
    tool = out["tool"]
    require(result.get("format") != FORMAT, "a reading cannot be replayed")
    supplied = deepcopy(arguments)
    r = deepcopy(result)
    if "mathematical_status" in r:
        from .recovery import procedure
        code = Code(r["code"])
        require(r["tool"] == tool and r["mathematical_status"] == "undetermined")
        require(type(r["message"]) is str and type(r["recovery"]) is dict and type(r["alternatives"]) is list)
        require(all(type(route["guidance"]) is str for route in r["alternatives"]))
        # Rederive advice from the installed action table. Never follow a supplied command.
        registry.modules()
        advice = procedure(tool, code, arguments)
        out.update(execution="failed", evidence="rejected" if code == Code.REJECTED else "absent",
                   next_action=advice["action"], open_obligations=[code.value],
                   recovery={k: advice.get(k) for k in Recovery.model_fields})
        return
    require(tool in FIELDS, "no offline reader for this tool")
    registry.modules()
    # Do not silently flatten a batch or replace an absent proof.
    a = registry.single_model(tool).model_validate(supplied, strict=True).model_dump(exclude_unset=True)
    if tool in ("goal_solve", "composition_solve"):
        require(not a.pop("include_transport", False) or a.get("action") != "check")
        if "delivery" in r:
            require(type(r["delivery"]) is dict)
            r["delivery"].pop("transport", None)
    if tool.startswith("goal_"):
        goal(out, a, r)
    elif tool.startswith("composition_"):
        composition(out, a, r, lean)
    elif tool in ("case_replay", "case_propose"):
        cases(out, a, r)
    elif tool.endswith("_recurrence"):
        recurrence(out, a, r)
    elif tool.startswith("linear_"):
        linear(out, a, r)
    elif tool in ("verify_proof", "plan_proof"):
        proof(out, a, r)
    else:
        analysis(out, a, r)


def present(tool, arguments, result, *, view="concise", lean=None):
    """Derive a view without modifying the request, reply or evidence."""
    require(type(tool) is str and type(arguments) is dict and type(result) is dict)
    require(view in ("concise", "full", "reference"), "unknown presentation")
    require(tool in FIELDS, "no offline reader for this tool")
    request = arguments.get("request")
    objective = request.get("objective") if type(request) is dict else None
    formal = objective.get("formal", False) if type(objective) is dict else False
    out = dict(format=FORMAT, view=view, tool=tool, execution="blocked", evidence="absent",
               claim=None, answer_to=None, answer=None, objective=dict(requested=None, met=None), scope=None,
               assumptions=None, open_obligations=[], delivery="absent",
               formal="incomplete" if formal else "not_requested", next_action="inspect_inputs",
               missing_input=[], automatic_retry=False, recovery=None,
               references=dict(encoding="sorted-json-utf8-lf", arguments_sha256=digest(arguments),
                               result_sha256=digest(result), evidence_sha256=None, evidence_location="absent",
                               reported_offline_sha256=None,
                               persistence="caller_retained"), original=None)
    try:
        try:
            interpret(out, arguments, result, lean)
        except (ImportError, OSError, ToolFailure) as error:
            if isinstance(error, ToolFailure) and error.code != Code.UNAVAILABLE:
                raise
            # No checker, no new verdict. Keep the two retained artifact identities.
            out.update(execution="blocked", evidence="reported_only", claim=None, answer_to=None,
                       answer=None, objective=dict(requested=None, met=None), assumptions=None,
                       open_obligations=["checker_unavailable"], next_action="restore_checker",
                       missing_input=["installed checker dependencies"])
            if out["references"]["evidence_sha256"]:
                out["delivery"] = "inline"
        if view == "full":
            out["original"] = dict(arguments=arguments, result=result)
        elif view == "reference":
            out["claim"] = None
        return Reading.model_validate(out).model_dump(mode="json")
    except (KeyError, TypeError, IndexError, AttributeError) as error:
        raise ValueError("incomplete or invalid receipt") from error


def read(path):
    def pairs(items):
        data = dict(items)
        require(len(data) == len(items), "duplicate JSON key")
        return data

    with path.open("rb") as stream:
        data = stream.read((64 << 20) + 1)
    require(len(data) <= (64 << 20), "oversize document")
    value = json.loads(data.decode("utf-8"), object_pairs_hook=pairs)
    require(type(value) is dict, "expected JSON object")
    return value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tool", choices=sorted(FIELDS), required=True)
    parser.add_argument("--arguments", type=Path, required=True)
    parser.add_argument("--result", type=Path, required=True, help="original structuredContent JSON")
    parser.add_argument("--view", choices=["concise", "full", "reference"], default="concise")
    parser.add_argument("--lean", help="trusted installed compiler for formal replay")
    args = parser.parse_args()
    payload = present(args.tool, read(args.arguments), read(args.result), view=args.view, lean=args.lean)
    sys.stdout.buffer.write(raw(payload))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, ArithmeticError, RuntimeError) as exc:
        sys.exit(str(exc)[:320])
