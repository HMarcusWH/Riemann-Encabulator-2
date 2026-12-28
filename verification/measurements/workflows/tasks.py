"""Recheck the pilot's two actual mathematical tasks, without a model or producer."""
from copy import deepcopy
import json
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent
client = runpy.run_path(str(HERE/"stdio.py"))["client"]
trials = json.loads((HERE/"tasks.json").read_bytes())


def require(test):
    if not test:
        raise ValueError("pilot outcome does not replay")


def main():
    root = HERE.parents[2]
    first = trials["row"]["trace"]
    require(len(first) <= 10 and first[-1]["tool"] == "case_replay")
    request, args = [step["arguments"] for step in first[-2:]]
    node, = args["nodes"]
    require(node["goal"] == request["goal"] and request["objective"] == node["objective"])
    require(request["objective"] == dict(scope="finite_dictionary", conclusion={"decided":True},
                                         allowed_assumptions=[]))
    with client(root, "solver", None) as (_, call):
        verdict = call("case_replay", args)
        require(verdict["replayed"] and verdict["objectives"]["complete"])
        require(verdict["nodes"][0]["conclusion"] == dict(type="relation_member", decided=True, member=False))
    require(len(trials["check"]["trace"]) == 10)
    repeat = trials["repeat"]["trace"]
    require(len(repeat) <= 10)
    good, bad = [step for step in repeat if step["tool"] == "composition_solve"]
    original = good["arguments"]
    changed = deepcopy(original)
    changed["request"]["objects"]["family"]["law"]["q"][0] = 3
    require(bad["arguments"] == changed and original != changed)
    with client(root, "solver-composition", None) as (_, call):
        fixture = call("engine_status", {"guide":"review:parametric"})
        require(original == fixture["arguments"] and original["action"] == "check")
        receipt = call("composition_solve", original)
        require(all(receipt[k] == v for k,v in good["checked"].items()))
        require(receipt["objective_met"] and not receipt["formal"] and receipt["conclusion"]["equivalence"])
        require(receipt["conclusion"]["formula"] == [{"terms":[[1,["a","b"]]],"test":"zero"}])
        failure = call("composition_solve", changed, error=True)
        require(failure["code"] == "CERTIFICATE_REJECTED" and failure["mathematical_status"] == "undetermined")
    print("Both independent reviews and the changed-input control passed")


if __name__ == "__main__":
    main()
