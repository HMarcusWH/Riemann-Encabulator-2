"""Condition search, independent replay, held-out variants and scope controls."""
from copy import deepcopy
import importlib.util
import itertools
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[3]
EX = ROOT / "companions/solver/examples"
spec = importlib.util.spec_from_file_location("composition", ROOT / "companions/discovery/composition.py")
c = importlib.util.module_from_spec(spec)
spec.loader.exec_module(c)
v = c.v
conditions = v.load("check_composition_conditions")


def rejects(q, p, lean=None):
    try:
        v.check(q, p, lean=lean)
    except ValueError:
        return
    raise AssertionError("altered condition proof accepted")


def example(name):
    return c.read(EX / ("composition" if name == "parametric" else "conditions") / (name+".json"))


def replay(q, native, lean=None):
    answer = c.solve(q, native, lean=lean)
    assert answer["status"] == "checked" and answer["objective_met"], answer
    p = answer["proof"]
    checked = v.check(q, p, lean=lean)
    assert checked == answer["verification"] and checked["formal"] == (lean is not None)
    conclusion = checked["conclusion"]
    for field in ("obligations", "certificate", "formula", "equivalence"):
        modified = deepcopy(p)
        modified["candidate"]["nodes"][0]["evidence"]["conditions"][field] = None
        rejects(q, modified, lean)
    if conclusion["satisfying"] is not None:
        assert conditions.specialize(q["objects"]["family"], conclusion, conclusion["satisfying"],
                                     63, 100000)["status"] == "satisfied"
    if conclusion["refuting"] is not None:
        assert conditions.specialize(q["objects"]["family"], conclusion, conclusion["refuting"],
                                     63, 100000)["status"] == "refuted"
    return conclusion, p


def run(native, lean):
    for name in ["parametric"] + sorted(p.stem for p in (EX / "conditions").glob("*.json") if p.stem != "whole_limit"):
        q = example(name)
        claim, p = replay(q, native)
        assert claim["status"] == ("empty" if name in ("torsion", "shear_finite") else
                                   "conditional" if name == "crossing" else "certified")
        print(name, claim["status"], claim["formula"], flush=True)
        for key in ("target", "assembly", "grading", "index", "filtration"):
            u = deepcopy(q)
            u["objects"]["family"][key] = "changed"
            modified = dict(p, request_sha256=v.digest(u), subject_sha256=v.digest(u["objects"]["family"]))
            rejects(u, modified)
        q["objective"]["formal"] = True
        if claim["law"] not in ("shift", "shear","differential"):
            assert c.solve(q, native, lean=lean)["status"] == "open"
    q = example("parametric")
    f = q["objects"]["family"]
    f["law"].update(successor=[1, 2, 1, 3], weights=[0, "a", "a", "b"], q=[1, 7, 1, 2], d=[2, 1, 1, 17])
    claim, p = replay(q, native)
    assert claim["formula"] == [conditions.zero(["a"]), conditions.zero(["b"])]
    for a, b in itertools.product(range(-3, 4), repeat=2):
        check = conditions.specialize(f, claim, dict(a=a, b=b), 63, 100)
        assert (check["status"] == "satisfied") == (a == b == 0)
    modified = deepcopy(p)
    modified["candidate"]["nodes"][0]["evidence"]["conditions"]["satisfying"]["a"] = True
    rejects(q, modified)
    for field, value in (("assembly", "product"), ("variables", ["b", "a"])):
        # Reseal every envelope. An old condition cannot fill a new node.
        u = deepcopy(q)
        s = u["objects"]["family"]
        s[field] = value
        modified = deepcopy(p)
        modified.update(request_sha256=v.digest(u), subject_sha256=v.digest(s))
        choice = v.options(u, s)[0]
        modified["plan_sha256"] = v.digest(choice)
        modified["candidate"]["nodes"][0]["goal_sha256"] = v.digest(v.questions(u,s,choice)["root"])
        rejects(u, modified)
    f["assembly"] = "product"
    assert replay(q, native)[0]["formula"] == []
    f["law"]["d"][1] = 0
    rejects(q, p)
    q = example("block_n")
    q["objects"]["family"].update(variables=["k"], law={
        "type":"polynomial", "head":[[[2]]],
        "tails":[[[[[1,["k"]], [-417,[]]]]], [[[[-1,[]]]]]]})
    claim, p = replay(q, native)
    assert claim["satisfying"]["k"] in (416, 418)
    q["limits"]["construct_work"] = 1
    assert c.solve(q, native)["status"] == "open"
    q = example("block_n")
    matrix = [[1000000 if i == j and i else 0 for i in range(6)] for j in range(6)]
    q["objects"]["family"].update(variables=[], law={"type":"polynomial", "head":[], "tails":[matrix]})
    assert replay(q, native)[0]["status"] == "empty"
    for which in ("matrix","degrees","successors"):
        q=example("differential")
        law=q["objects"]["family"]["law"]
        if which=="matrix":
            law["matrix"][3][1]=3
        elif which=="degrees":
            law["degrees"][2]=2
        else:
            law[which]=[[]]*4
        for parse in (lambda: v.validate(q),lambda: native("composition","plan",q)):
            try:
                parse()
            except (ValueError,RuntimeError):
                continue
            raise AssertionError("invalid differential")
    q = example("crossing")
    q["objects"]["family"]["law"]["successors"] = [[1], [0]]
    assert c.solve(q, native)["status"] == "open"
    q = example("affine")
    q["objects"]["family"].update(variables=[], law={"type":"affine", "incoming":[[[2]]], "outgoing":[[[0]]]})
    assert c.solve(q, native)["status"] == "open"   # Q-span is insufficient
    if lean is not None:
        for name in ("differential", "parametric", "transient", "torsion", "shear_squares", "shear_finite"):
            q = example(name)
            q["objective"]["formal"] = True
            if name == "transient":
                q["objects"]["family"]["assembly"] = "product"
            claim, p = replay(q, native, lean)
            rejects(q, p)
            p["formal_receipt"]["proof"] += "\n-- modified"
            rejects(q, p, lean)
            print(name, p["formal_receipt"]["declaration"], flush=True)


if __name__ == "__main__":
    run(c.backend(Path(sys.argv[1])), sys.argv[2] if len(sys.argv) > 2 else None)
