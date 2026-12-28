"""Profile-scoped field maps for raw MCP receipts. No tool invocation."""

from .failures import Code, ToolFailure
from .registry import advertised, group_for


# Order matters for case inputs. The checker uses named arguments instead.
# The two surfaces intentionally accept different sets of certificate kinds.
_CHECK_OPERANDS = {
    "rank": ["matrix"], "kernel": ["matrix"], "smith": ["matrix"], "lll": ["basis"],
    "solve": ["matrix", "rhs"], "gap": ["J", "S"], "exactness": ["M", "S"],
    "reduce": ["S", "T"], "affine_support": ["matrix", "rhs"],
    "block_quotient": ["J", "S", "blocks"], "support": ["matrix", "target"],
    "exclusion": ["matrix", "target"], "lp": ["matrix", "rhs", "objective"],
}
_CASE_KINDS = {"rank", "solve", "gap", "exactness", "reduce", "affine_support", "block_quotient"}


def _linear_routes():
    from .linear import _REPLAY_INPUTS

    routes = {}
    for kind, operands in _CHECK_OPERANDS.items():
        extras = _REPLAY_INPUTS[kind][1]
        case = None
        if kind in _CASE_KINDS:
            case = dict(inputs=operands.copy(), options=sorted(extras - {"continuation"}))
        routes[kind] = dict(required=operands.copy(), optional=sorted(extras), linear_certificate=case)
    return routes


FIELDS = {
    "goal_plan": (
        "Read routes, prerequisites and budget. A planned method has no verdict.",
        "Retain the original goal, mode, objective and limits before solving."),
    "goal_solve": (
        "For checked inline answers read conclusion, scope, objective_met and evidence. "
        "decided=true with member=false is a valid negative decision. It cannot exhibit a vector.",
        "Replay evidence against your original goal, objective, allowed assumptions and replay_work. "
        "For open answers read reason and missing. An offline digest needs the complete evidence."),
    "case_replay": (
        "Inspect each requested node's status, conclusion, verified_scope, outstanding and relationships. "
        "replayed and objectives.complete answer different questions. Check unmet and unspecified.",
        "Preserve your own goal digests, ordered inference parents, allowed assumptions, objectives and max_work. "
        "An ordering dependency or hint transfers no mathematics."),
    "case_propose": (
        "Read checked, conclusion and assumptions before using inline evidence. An open route gives no proof.",
        "Replay against the original goal. Authorize assumptions independently. Preserve the request for offline delivery."),
    "composition_plan": (
        "Read alternatives, slots, ordered parents, missing and estimate. Eligibility alone proves nothing.",
        "Retain the typed request, ordered quantifiers and required rule."),
    "composition_solve": (
        "Solve returns verification.conclusion and proof when checked inline. Action check returns conclusion "
        "at the top level and uses the supplied proof. Inspect scope, formal, assumptions and objective_met. "
        "Open has missing and no proof. Offline delivery has digests only. Formal replay needs pinned Lean.",
        "Branch on request.objects[request.subject].kind. For integral_schur read cancelled and image_member "
        "separately. Cancellation implies neither image membership nor convergence. For rational_panels read member. "
        "For couples read theorem, target and strong_convergence. For parametric read formula, equivalence and "
        "obligations. For causal_complex, presented_map and integral_tower read status and the exact objective. "
        "A failed pivot can leave the strong objective unknown. Keep the original request and full proof."),
    "fit_recurrence": (
        "A proposed law covers sample_only. Read coefficients oldest first and equalities_checked.",
        "Supply a model to test later terms. A fit alone cannot justify extrapolation."),
    "check_recurrence": (
        "Read status, scope and minimal. A rejected law has a failing coordinate or residual index.",
        "Preserve the exact model and initial state. All starts require their own check."),
    "signed_comb": (
        "Read results[0].feasible. An established finite obstruction can have feasible=false.",
        "Retain the exact spacing, gap and proof. Continuous lifting requires its additional premises."),
    "psd_budget": (
        "Read sufficient, margin and premise. A sufficient condition can remain conditional.",
        "Discharge the operator assumptions. Failure of the bound is inconclusive."),
    "prove_analysis": (
        "Read each results entry, its status and hypotheses. An established obstruction may be negative.",
        "Replay the evidence against the original goal. Retain every unresolved bound."),
    "compose_analysis": (
        "Read conclusion, subject, rule and unresolved. A refined graph is a different question.",
        "Replay the full graph with the ordered parents. A portable finite child alone loses its analytical source."),
    "linear_solve": (
        "Read replay.verdict. Verified inconsistency certifies absence of a solution.",
        "Use detail=true to retain the certificate and replay against the original matrix and right-hand side."),
    "linear_exactness": (
        "Read exact and gap separately. A verified nonzero gap certifies failure of exactness.",
        "Use detail=true. Keep M and S for exactness. For gap replay use J=M and S."),
    "linear_gap": (
        "Read gap, inherited and new. A positive gap measures an obstruction.",
        "Keep J, S and any old_columns. Request detail=true to retain the certificate."),
    "linear_check": (
        "Read kind and replay. checked or verified describes the certificate, independently of its verdict.",
        "Request detail=true from the producer. Use the entire certificate and original named operands. "
        "certificate_sha256 hashes sorted compact JSON in UTF-8 without a final newline. The case object "
        "digest includes a final LF. For case_replay adapter linear_certificate "
        "supply goal.kind, ordered goal.inputs and goal.options only where the route is non-null. "
        "Affine continuation belongs to linear_check only. For lp use the separate linear_program adapter "
        "with constraints=matrix, rhs and objective. For a gap from linear_exactness use J=M."),
    "plan_proof": (
        "Read status, statement, assumptionsUsed and openObligations. A proposal alone proves nothing.",
        "Replay the proof against the original goal with the chosen policy."),
    "verify_proof": (
        "Read status, statement, assumptionsUsed, proofSha256 and goalSha256.",
        "Keep the exact goal, policy and proof. A conditional result still depends on its assumptions."),
}
for _other, _base in (("discover_recurrence", "check_recurrence"), ("verify_analysis", "prove_analysis"),
                      ("check_analysis_graph", "compose_analysis")):
    FIELDS[_other] = FIELDS[_base]


def guide(profile, tool):
    if tool not in advertised(profile):
        raise ToolFailure(Code.INVALID, "Choose an advertised tool from guide='start'.")
    read, next_step = FIELDS.get(tool, (
        "Inspect the tool's own result fields, mathematical scope and outstanding premises. "
        "No standardized verdict is available for this tool.",
        "Keep the original inputs and output. Use the registered checker where available."))
    detail = {"operands_by_kind": _linear_routes()} if tool == "linear_check" else {}
    return dict(format="encabulator/result-guide-v1", profile=profile, tool=tool, group=group_for(tool), **detail,
                read=read, next_action=next_step, offline_reader=tool in FIELDS,
                errors="Read code, recovery and blocked. Errors leave the mathematical question undetermined. "
                       "Do not retry automatically or weaken the question.",
                evidence="This guide explains field paths. Neither a guide nor a summary can replace a proof.")
