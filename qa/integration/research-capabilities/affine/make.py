"""Regenerate the U9b affine-matrix-bound fixtures (issue #52). Standard library only.

    python3 -IB qa/integration/research-capabilities/affine/make.py --out DIR

It writes goals/, evidence/ and manifest.json into DIR, which must be new. The committed copy
is qa/integration/research-capabilities/affine/; compare a fresh DIR with it byte for byte.
verification/test_affine_matrix_bound.py replays the committed copy without the proposer.
"""
import argparse
import importlib.util
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[4]
GOAL = "encabulator/affine-matrix-goal-v1"
I2 = [["1", "0"], ["0", "1"]]
B = [["1", "1"], ["1", "-1"]]
ZERO = [["0", "0"], ["0", "0"]]


def load(name, relative):
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def canonical(value):
    return (json.dumps(value, separators=(",", ":"), sort_keys=True, ensure_ascii=False) + "\n").encode()


def family(radius="0", lo="-2/3", hi="2/3"):
    return {"format": GOAL, "midpoint": I2, "parameters": [{"id": "t", "lo": lo, "hi": hi, "matrix": B}],
            "remainder_radius": [[radius, "0"], ["0", radius]], "lower": "0"}


def source(midpoint, lo, hi, degree_two=True, claim=None):
    poly = [[2, "2"], [0, "-1"]] if degree_two else [[3, "4"], [1, "-3"]]
    goal = {"format": GOAL, "midpoint": [[midpoint]], "remainder_radius": [["0"]], "lower": "0",
            "parameters": [{"id": "u", "lo": lo, "hi": hi, "matrix": [["1"]],
                            "source": {"variable": "s", "lo": "-1", "hi": "1", "polynomial": poly}}]}
    if claim:
        goal["source_claim"] = claim
    return goal


CASES = [
    # name, goal, expected replay fields
    ("family", family(), {"status": "positive", "vertices": 2, "least_determinant": "1/9"}),
    ("remainder-1-24", family("1/24"), {"status": "positive", "vertices": 2, "least_determinant": "17/576"}),
    ("remainder-1-12", family("1/12"), {"status": "negative"}),
    ("degenerate", family(lo="2/3", hi="2/3"), {"status": "positive", "vertices": 1, "least_determinant": "1/9"}),
    # The entrywise hull of the same family forgets that both entries move with one t.
    ("box-hull", {"format": GOAL, "midpoint": I2, "parameters": [],
                  "remainder_radius": [["2/3", "2/3"], ["2/3", "2/3"]], "lower": "0"},
     {"status": "negative", "value": "-1"}),
    ("sign-corners", {"format": GOAL, "midpoint": [["4", "0"], ["0", "1"]], "parameters": [],
                      "remainder_radius": [["0", "19/10"], ["19/10", "0"]], "lower": "0"},
     {"status": "positive", "corner_checks": 2, "least_determinant": "39/100"}),
    ("source-positive", source("2", "-1", "1", claim="u = 2 s^2 - 1 for s in [-1, 1]"),
     {"status": "positive", "conditional_on": ["source-to-family map: u = 2 s^2 - 1 for s in [-1, 1]"]}),
    ("source-negative", source("0", "-1", "1"), {"status": "negative", "source_refuted": True}),
]
REFUSED = [
    ("endpoint-shortcut", source("2", "1", "1"), "does not enclose the source"),
    ("degree-three", source("2", "-1", "1", degree_two=False), "degree above 2"),
]
# The counterexample stated in the issue #52 U9b specification, built by hand.
SPEC_NEGATIVE = ("remainder-1-12", {"point": {"t": "2/3"}, "remainder": [["-1/12", "0"], ["0", "-1/12"]],
                                    "direction": ["1", "-3"], "value": "-1/6"})


def main(argv=None):
    ap = argparse.ArgumentParser(description=(__doc__ or "").partition("\n")[0])
    ap.add_argument("--out", type=Path, required=True)
    out = ap.parse_args(argv).out
    proposer = load("_affine", "companions/discovery/analysis/affine_family.py")
    check = load("_affine_check", "verification/check_affine_matrix_bound.py")
    out.mkdir()
    (out / "goals").mkdir()
    (out / "evidence").mkdir()
    cases, refused = [], []
    for name, goal, expect in CASES:
        evidence = proposer.propose(goal)
        result = check.check(goal, evidence)
        for key, value in expect.items():
            if result.get(key) != value:
                raise SystemExit(f"{name}: {key} is {result.get(key)!r}, expected {value!r}")
        (out / f"goals/{name}.json").write_bytes(canonical(goal))
        (out / f"evidence/{name}.json").write_bytes(canonical(evidence))
        cases.append({"name": name, "goal": f"goals/{name}.json", "evidence": f"evidence/{name}.json",
                      "goal_sha256": check.digest(goal), "expect": expect})
    name, counterexample = SPEC_NEGATIVE
    goal = next(g for n, g, _ in CASES if n == name)
    evidence = {"format": check.EVIDENCE, "problem_sha256": check.digest(goal), "scope": "this finite matrix family",
                "assumptions": [], "status": "negative", "counterexample": counterexample}
    result = check.check(goal, evidence)
    if result["value"] != "-1/6":
        raise SystemExit("the specification counterexample does not replay")
    (out / "evidence/remainder-1-12-specification.json").write_bytes(canonical(evidence))
    cases.append({"name": "remainder-1-12/specification", "goal": f"goals/{name}.json",
                  "evidence": "evidence/remainder-1-12-specification.json", "goal_sha256": check.digest(goal),
                  "expect": {"status": "negative", "value": "-1/6"}})
    for name, goal, reason in REFUSED:
        try:
            check.read_goal(goal)
        except check.Rejected as error:
            if reason not in str(error):
                raise SystemExit(f"{name}: refused for {error}, expected {reason}")
        else:
            raise SystemExit(f"{name}: the goal was accepted")
        (out / f"goals/{name}.json").write_bytes(canonical(goal))
        refused.append({"name": name, "goal": f"goals/{name}.json", "reason": reason})
    (out / "manifest.json").write_bytes(canonical({
        "format": "encabulator/affine-matrix-fixtures-v1",
        "command": "python3 -IB qa/integration/research-capabilities/affine/make.py --out DIR",
        "cases": cases, "refused": refused}))
    print(json.dumps({"cases": len(cases), "refused": len(refused), "out": str(out)}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
