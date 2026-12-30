"""Produce the exact v2 proof pairs and check v3 receipts before transport."""
import argparse
from copy import deepcopy
from pathlib import Path
import runpy

helpers = runpy.run_path(str(Path(__file__).with_name("test_linked_workflow.py")))
api, linked, v, examples, root = (helpers[k] for k in ("c", "linked", "v", "EXAMPLES", "ROOT"))
read = linked.read


def retain(name, question, start, proof, opts):
    early = linked.review(question, start, lean=opts.lean)
    full = linked.review(question, proof, lean=opts.lean)
    assert v.raw(linked.resume(question, proof, early, lean=opts.lean)) == v.raw(full)
    assert early["pending"] or not early.get("conclusion", {}).get("minimum_proved")
    if name == "J05":
        assert full["status"] == "stopped" and full["finite_comparison"] is True
        assert full["obligations"] == ["quotient_comparison", "overlap", "global_vanishing"]
    elif name == "J07":
        assert early["conclusion"]["feasible"] and not early["conclusion"]["minimum_proved"]
        assert full["conclusion"]["minimum_proved"]
    else:
        assert full["status"] == "replayed" and full["verification"]["objective_met"] is True
    payload = dict(question=question, start=start, proof=proof, early=early, full=full)
    (opts.out/(name+".json")).write_bytes(v.raw(payload))
    print(name, v.digest(payload), full["status"], flush=True)


def main(args):
    native = api.backend(args.solver.resolve())

    def produce(req):
        value = api.solve(req, native, lean=args.lean)
        assert value["status"] == "checked" and value["objective_met"]
        assert value["verification"]["formal"]
        return value["proof"]

    def selected(j):
        return not args.only or j in args.only

    if selected("J05"):
        q, r = (helpers["example"](k) for k in ("joint_tensor_lift", "k0_comparison"))
        q["objective"]["formal"] = r["objective"]["formal"] = True
        r["objects"][r["subject"]].update(left=["6", "0"], right=["0", "3"])
        question = dict(format="encabulator/linked-question-v2", journey="J05", requested_link="tensor_to_split",
                        goals=dict(tensor=q, relation=r), max_evidence_bytes=1048576)
        start = dict(tensor=produce(q))
        retain("J05", question, start, dict(start, relation=produce(r)), args)
    if selected("J06"):
        example = read(examples/"linked/J06.json")
        question = example["question"]
        proof = produce(question["goals"]["source"])
        assert proof["candidate"]["nodes"][0] == example["proof"]["reduction"]
        retain("J06", question, example["proof"], proof, args)
    if selected("J07"):
        example = read(examples/"linked/J07.json")
        levels = [dict(size=i, eligible=i, span_exceptions=[]) for i in [1, 2]]
        exclusion = dict(format="encabulator/support-exclusion-v1", through_size=2, levels=levels)
        retain("J07", example["question"], example["proof"], dict(example["proof"], exclusion=exclusion), args)
    registry = read(examples.parent/"data/composition.json")
    reviews = read(root/"companions/mcp/src/encabulator_mcp/reviews.json")
    for j, (kind, rule, workflow) in linked.V3.items():
        if not selected(j):
            continue
        fixture = reviews[kind]["arguments"]
        req = fixture["request"]
        contract, = [r for r in registry["rules"] if r["kind"] == kind]
        assert contract["rule"] == req["objective"]["required_rule"] == rule
        question = dict(format="encabulator/linked-question-v3", journey=j, requested_link=rule,
                        request=req, roles=[slot[0] for slot in contract["slots"]],
                        arithmetic="encabulator/calculus-v1/outward-rational",
                        max_evidence_bytes=req["limits"]["max_result_bytes"])
        early = deepcopy(fixture["proof"])
        early["candidate"]["nodes"].pop()
        retain(j, question, early, fixture["proof"], args)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O")
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("solver", type=Path)
    args.add_argument("--lean", required=True)
    args.add_argument("--out", type=Path, required=True)
    args.add_argument("--only", nargs="*")
    opts = args.parse_args()
    opts.out.mkdir(exist_ok=True, parents=True)
    main(opts)
