"""Regenerate the U9a linear-conflict fixtures (issue #52). Standard library only.

    python3 -IB qa/integration/research-capabilities/conflicts/make.py --out DIR

It writes problems/, evidence/ and manifest.json into DIR, which must be new. The committed
copy is qa/integration/research-capabilities/conflicts/; compare a fresh DIR with it byte for
byte. verification/test_linear_conflict.py replays the committed copy without the proposer.
"""
import argparse
import importlib.util
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[4]


def load(name, relative):
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def canonical(value):
    return (json.dumps(value, separators=(",", ":"), sort_keys=True, ensure_ascii=False) + "\n").encode()


PILOT = [{"id": "x", "coefficients": [[0, 1]], "rhs": 1},
         {"id": "y", "coefficients": [[1, 1]], "rhs": 2},
         {"id": "sum", "coefficients": [[0, 1], [1, 1]], "rhs": 4},
         {"id": "z", "coefficients": [[2, 1]], "rhs": 8}]


def cases(proposer):
    def problem(rows, protected=()):
        return {"format": "encabulator/linear-conflict-problem-v1", "columns": 3, "rows": rows,
                "protected": list(protected), "repair": "rhs_one"}
    recurrence, _ = proposer.recurrence_problem([1, 2, 9, 8, 16], 2)
    second = PILOT + [{"id": "z7", "coefficients": [[2, 1]], "rhs": 7}]
    return [
        ("pilot", problem(PILOT), False,
         {"conflict": ["x", "y", "sum"], "minimal": True, "repair.verdict": "alternatives"}),
        ("pilot-protected", problem(PILOT, ("x", "y")), False,
         {"repair.verdict": "unique_repair", "repair.repairs": [["sum", "3", "unique"]]}),
        ("pilot-all-protected", problem(PILOT, ("x", "y", "sum")), False,
         {"repair.verdict": "no_allowed_repair", "repair.excluded": ["z"]}),
        ("second-conflict", problem(second), False,
         {"conflict": ["x", "y", "sum"], "minimal": True, "repair.verdict": "no_allowed_repair"}),
        ("second-conflict/smallest", problem(second), True,
         {"conflict": ["z", "z7"], "smallest.cardinality": 2, "smallest.subsets_checked": 5}),
        ("recurrence", recurrence, False,
         {"repair.verdict": "unique_repair", "repair.repairs": [["obs2", "4", "unique"]]}),
    ]


def main(argv=None):
    ap = argparse.ArgumentParser(description=(__doc__ or "").partition("\n")[0])
    ap.add_argument("--out", type=Path, required=True)
    out = ap.parse_args(argv).out
    proposer = load("_conflict", "companions/discovery/linear_conflict.py")
    check = load("_conflict_check", "verification/check_linear_conflict.py")
    out.mkdir()
    (out / "problems").mkdir()
    (out / "evidence").mkdir()
    manifest = []
    for name, problem, smallest, expect in cases(proposer):
        evidence, report = proposer.propose(problem, smallest=smallest)
        result = check.check(problem, evidence)
        for key, value in expect.items():
            got = result
            for part in key.split("."):
                got = got[part]
            if got != value:
                raise SystemExit(f"{name}: {key} is {got!r}, expected {value!r}")
        base, _, variant = name.partition("/")  # a variant reuses its base problem
        problem_file = f"problems/{base}.json"
        evidence_file = f"evidence/{base}{'-' + variant if variant else ''}.json"
        (out / problem_file).write_bytes(canonical(problem))
        (out / evidence_file).write_bytes(canonical(evidence))
        manifest.append({"name": name, "problem": problem_file, "evidence": evidence_file,
                         "problem_sha256": check.digest(problem), "smallest": smallest, "work": report["work"],
                         "expect": expect})
    (out / "manifest.json").write_bytes(canonical({"format": "encabulator/linear-conflict-fixtures-v1",
                                                   "command": "python3 -IB qa/integration/research-capabilities/conflicts/make.py --out DIR",
                                                   "cases": manifest}))
    print(json.dumps({"cases": len(manifest), "out": str(out)}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
