"""Recheck the pilot's two actual mathematical tasks, without a model or producer."""
from copy import deepcopy
import json
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent
stdio = runpy.run_path(str(HERE/"stdio.py"))
client, digest = stdio["client"], stdio["digest"]
trials = json.loads((HERE/"tasks.json").read_bytes())


def require(test):
    if not test:
        raise ValueError("pilot outcome does not replay")


IDENTITIES = ("checker_sha256", "registry_sha256")


def compare_payload(archived, fresh):
    copy = deepcopy(archived)
    for key in IDENTITIES:
        copy["proof"][key] = fresh["proof"][key]
    require(digest(copy) == digest(fresh))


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
        # Keep the pilot immutable. The current guide must replay the same proof
        # on the same input. Only the two verifier identities may have changed.
        expected = good["checked"]
        require(original["action"] == "check")
        require(digest(original["request"]) == expected["request_sha256"])
        require(digest(original["proof"]) == expected["proof_sha256"])
        current = fixture["arguments"]
        compare_payload(original, current)
        receipt = call("composition_solve", current)
        require(receipt["proof_sha256"] == digest(current["proof"]))
        require(digest({k: receipt[k] for k in expected}) ==
                digest(dict(expected, proof_sha256=receipt["proof_sha256"])))
        require(receipt["objective_met"] and not receipt["formal"] and receipt["conclusion"]["equivalence"])
        require(receipt["conclusion"]["formula"] == [{"terms":[[1,["a","b"]]],"test":"zero"}])
        # Exercise each stale identity on its own. Test the bad coefficient
        # with *current* pins so a stale verifier cannot mask a false positive.
        def reject(payload):
            failure = call("composition_solve", payload, error=True)
            require(failure["code"] == "CERTIFICATE_REJECTED" and
                    failure["mathematical_status"] == "undetermined")

        for key in IDENTITIES:
            stale = deepcopy(current)
            stale["proof"][key] = original["proof"][key]
            require(stale != current)
            reject(stale)
        wrong = deepcopy(current)
        wrong["request"] = changed["request"]
        compare_payload(changed, wrong)
        reject(wrong)
    print("Both reviews, two stale identities and the changed-input control passed")


if __name__ == "__main__":
    main()
