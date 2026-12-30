"""Research-case inferences and independent objectives over replayed claims."""
from fractions import Fraction
from math import gcd


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def specialize(parent, goal, conclusion):
    source, law = parent["goal"], parent["conclusion"]
    require(law["scope"] == "all_states" and conclusion["scope"] == "given_initial_state",
            "specialization needs an all-state law and a specified initial state")
    require(all(source["model"][key] == goal["model"][key] for key in ("matrix", "output")),
            "specialization changed the dynamics or observable")
    require(law["law"] == conclusion["law"], "specialization changed the law")


def gain_tail(parent, goal, conclusion):
    # A stronger separation implies a smaller positive separation at the
    # same cap and prices on a sub-tail. This never proves the cap premise.
    source = parent["goal"]
    for key in source:
        if key != "epsilon":
            require(source[key] == goal[key], "gain comparison changed " + key)
    require(Fraction(source["epsilon"]) >= Fraction(goal["epsilon"]),
            "parent separation is weaker than requested")
    require(parent["conclusion"]["first_scale"] <= conclusion["first_scale"],
            "parent starts after the requested tail")


def bracket(parent, goal, conclusion):
    # WeilBracket.check ran the combined proof graph with this source.
    require(parent["conclusion"]["subject_sha256"] and conclusion["claim_sha256"],
            "missing graph commitment")


def portable(parent, goal, conclusion):
    # The independent adapter reconstructs the exact statement from this parent.
    require(conclusion.get("bridge"), "portable statement was not reconstructed")


def signed_lift(parent, goal, conclusion):
    # Only the reconstruction branch of SignedFullLift.check rebuilds the
    # chain from the parent's projected solve before checking the full system.
    require(goal["claim"] == conclusion["claim"] == "reconstruction",
            "a direct signed witness does not reconstruct the projected solve")
    require(parent["goal"]["target"] == goal["source_cycle"], "signed lift changed the target cycle")


def shtuka_lift(parent, goal, conclusion):
    require(parent["goal"]["operation"] == "jets_lift" and goal["operation"] == "bands_profile",
            "expected a jet lift followed by its band profile")
    require(goal["data"]["bands"] == parent["evidence"]["result"]["bands"], "different lifted bands")


def trace_action(parent, goal, conclusion):
    require(parent["goal"]["operation"] == "trace_transport"
            and goal["action"] == parent["goal"]["data"]
            and goal["transport"] == parent["evidence"], "different trace action or evidence")


def same_coefficients(parent, goal, conclusion):
    require(goal["ring"] == parent["goal"]["ring"] == "Q", "only rational sub-block proofs compose")
    require(goal["variables"] == parent["goal"]["variables"], "changed coefficient order")
    require(parent["conclusion"]["member"] is True and conclusion["member"] is True, "need positive solutions")


def boardman_premise(parent, goal, conclusion):
    require(goal.get("method") == "convergence_boardman" and conclusion["theorem"] == "8.2"
            and conclusion["strong_convergence"] is True, "expected positive whole-plane application")
    g, c = parent["goal"], parent["conclusion"]
    subject = g["data"]
    if c["type"] == "convergence_conditional":
        require(subject["target"] == goal["data"]["target"] and c["conditional"] is True, "conditional target")
        subject = subject["couple"]
    else:
        fact = {"exact_couple_verify":"exact","convergence_re_infinity":"RE_zero",
                "convergence_whole_obstruction":"W_zero","convergence_crossing":"W_zero_by_crossing"}[c["type"]]
        require(c[fact] is True, "unproved Boardman premise")
    require(g.get("method") == c["type"] and subject == goal["data"]["couple"],
            "Boardman premise has a different subject or indexing")


BOARDMAN = {"boardman_exact_v1":"exact_couple_verify","boardman_target_v1":"convergence_conditional",
            "boardman_cycles_v1":"convergence_re_infinity","boardman_W_v1":"convergence_whole_obstruction",
            "boardman_crossing_v1":"convergence_crossing"}


RULES = {
    "shtuka_lift_v1": ("shtuka", "shtuka", shtuka_lift),
    "trace_action_v1": ("shtuka", "trace_recurrence", trace_action),
    **{r:(c,"convergence_strong",boardman_premise) for r,c in BOARDMAN.items()},
    "same_coefficients_v1": ("relation_member", "relation_member", same_coefficients),
    "specialize_law": ("recurrence_route", "recurrence_route", specialize),
    "gain_tail": ("gain_exclusion", "gain_exclusion", gain_tail),
    "weil_bracket": ("canonical-weil-source", "weil_bracket", bracket),
    "weil_export": ("weil-spectrum-bracket", "weil_portable", portable),
    "lp_export": ("lp", "linear_program_portable", portable),
    "signed_lift": ("projected-solution", "signed_full_lift", signed_lift),
}


def bridges(node, expected, parents, goal, conclusion, evidence=None):
    incoming = node["parents"]
    if node["adapter"] in ("shtuka", "trace_recurrence"):
        from hashlib import sha256
        import json
        def digest(value):
            encoded = json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
            return sha256((encoded + "\n").encode()).hexdigest()
        require(all(p.get("role") == "inference" for p in incoming),
                "typed case dependencies require checked inference")
        bound = [dict(id=pid, goal_sha256=digest(parent["goal"]), evidence_sha256=digest(parent["evidence"]))
                 for pid, parent in parents.items()]
        require(goal.get("parent_digests", []) == bound, "different ordered case premises")
    if "parents" in expected:
        require(expected["parents"] == incoming, "parent relationships differ from the independent expectation")
    rules = [p["rule"] for p in incoming if p.get("role")=="inference" and p.get("rule") in BOARDMAN]
    if rules:
        last = "boardman_crossing_v1" if conclusion.get("obstruction_route") == "crossing" else "boardman_W_v1"
        require(rules == ["boardman_exact_v1","boardman_target_v1","boardman_cycles_v1",last]
                and len(incoming) == len(parents) == 4, "incomplete Boardman 8.2 premise tuple")
    joint = [p for p in incoming if p.get("role") == "inference" and p.get("rule") == "same_coefficients_v1"]
    if joint:
        require(len(joint) >= 2 and len(joint) == len(parents), "expected the full joint premise tuple")
        require(node["adapter"] == "relation_member", "wrong joint adapter")
        rows, solutions = [], []
        for edge in joint:
            require(edge["id"] in parents, "missing joint premise")
            row = parents[edge["id"]]
            require(row["goal"].get("kind") == "relation.member" and row["goal"].get("ring") == "Q",
                    "expected rational membership premise")
            rows += row["goal"]["blocks"]
            solutions.append(row["evidence"]["leaf"]["certificate"]["solution"])
        require(rows == goal["blocks"], "incomplete, changed or reordered blocks")
        require(all(x == solutions[0] for x in solutions), "incompatible local coefficients")
        require(evidence is not None and evidence["leaf"]["certificate"]["solution"] == solutions[0],
                "different joint witness")
    for edge in incoming:
        if edge.get("role") != "inference":
            continue
        require("parents" in expected, "inference needs independently expected parents")
        rule = edge["rule"]
        require(rule in RULES, "unregistered inference rule " + rule)
        kind, adapter, verify = RULES[rule]
        require(edge["id"] in parents, "missing replayed premise " + edge["id"])
        parent = parents[edge["id"]]
        require((parent["conclusion"]["type"], node["adapter"]) == (kind, adapter),
                "incompatible conclusion types for " + rule)
        verify(parent, goal, conclusion)


def verified_scope(adapter, goal):
    # Descriptive manifest labels confer no scope.
    if adapter == "shtuka":
        return "finite_shtuka"
    if adapter == "trace_recurrence":
        return goal["scope"]
    if adapter in ("recurrence_route", "law_min_support"):
        return goal["scope"]
    if adapter == "gain_exclusion":
        return "integer_progression"
    if adapter == "simultaneous_lifts":
        return "closed_band" if "band" in goal else "finite_scenarios"
    if goal.get("format") == "encabulator/solver-goal-v1" and adapter == str(goal.get("kind")).replace(".", "_"):
        # The adapter verifies its route and the route's allowed scope separately.
        from pathlib import Path
        import json
        routes = json.loads((Path(__file__).resolve().parents[1] / "companions/solver/data/catalogue.json").read_bytes())["routes"]
        scopes = {r["scope"] for r in routes if r["goal"] == goal["kind"] and
                  ("method" not in goal or r["id"] == goal["method"])}
        require(len(scopes) == 1, "ambiguous verified scope")
        return scopes.pop()
    if adapter == "flag_descent":
        return "finite_dictionary"
    return "exact_goal"


def minimal(checker, goal, conclusion):
    """For a checked monic relation of degree d, the first d columns must
    be independent. Given a state use n-shift columns, otherwise use c A^i.
    A first dependent column gives a lower-degree monic law over Q.
    """
    source, n, _ = checker.inputs(goal)
    require(n and "taps" in conclusion["law"], "minimality needs a checked model recurrence")
    degree = len(conclusion["law"]["taps"]) - 1
    if degree > n:
        return False
    data = checker.data(goal, source, n)
    columns = (checker.law.column(data, n, i) for i in range(degree))
    return first_dependence(columns, checker.law.MAX_BITS) is None


def first_dependence(columns, bit_limit):
    """First dependent column, zero based, by exact integer elimination."""
    pivots = []
    for i, col in enumerate(columns):
        for k, basis in pivots:
            if col[k]:
                col = [basis[k]*a - col[k]*b for a, b in zip(col, basis)]
                scale = gcd(*col) or 1
                col = [a // scale for a in col]
                require(all(x.bit_length() <= bit_limit for x in col),
                        "column elimination exceeds the integer bit limit")
        pivot = next((k for k, x in enumerate(col) if x), None)
        if pivot is None:
            return i
        pivots.append((pivot, col))
    return None


def objective(record, node, goal, request, canonical, recurrence_checker):
    """Only fields reproduced by checking can satisfy a user objective."""
    if request is None:
        return {"status": "unspecified"}
    if record["status"] != "replayed":
        return {"status": "unmet", "reasons": [record.get("first_failure", record["status"])]}
    reasons = []
    if record.get("unclassified_edges_at"):
        reasons.append("declare each dependency as schedule, hint or inference at "
                       + ", ".join(record["unclassified_edges_at"]))
    if record["verified_scope"] != request["scope"]:
        reasons.append("required scope " + request["scope"] + ", checked " + record["verified_scope"])
    denied = sorted(set(record["outstanding"]) - set(request["allowed_assumptions"]))
    if denied:
        reasons.append("still requires " + ", ".join(denied))
    for key, evidence in (("allowed_hypotheses", "external_hypotheses"),
                          ("allowed_source_obligations", "source_obligations")):
        if key in request:
            denied = sorted(set(record.get(evidence, [])) - set(request[key]))
            if denied:
                reasons.append("disallowed " + evidence + ": " + ", ".join(denied))
    if request["conclusion"].get("unconditional") is True and record.get("dependency_provenance"):
        reasons.append("unresolved source obligations or external hypotheses")
    actual = dict(record["conclusion"])
    if actual.get("assessment") in ("conditional", "unresolved"):
        wanted = request["conclusion"]
        if wanted.get("assessment") != actual["assessment"]:
            reasons.append("the requested conclusion omits the qualification")
        if actual["assessment"] == "conditional" and canonical(wanted.get("obligations")) != canonical(actual.get("obligations")):
            reasons.append("the stated hypotheses must be requested explicitly")
    details = {}
    if "minimal" in request["conclusion"] and node["adapter"] == "recurrence_route":
        try:
            details["minimal"] = minimal(recurrence_checker(), goal, actual)
            actual.update(details)
        except ValueError as exc:
            reasons.append(str(exc))
    for k, v in request["conclusion"].items():
        unknown = (actual.get("type") == "spectral.flow" and actual.get("op") == "bracket"
                   and k in ("existence", "unique") and actual.get(k) is None)
        if unknown or k not in actual or canonical(actual[k]) != canonical(v):
            reasons.append("unmet conclusion field " + k)
    return dict(status="unmet" if reasons else "met", reasons=reasons, **details)
