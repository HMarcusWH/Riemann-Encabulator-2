"""Regenerate the U6a fewest-term law fixtures (issue #52). Standard library only.

    python3 -IB qa/integration/research-capabilities/laws/make.py --out DIR

It writes problems/, evidence/ and manifest.json into DIR, which must be new. The committed
copy is qa/integration/research-capabilities/laws/; compare a fresh DIR with it byte for byte.
verification/test_law_support.py replays the committed copy without the proposer. Rejected
cases carry fresh digests, so only the mathematics can refuse them.
"""
import argparse
import copy
import importlib.util
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[4]
PILOT = {"matrix": [["0", "-1"], ["1", "-1"]], "output": ["1", "-1"], "initial": ["1", "0"]}
CUBIC = {"matrix": [["0", "0", "-1"], ["1", "0", "-2"], ["0", "1", "-4"]], "output": ["1", "0", "0"],
         "initial": ["1", "0", "0"]}


def load(name, relative):
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def canonical(value):
    return (json.dumps(value, separators=(",", ":"), sort_keys=True, ensure_ascii=False) + "\n").encode()


def problem(model, cap, terms=3, domain="Q"):
    return {"format": "encabulator/law-min-support-problem-v1", "model": model, "degree_cap": cap,
            "max_terms": terms, "domain": domain, "scope": "given_initial_state"}


CASES = [
    ("pilot-cap0", problem(PILOT, 0), None, {"status": "excluded_through"}),
    ("pilot-cap1", problem(PILOT, 1), None, {"status": "excluded_through"}),
    ("pilot-cap2", problem(PILOT, 2), None, {"status": "optimal", "winner.taps": ["1", "1", "1"]}),
    ("pilot-cap3", problem(PILOT, 3), None, {"status": "optimal", "winner.taps": ["-1", "0", "0", "1"]}),
    ("pilot-cap6", problem(PILOT, 6), None, {"status": "optimal", "winner.taps": ["-1", "0", "0", "1"]}),
    ("zero-output", problem({"matrix": [["1", "0"], ["0", "2"]], "output": ["0", "0"], "initial": ["1", "1"]}, 3),
     None, {"status": "optimal", "winner.taps": ["1"]}),
    ("zero-leading-column", problem({"matrix": [["0"]], "output": ["1"], "initial": ["1"]}, 3), None,
     {"status": "optimal", "winner.taps": ["0", "1"]}),
    ("cubic-Q", problem(CUBIC, 4, 4), None, {"status": "optimal", "winner.taps": ["-1/2", "0", "0", "7/2", "1"]}),
    ("cubic-Z", problem(CUBIC, 4, 4, "Z"), None, {"status": "optimal", "winner.taps": ["1", "2", "4", "1"]}),
    ("cubic-Z-three-terms", problem(CUBIC, 4, 3, "Z"), None, {"status": "excluded_through"}),
    # Work limits: an incumbent survives as best_known; without one the result is open.
    ("pilot-cap6-limited", problem(PILOT, 6), {"work": 40}, {"status": "best_known", "lower_bound_terms": 2}),
    ("cubic-Q-three-terms-limited", problem(CUBIC, 4, 3), {"work": 30}, {"status": "open", "lower_bound_terms": 2}),
]


def rejections(c, stored):
    """Mutations with fresh digests. Each must be refused by the checker alone."""
    out = []

    def add(name, base, mutate_problem, mutate_evidence, reason):
        p, e = copy.deepcopy(stored[base][0]), copy.deepcopy(stored[base][1])
        mutate_problem(p)
        mutate_evidence(e)
        e["problem_sha256"] = c.digest(p)
        out.append((name, p, e, reason))
    keep = lambda doc: None  # noqa: E731
    add("domain-changed", "cubic-Q", lambda p: p.__setitem__("domain", "Z"), keep, "integer taps only")
    add("degree-missing", "pilot-cap3", keep, lambda e: e["exclusions"].pop(), "one exclusion record per degree")
    add("leading-index-altered", "pilot-cap3", keep,
        lambda e: e["winner"].update(degree=2, taps=["-1", "0", "1"], support=[0, 2]), "do not annihilate")
    add("exclusion-unverified", "pilot-cap3", keep,
        lambda e: e["exclusions"][2]["records"].__setitem__(0, ["span", [[0, "1"]]]), "differs from e_j")
    add("exclusion-dropped", "pilot-cap3", keep,
        lambda e: e["exclusions"][2].update(through=1, records=e["exclusions"][2]["records"][:1], counts=[1]),
        "do not cover")
    # Scaling the initial state keeps every law, so the model change must alter the orbit itself.
    add("model-changed", "pilot-cap3", lambda p: p["model"]["matrix"][1].__setitem__(1, "0"), keep, None)
    add("false-negative", "pilot-cap3", keep, lambda e: (e.pop("winner"), e.__setitem__("status", "excluded_through")),
        "a negative claim needs every degree covered")

    def forged_exclusion(e):  # claim the winner's own support {0, 3} is excluded by a span witness
        e.pop("winner")
        e["status"] = "open"
        d3 = e["exclusions"][3]
        d3["records"].append(["span", [[0, "1"]]])
        d3["through"], d3["counts"] = 2, d3["counts"] + [len(d3["records"]) - sum(d3["counts"])]
    add("forged-exclusion", "pilot-cap3", keep, forged_exclusion, None)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=(__doc__ or "").partition("\n")[0])
    ap.add_argument("--out", type=Path, required=True)
    out = ap.parse_args(argv).out
    proposer = load("_law", "companions/discovery/law_support.py")
    c = load("_law_check", "verification/check_law_support.py")
    out.mkdir()
    (out / "problems").mkdir()
    (out / "evidence").mkdir()
    cases, stored = [], {}
    for name, doc, limits, expect in CASES:
        evidence = proposer.propose(doc, limits)
        result = c.check(doc, evidence)
        for key, value in expect.items():
            got = result
            for part in key.split("."):
                got = got[part]
            if got != value:
                raise SystemExit(f"{name}: {key} is {got!r}, expected {value!r}")
        stored[name] = (doc, evidence)
        (out / f"problems/{name}.json").write_bytes(canonical(doc))
        (out / f"evidence/{name}.json").write_bytes(canonical(evidence))
        cases.append({"name": name, "problem": f"problems/{name}.json", "evidence": f"evidence/{name}.json",
                      "problem_sha256": c.digest(doc), "limits": limits, "expect": expect})
    refused = []
    for name, doc, evidence, reason in rejections(c, stored):
        try:
            c.check(doc, evidence)
        except c.Rejected as error:
            if reason and reason not in str(error):
                raise SystemExit(f"{name}: refused for {error}, expected {reason}")
        else:
            raise SystemExit(f"{name}: the mutation was accepted")
        (out / f"problems/rejected-{name}.json").write_bytes(canonical(doc))
        (out / f"evidence/rejected-{name}.json").write_bytes(canonical(evidence))
        refused.append({"name": name, "problem": f"problems/rejected-{name}.json",
                        "evidence": f"evidence/rejected-{name}.json", "reason": reason})
    (out / "manifest.json").write_bytes(canonical({
        "format": "encabulator/law-min-support-fixtures-v1",
        "command": "python3 -IB qa/integration/research-capabilities/laws/make.py --out DIR",
        "cases": cases, "refused": refused}))
    print(json.dumps({"cases": len(cases), "refused": len(refused), "out": str(out)}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
