"""Check the frozen wire plan against independent, previously retained operands."""
from copy import deepcopy
from functools import lru_cache
from pathlib import Path
import runpy

from interface_wire import ROOT, encode, digest, read, require

TESTS = ROOT / "companions/solver/tests"
tamper = runpy.run_path(str(TESTS/"calculus_mutations.py"))["tamper"]


@lru_cache(maxsize=3)
def inputs(directory):
    location = read(directory/"configuration.json")["inputs"]
    require(location, "--inputs must name retain_calculus.py output")
    return Path(location)


def variant(client, row, state):
    tag = row["fixture"].split("/")[-1]
    key, test = tag[:-1], tag[-1]
    doc = read(inputs(state["out"])/(key+".json"))
    original, alternate, reference = doc["request"], doc["negative"], doc["answer"]
    expected = row["expectation"]
    actual = dict(outcome=expected, proof_sha256=digest(reference["evidence"]), replay_work=doc["cost"],
                  goal_sha256=reference["goal_sha256"], conclusion_sha256=digest(reference["conclusion"]))
    if row["group"] == "inline":
        args = alternate if test == "B" else original
        if row["operation"] == "goal_plan":
            require(test == "A" and expected == "plan_match", row)
            require(encode(client.call("goal_plan", args)) == encode(doc["plan"]), ("plan", key))
        else:
            require(expected == ("replay_objective_false" if test == "B" else "replay_and_match"), row)
            value = client.call("goal_solve", args)
            require(encode(value) == encode(doc["missed"] if test == "B" else reference), ("solve", key))
            require(value["delivery"]["status"] == "inline" and value["objective_met"] is (test == "A"), key)
        return actual
    args = deepcopy(doc["replay"])
    node, = args["nodes"]
    require(encode(node["goal"]) == encode(original["goal"]) and
            encode(node["objective"]) == encode(original["objective"]) and
            encode(node["evidence"]) == encode(reference["evidence"]), (key, "request mismatch"))
    if test == "B":
        node["objective"] = alternate["objective"]
    elif test == "C":
        node["evidence"] = tamper(key, node["evidence"])
    else:
        require(test == "A", tag)
    result = client.call("case_replay", args)
    fact, = result["nodes"]
    decision = result["objectives"]
    require(fact["adapter"] == node["adapter"] and fact["id"] == node["id"], (key, "node"))
    require(result["replayed"] is (test != "C") and decision["complete"] is (test == "A"), (key, decision))
    if test == "C":
        require(fact["status"] == "rejected" and result["unresolved"] == [node["id"]], (key, fact["status"]))
        require(expected == "reject_evidence", row)
    else:
        require(expected == ("replay_and_match" if test == "A" else "replay_objective_false"), row)
        require(fact["status"] == "replayed" and fact["verified_scope"] == reference["scope"], (key, "scope"))
        require(encode(fact["conclusion"]) == encode(reference["conclusion"]), (key, "conclusion"))
        require(decision["met" if test == "A" else "unmet"] == [node["id"]], (key, decision))
        require(fact["cost"] == doc["cost"], (key, "cost", fact["cost"], doc["cost"]))
    actual.update(node_status=fact["status"], source_obligations=result["source_obligations"],
                  external_hypotheses=result["external_hypotheses"])
    return actual


def dispatch(client, row, state):
    if row["group"] in ("inline", "case_transfer"):
        return variant(client, row, state)
    from interface_compositions import composition
    return composition(client, row, state)
