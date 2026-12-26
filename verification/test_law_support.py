"""Fewest-term laws with a certificate of optimality (issue #52, U6a).

    python3 -IB -m unittest discover -s verification -p test_law_support.py

The committed fixtures replay with the independent checker alone, and every committed
mutation is refused. The Q exclusion records are also replayed by check_linear.py, whose
minimum-support exhaustion format they share.
"""
import copy
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "qa" / "integration" / "research-capabilities" / "laws"


def load(name, relative):
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


check = load("check_law_support", "verification/check_law_support.py")
MANIFEST = json.loads((FIXTURES / "manifest.json").read_bytes())


def read(entry):
    return json.loads((FIXTURES / entry["problem"]).read_bytes()), json.loads((FIXTURES / entry["evidence"]).read_bytes())


def lookup(result, key):
    for part in key.split("."):
        result = result[part]
    return result


class Fixtures(unittest.TestCase):
    def test_cases_replay(self):
        for case in MANIFEST["cases"]:
            problem, evidence = read(case)
            self.assertEqual(check.digest(problem), case["problem_sha256"], case["name"])
            result = check.check(problem, evidence)
            for key, value in case["expect"].items():
                self.assertEqual(lookup(result, key), value, f"{case['name']}: {key}")

    def test_mutations_are_refused(self):
        self.assertGreaterEqual(len(MANIFEST["refused"]), 8)
        for case in MANIFEST["refused"]:
            problem, evidence = read(case)
            self.assertEqual(evidence["problem_sha256"], check.digest(problem), "fresh digests")
            with self.assertRaises(check.Rejected, msg=case["name"]) as caught:
                check.check(problem, evidence)
            if case["reason"]:
                self.assertIn(case["reason"], str(caught.exception), case["name"])

    def test_specification_table(self):
        names = {c["name"]: c for c in MANIFEST["cases"]}
        taps = {n: check.check(*read(names[n])).get("winner", {}).get("taps") for n in names}
        self.assertEqual([taps[f"pilot-cap{c}"] for c in (0, 1, 2, 3, 6)],
                         [None, None, ["1", "1", "1"], ["-1", "0", "0", "1"], ["-1", "0", "0", "1"]])
        self.assertEqual(taps["zero-output"], ["1"])
        self.assertEqual(taps["zero-leading-column"], ["0", "1"])
        self.assertEqual(taps["cubic-Q"], ["-1/2", "0", "0", "7/2", "1"])
        self.assertEqual(taps["cubic-Z"], ["1", "2", "4", "1"])
        result = check.check(*read(names["pilot-cap6-limited"]))
        self.assertEqual((result["status"], result["lower_bound_terms"], result["winner"]["terms"]), ("best_known", 2, 3))

    def test_records_match_check_linear(self):
        linear = load("check_linear", "verification/check_linear.py")
        problem, evidence = read(next(c for c in MANIFEST["cases"] if c["name"] == "pilot-cap6"))
        A, c, x, cap, _, _ = check.read_problem(problem)
        u = check.moments(A, c, x, len(A) + cap)
        n = len(A)
        for record in evidence["exclusions"]:
            j = record["degree"]
            if not record["through"]:
                continue
            entries = [[r, i, str(u[i + r])] for r in range(n) for i in range(j + 1) if u[i + r]]
            m = linear.Matrix({"rows": n, "columns": j + 1, "entries": sorted(entries)})
            z = [0] * j + [1]
            cols = linear.supports(m)
            live = [i for i in range(j + 1) if cols[i]]
            counts = linear._exhaust(m, z, {"exhaustion": record["records"], "counts": record["counts"]},
                                     cols, live, record["through"] + 1)
            self.assertEqual(counts, record["counts"])

    def test_cli(self):
        case = MANIFEST["cases"][3]
        run = subprocess.run([sys.executable, "-IB", str(ROOT / "verification" / "check_law_support.py"),
                              str(FIXTURES / case["problem"]), str(FIXTURES / case["evidence"])],
                             capture_output=True, text=True, check=False)
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "e.json"
            run = subprocess.run([sys.executable, "-IB", str(ROOT / "companions" / "discovery" / "law_support.py"),
                                  str(FIXTURES / case["problem"]), "--out", str(out)], capture_output=True, text=True, check=False)
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertEqual(out.read_bytes(), (FIXTURES / case["evidence"]).read_bytes())


class Limits(unittest.TestCase):
    def test_problem_limits(self):
        problem, _ = read(MANIFEST["cases"][0])
        for change in ({"degree_cap": 65}, {"max_terms": 7}, {"max_terms": 0}, {"domain": "R"},
                       {"scope": "unknown_scope"}, {"model": {"matrix": [["1", "2"]], "output": ["1"], "initial": ["1"]}}):
            with self.assertRaises(check.Rejected, msg=change):
                check.read_problem(dict(copy.deepcopy(problem), **change))
        with self.assertRaises(check.Rejected):
            check.moments([[2] * 64] * 64, [1] * 64, [1] * 64, 1000)


if __name__ == "__main__":
    unittest.main()
