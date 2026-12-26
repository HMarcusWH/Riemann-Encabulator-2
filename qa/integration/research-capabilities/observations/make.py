"""Regenerate the U6b next-observation fixtures (issue #52). Standard library only.

    python3 -IB qa/integration/research-capabilities/observations/make.py --out DIR

It writes problems/, evidence/ and manifest.json into DIR, which must be new. The committed
copy is qa/integration/research-capabilities/observations/; compare a fresh DIR with it byte
for byte. verification/test_distinguish_models.py replays the committed copy without the
proposer. Rejected cases carry fresh digests, so only the mathematics can refuse them.
"""
import argparse
import copy
import importlib.util
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[4]
FORMAT = "encabulator/distinguish-models-problem-v1"


def load(name, relative):
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def canonical(value):
    return (json.dumps(value, separators=(",", ":"), sort_keys=True, ensure_ascii=False) + "\n").encode()


PILOT = {"format": FORMAT, "prefix": ["0", "1"],
         "candidates": [{"id": "a", "taps": ["-1", "0", "1"]}, {"id": "b", "taps": ["-2", "0", "1"]}],
         "menu": [{"id": "q2", "index": 2, "cost": "1"}, {"id": "q3", "index": 3, "cost": "7"},
                  {"id": "q4", "index": 4, "cost": "0"}, {"id": "q5", "index": 5, "cost": "2"}]}
SEVEN = {"format": FORMAT, "prefix": ["2", "6", "19", "45", "110", "282", "730"],
         "candidates": [{"id": "sparse", "taps": ["-4", "-2", "0", "-2", "1"]},
                        {"id": "dense", "taps": ["35", "-3", "27", "-15", "1"]}],
         "menu": [{"id": "next", "index": 7, "cost": "1"}, {"id": "later", "index": 8, "cost": "1"}]}
MINIMAX = {"format": FORMAT, "prefix": ["1"],
           "candidates": [{"id": f"m{a}", "model": {"matrix": [[str(a)]], "output": ["1"], "initial": ["1"]}}
                          for a in (-2, -1, 1, 2)],
           "menu": [{"id": "i1", "index": 1, "cost": "5"}, {"id": "i2", "index": 2, "cost": "1"}]}


def cases(proposer):
    narrow = dict(PILOT, menu=[q for q in PILOT["menu"] if q["index"] in (2, 4)])
    return [
        ("pilot", PILOT, None, {"status": "optimal", "chosen": "q5", "score": ["2", 5, "q5"]}),
        ("pilot-narrow-menu", narrow, None, {"status": "indistinguishable_on_menu"}),
        ("pilot-observed-3-at-5", proposer.observe(PILOT, 5, 3), None,
         {"status": "no_survivor", "unexplained": [[5, "3"]]}),
        ("pilot-observed-4-at-5", proposer.observe(PILOT, 5, 4), None,
         {"status": "single_survivor", "survivors": ["b"]}),
        ("pilot-limited", PILOT, {"work": 2}, {"status": "open", "coverage": "1 of 4 queries"}),
        ("seven-terms", SEVEN, None, {"status": "optimal", "chosen": "next"}),
        ("minimax", MINIMAX, None, {"status": "optimal", "chosen": "i1", "score": [1, "5", 1, "i1"]}),
        ("minimax-limited", MINIMAX, {"work": 4}, {"status": "best_known", "chosen": "i1", "coverage": "1 of 2 queries"}),
    ]


def rejections(c, stored):
    out = []

    def add(name, base, mutate_problem, mutate_evidence, reason):
        p, e = copy.deepcopy(stored[base][0]), copy.deepcopy(stored[base][1])
        mutate_problem(p)
        mutate_evidence(e)
        e["problem_sha256"] = c.digest(p)
        out.append((name, p, e, reason))
    keep = lambda doc: None  # noqa: E731

    def omit_cheaper(e):  # pretend q3 at cost 7 is the answer and q5 was never looked at
        e["evaluated"] = ["q2", "q3", "q4"]
        e["predictions"] = [{"query": "q2", "values": ["0", "0"]}, {"query": "q3", "values": ["1", "2"]},
                            {"query": "q4", "values": ["0", "0"]}]
        e["chosen"] = {"query": "q3", "score": ["7", 3, "q3"], "partition": [["a"], ["b"]]}
    add("omitted-cheaper-separator", "pilot", keep, omit_cheaper, "cheaper and was not evaluated")
    add("changed-cost", "pilot", lambda p: p["menu"][3].__setitem__("cost", "9"), keep, "not the recomputed objective")
    add("duplicate-prediction-row", "pilot", keep,
        lambda e: e["predictions"].append(copy.deepcopy(e["predictions"][-1])), "one prediction row per evaluated query")
    add("unconditional-forecast", "pilot", keep, lambda e: e.__setitem__("basis", "supplied_model"),
        "conditional_on_candidate_law")
    add("wrong-prediction", "seven-terms", keep, lambda e: e["predictions"][0].__setitem__("values", ["1860", "2090"]),
        "predictions for next differ")
    add("minimax-cost-first", "minimax", keep,
        lambda e: e.update(chosen={"query": "i2", "score": [2, "1", 2, "i2"], "partition": [["m-2", "m2"], ["m-1", "m1"]]}),
        "cheaper or tie-preferred")
    add("hidden-elimination", "pilot-observed-4-at-5", keep,
        lambda e: (e.__setitem__("survivors", ["a", "b"]), e.__setitem__("eliminated", [])), "eliminations differ")
    add("missing-seed", "seven-terms", lambda p: p.__setitem__("prefix", p["prefix"][:3]), keep, "seed values")
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=(__doc__ or "").partition("\n")[0])
    ap.add_argument("--out", type=Path, required=True)
    out = ap.parse_args(argv).out
    proposer = load("_distinguish", "companions/discovery/distinguish_models.py")
    c = load("_distinguish_check", "verification/check_distinguish_models.py")
    out.mkdir()
    (out / "problems").mkdir()
    (out / "evidence").mkdir()
    manifest, stored = [], {}
    for name, doc, limits, expect in cases(proposer):
        evidence = proposer.propose(doc, limits)
        result = c.check(doc, evidence)
        for key, value in expect.items():
            if result.get(key) != value:
                raise SystemExit(f"{name}: {key} is {result.get(key)!r}, expected {value!r}")
        stored[name] = (doc, evidence)
        (out / f"problems/{name}.json").write_bytes(canonical(doc))
        (out / f"evidence/{name}.json").write_bytes(canonical(evidence))
        manifest.append({"name": name, "problem": f"problems/{name}.json", "evidence": f"evidence/{name}.json",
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
        "format": "encabulator/distinguish-models-fixtures-v1",
        "command": "python3 -IB qa/integration/research-capabilities/observations/make.py --out DIR",
        "cases": manifest, "refused": refused}))
    print(json.dumps({"cases": len(manifest), "refused": len(refused), "out": str(out)}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
