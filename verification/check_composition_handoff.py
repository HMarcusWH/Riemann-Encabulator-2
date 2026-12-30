"""Reconstruct offline handoffs from a separately supplied composition request.

The original proof is always authoritative. A research-case projection has
only its own objectives and cannot convey formal status or promote a scope.
This module needs neither a native producer nor any discovery imports.
"""

from copy import deepcopy
from hashlib import sha256
import importlib.util
from pathlib import Path


HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("_review_original", HERE / "check_composition.py")
v = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(v)

# These are the only complete tuple projections understood by the v1 case
# checker. Keep this explicit even if the composition registry grows.
CASES = {
    ("rational_panels", "q_sparse", "direct"),
    ("rational_panels", "same_coefficients_v1", "joint"),
    *((kind, "boardman_8_2_v1", route) for kind in ("indexed_couple", "filtered_family")
      for route in ("crossing", "direct")),
}


def identity(row):
    return row["kind"], row["rule"], row["strategy"]


def route(row):
    kind = row["kind"]
    contract = v.REGISTRY["contracts"][kind]
    v.need(row["predicate"] == contract["predicate"], "inconsistent contract")
    slots = [dict(id=slot, method=method, parents=[dict(id=p, role="inference") for p in parents])
             for slot, method, parents in row["slots"]]
    return deepcopy(dict(
        kind=kind, rule=row["rule"], strategy=row["strategy"], theorem=row.get("theorem"),
        **contract, allowed_assumptions=[], requires=row["requires"], slots=slots,
        producer=("encabulator-solver compose-solve" if row["engine"] == "rust" else
                  "composition.py calculus" if kind in v.CALCULUS else "composition.py pilot"),
        reviewer="check_composition.check", provider=row["checker"], limits=v.CAPS,
        case_eligible=identity(row) in CASES,
        fallback=dict(computational=("original_request_proof_and_lean" if kind in ("lag_tail","integral_moment_lift")
                                    else "original_request_and_proof"),
                      formal="original_request_proof_and_lean" if kind in v.LINEAR or kind in
                      ("filtered_family", "causal_complex", "integral_schur", "parametric", "contracted_convergence")
                      else "unavailable")))


def contracts():
    rows = v.REGISTRY["rules"]
    keys = {identity(row) for row in rows}
    v.need(CASES <= keys and len(keys) == len(rows), "stale or ambiguous case projections")
    return dict(format="encabulator/composition-contracts-v1", registry_sha256=v.digest(v.REGISTRY),
                input="encabulator/composition-request-v1", proof="encabulator/composition-proof-v1",
                routes=[route(row) for row in rows])


def expectations(req, choice):
    """Derive the authorized graph before attaching evidence."""
    s = v.validate(req)
    goals = v.questions(req, s, choice)
    graph = dict(format="encabulator/composition-expect-v1", request_sha256=v.digest(req),
                 subject_sha256=v.digest(s), registry_sha256=v.digest(v.REGISTRY),
                 checker_sha256=v.checker_identity(s["kind"]), choice=choice,
                 goals={name: v.digest(g) for name, g in goals.items()})
    return graph


def compatible(req, choice, proof):
    """Export a v1 case only where v1 has an actual rule for the entire tuple."""
    s = v.validate(req)
    if (s["kind"], choice["rule"], choice["strategy"]) not in CASES:
        return {}
    goals = v.questions(req, s, choice)
    scopes = {r["id"]: r["scope"] for r in v.load("check_solver").ROUTES}
    nodes, edges, expected = [], [], {}
    claims = dict(q_sparse=dict(member=True), exact_couple_verify=dict(exact=True),
                  convergence_conditional=dict(conditional=True),
                  convergence_re_infinity=dict(RE_zero=True),
                  convergence_crossing=dict(W_zero_by_crossing=True),
                  convergence_whole_obstruction=dict(W_zero=True))
    for slot, n in zip(choice["slots"], proof["candidate"]["nodes"], strict=True):
        key, method = slot["id"], slot["method"]
        goal = goals[key]
        parents = list(edges) if key == "root" else []
        if key != "root":
            joint = choice["rule"] == "same_coefficients_v1"
            suffix = ("crossing" if choice["strategy"] == "crossing" else "W") if key == "w" else key
            edges.append(dict(id=key, role="inference", conclusion="relation_member" if joint else method,
                              transformation="stack" if joint else "apply",
                              rule=choice["rule"] if joint else "boardman_"+suffix+"_v1"))
        claim = claims.get(method)
        if method == "convergence_boardman":
            claim = dict(strong_convergence=True, boardman_applied=True,
                         theorem="8.2", target=goal["data"]["target"], obstruction_route=choice["strategy"])
        objective = dict(conclusion=claim, allowed_assumptions=[], scope=scopes[method])
        adapter = goal["kind"].replace(".", "_")
        expected[key] = dict(adapter=adapter, goal_sha256=v.digest(goal), allowed_assumptions=[],
                             parents=parents, objective=objective)
        nodes.append(dict(id=key, adapter=adapter, goal=goal, evidence=n["evidence"], objective=objective,
                          parents=parents, expected_parents=parents, expected_goal_sha256=v.digest(goal)))
    return {"case-request": dict(nodes=nodes, requested=["root"], max_work=req["limits"]["replay_work"]),
            "case-expected": dict(format="encabulator/research-case-expected-v1", nodes=expected,
                                  requested=["root"], max_work=req["limits"]["replay_work"])}


def documents(req, proof, receipt):
    """Package a checked receipt. The verifier regenerates all fields after replay."""
    subject = v.validate(req)
    candidate = proof["candidate"]
    choice = v.selected(req, subject, candidate["rule"], candidate["strategy"])
    key = subject["kind"], choice["rule"], choice["strategy"]
    contract = next(row for row in contracts()["routes"] if identity(row) == key)
    expectation = expectations(req, choice)
    case = compatible(req, choice, proof) if receipt["objective_met"] else {}
    nodes = [dict(id=n["id"], method=n["method"], parents=n["parents"],
                  goal_sha256=n["goal_sha256"], receipt_sha256=v.digest(n))
             for n in candidate["nodes"]]
    source = subject.get("source", subject.get("couple", subject.get("complex", subject)))
    formal = proof["formal_receipt"]
    # Timing and producer-reported work are diagnostics. Only include sizes
    # and counts a reviewer can recompute from the independent artifacts.
    size = len(v.raw(proof))
    measurements = dict(proof_bytes=size, request_bytes=len(v.raw(req)), nodes=len(nodes),
                        depth=choice["depth"], structural_replay=len(nodes) + size // 64)
    if subject["kind"] in v.CALCULUS:
        attempts = choice["estimate"]["min_attempts"]
        measurements.update(aggregate_nodes=attempts-int(subject["kind"]=="parameter_energy"),
                            reserved_attempts=attempts)
    manifest = dict(
        format="encabulator/composition-handoff-v1",
        request_sha256=v.digest(req), subject_sha256=v.digest(subject), source_sha256=v.digest(source),
        proof_sha256=v.digest(proof), verification_sha256=v.digest(receipt),
        registry_sha256=proof["registry_sha256"], checker_sha256=proof["checker_sha256"],
        handoff_checker_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
        plan_sha256=v.digest(choice), expectation_sha256=v.digest(expectation),
        formal=receipt["formal"], formal_receipt_sha256=None if formal is None else v.digest(formal),
        declaration=None if formal is None else formal["declaration"],
        formal_scope=None if formal is None else formal.get("scope", receipt["scope"]),
        scope=receipt["scope"], objective_met=receipt["objective_met"], contract=contract,
        target=subject.get("target", subject.get("objective")),
        grading=source.get("grading") if isinstance(source, dict) else None, degree=subject.get("degree"),
        limits=req["limits"], measurements=measurements, nodes=nodes,
        hints=req["policy"].get("preferred_strategies", []),
        replay="original_request_proof_and_lean" if receipt["formal"] else contract["fallback"]["computational"],
        case_projection={name: v.digest(obj) for name, obj in case.items()})
    return deepcopy(dict(handoff=manifest, expectation=expectation, verification=receipt, **case))


def check(req, proof, files, *, lean=None, expected=None):
    """Check all handoff files and optional, independently fixed expectations."""
    v.strict(files)
    receipt = v.check(req, proof, lean=lean)
    current = documents(req, proof, receipt)
    if expected is not None:
        v.need(v.raw(expected) == v.raw(current["expectation"]), "independent expectation mismatch")
    v.need(v.raw(files) == v.raw(current), "changed handoff, receipt or case projection")
    return receipt
