"""Fixed COMP06 constructors. No request may supply a path or callable.

build(subject, solve_leaf) returns only the mathematical evidence for each slot.
The coordinator owns availability, reservations, receipts and final review.
"""
from hashlib import sha256
import importlib.util
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
VERIFY = HERE.parents[1] / "verification"


class MissingPremise(ValueError):
    """The constructor lacks a required positive premise."""


def _module(path):
    spec = importlib.util.spec_from_file_location("_pilot_producer_" + path.stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _model(questions):
    route = _module(HERE / "recurrence_route.py")
    evidence = {}
    for key in ("law", "orbit"):
        result = route.propose(questions[key], limits={"work": 10000}, strategy="transfer")
        if not result["checked"]:
            raise MissingPremise(f"{key} does not verify the specified monic law")
        evidence[key] = result["evidence"]
    # Multiplication on columns advances the actual state. The independent
    # reviewer instead pulls the observable back along the transition.
    q = questions["window"]
    matrix = [[int(v) for v in row] for row in q["model"]["matrix"]]
    state = list(map(int, q["model"]["initial"]))
    output = list(map(int, q["model"]["output"]))
    terms = []

    def dot(v):
        return sum(a*b for a, b in zip(v, state, strict=True))

    for t in range(q["start"] + len(q["taps"]) - 1):
        if t >= q["start"]:
            terms.append(str(dot(output)))
        state = [dot(row) for row in matrix]
    if any(v != "0" for v in terms):
        raise MissingPremise("the specified zero window contains a nonzero term")
    wire = json.dumps(q, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode() + b"\n"
    evidence["window"] = dict(goal_sha256=sha256(wire).hexdigest(), values=terms)
    return evidence


def _weil(subject, questions):
    api = _module(HERE / "research_case.py")

    @api._with_graph_session
    def construct():
        evidence = {}
        parents = {}
        for slot, adapter in (("source", api.WeilSource()), ("bracket", api.WeilBracket())):
            goal = questions[slot]
            proof = adapter.propose(goal, parents, {})
            conclusion, assumptions, _ = adapter.check(goal, proof, parents, {}, {})
            if assumptions or conclusion["status"] != "established":
                raise MissingPremise("unapproved analytical premises")
            parents = {slot: dict(goal=goal, evidence=proof, parents=parents, conclusion=conclusion)}
            evidence[slot] = proof
        claim, certificate = api.WeilPortable()._export(parents, dict(slack=subject["slack"]))
        if questions["matrix"] != {"statement": claim}:
            raise ValueError("unexpected shifted rational statement")
        evidence["matrix"] = certificate
        return evidence

    return construct()


def build(subject, solve_leaf):
    """Ask the contract for questions, then request one constructor per slot."""
    review = _module(VERIFY / "check_composition_pilots.py")
    questions = review.goals(subject)
    kind = subject["kind"]
    if kind == "model_orbit":
        return _model(questions)
    if kind == "weil_export":
        return _weil(subject, questions)
    scopes = {"field": "field_coordinates", "presentation": "finite_presentation",
              "action": "bounded_action"}
    return {
        name: solve_leaf(goal, scopes.get(name, "finite_complex"), {"type": goal["method"]})
        for name, goal in questions.items()
    }
