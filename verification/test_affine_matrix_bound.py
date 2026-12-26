"""Acceptance and rejection tests for affine matrix family bounds (issue #52, U9b).

    python3 -IB -m unittest discover -s verification -p test_affine_matrix_bound.py

The committed fixtures replay with the independent checker alone. Each mutation of a
certificate, a counterexample or a source declaration must be refused.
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
FIXTURES = ROOT / "qa" / "integration" / "research-capabilities" / "affine"


def load(name, relative):
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


check = load("check_affine_matrix_bound", "verification/check_affine_matrix_bound.py")
MANIFEST = json.loads((FIXTURES / "manifest.json").read_bytes())


def fixture(name):
    case = next(c for c in MANIFEST["cases"] if c["name"] == name)
    return (json.loads((FIXTURES / case["goal"]).read_bytes()), json.loads((FIXTURES / case["evidence"]).read_bytes()))


class Fixtures(unittest.TestCase):
    def test_every_case_replays(self):
        for case in MANIFEST["cases"]:
            goal = json.loads((FIXTURES / case["goal"]).read_bytes())
            evidence = json.loads((FIXTURES / case["evidence"]).read_bytes())
            self.assertEqual(check.digest(goal), case["goal_sha256"], case["name"])
            result = check.check(goal, evidence)
            for key, value in case["expect"].items():
                self.assertEqual(result[key], value, f"{case['name']}: {key}")

    def test_refused_goals(self):
        for case in MANIFEST["refused"]:
            goal = json.loads((FIXTURES / case["goal"]).read_bytes())
            with self.assertRaises(check.Rejected) as caught:
                check.read_goal(goal)
            self.assertIn(case["reason"], str(caught.exception))

    def test_specification_controls(self):
        self.assertEqual(check.check(*fixture("remainder-1-24"))["least_determinant"], "17/576")
        self.assertEqual(check.check(*fixture("remainder-1-12/specification"))["value"], "-1/6")
        self.assertEqual(check.check(*fixture("degenerate"))["vertices"], 1)
        # The family holds while its entrywise hull fails.
        self.assertEqual(check.check(*fixture("family"))["status"], "positive")
        self.assertEqual(check.check(*fixture("box-hull"))["status"], "negative")

    def test_cli(self):
        case = MANIFEST["cases"][0]
        run = subprocess.run([sys.executable, "-IB", str(ROOT / "verification" / "check_affine_matrix_bound.py"),
                              str(FIXTURES / case["goal"]), str(FIXTURES / case["evidence"])],
                             capture_output=True, text=True, check=False)
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        self.assertTrue(json.loads(run.stdout)["checked"])
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "e.json"
            run = subprocess.run([sys.executable, "-IB", str(ROOT / "companions" / "discovery" / "analysis" / "affine_family.py"),
                                  str(FIXTURES / case["goal"]), "--out", str(out)], capture_output=True, text=True, check=False)
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertEqual(out.read_bytes(), (FIXTURES / case["evidence"]).read_bytes())


class Rejection(unittest.TestCase):
    def refuse(self, name, mutate, message=None, goal_mutate=None):
        goal, evidence = fixture(name)
        mutate(evidence)
        if goal_mutate:
            goal_mutate(goal)
            evidence["problem_sha256"] = check.digest(goal)
        with self.assertRaises(check.Rejected) as caught:
            check.check(goal, evidence)
        if message:
            self.assertIn(message, str(caught.exception))

    def test_vertex_coverage(self):
        self.refuse("family", lambda e: e["vertices"].reverse(), "out of order")
        self.refuse("family", lambda e: e["vertices"].pop(), "missing")
        self.refuse("family", lambda e: e["vertices"].append(copy.deepcopy(e["vertices"][0])), "repeated")

    def test_factor_mutations(self):
        self.refuse("family", lambda e: e["vertices"][0]["factor"]["L"][1].__setitem__(0, "1"), "differs")
        self.refuse("family", lambda e: e["vertices"][0]["factor"]["D"].__setitem__(1, "-1"), "not positive")
        self.refuse("family", lambda e: e["vertices"][0]["factor"]["L"][0].__setitem__(1, "1"), "unit lower")

    def test_remainder_needs_its_bound(self):
        # An exact LDL ignores the remainder; the weighted bound must be used.
        def as_ldl(e):
            for v in e["vertices"]:
                v["method"] = "ldl"
                del v["weights"]
        self.refuse("remainder-1-24", as_ldl, "ignores a nonzero remainder")
        self.refuse("remainder-1-24", lambda e: e["vertices"][0].__setitem__("weights", ["0", "1"]), "positive")
        self.refuse("remainder-1-24", lambda e: e["vertices"][0].__setitem__("weights", ["1"]), "positive")

    def test_sign_corners(self):
        self.refuse("sign-corners", lambda e: e["vertices"][0]["corners"].pop(), "every sign corner")
        self.refuse("sign-corners", lambda e: e["vertices"][0]["corners"][0]["signs"].__setitem__(1, -1), "every sign corner")
        # The family itself is not positive at the corner (+, -) once the radius grows to 2.
        self.refuse("sign-corners", lambda e: None, "differs",
                    goal_mutate=lambda g: g.__setitem__("remainder_radius", [["0", "2"], ["2", "0"]]))

    def test_counterexample_mutations(self):
        name = "remainder-1-12/specification"
        self.refuse(name, lambda e: e["counterexample"]["point"].__setitem__("t", "1"), "outside its interval")
        self.refuse(name, lambda e: e["counterexample"].__setitem__("remainder", [["-1/6", "0"], ["0", "-1/12"]]),
                    "exceeds its radius")
        self.refuse(name, lambda e: e["counterexample"].__setitem__("direction", ["0", "0"]), "nonzero")
        self.refuse(name, lambda e: e["counterexample"].__setitem__("value", "-1/7"), "not the quadratic form")
        self.refuse(name, lambda e: e["counterexample"].__setitem__("direction", ["1", "0"]), "positive")
        self.refuse(name, lambda e: e["counterexample"]["remainder"][0].__setitem__(1, "1/100"), "symmetric")

    def test_source_realization(self):
        goal, evidence = fixture("source-negative")
        self.assertTrue(check.check(goal, evidence)["source_refuted"])
        evidence["counterexample"]["realized"]["u"] = "1/2"
        with self.assertRaises(check.Rejected):
            check.check(goal, evidence)
        del evidence["counterexample"]["realized"]
        self.assertFalse(check.check(goal, evidence)["source_refuted"])

    def test_assumptions_and_binding(self):
        self.refuse("source-positive", lambda e: e.__setitem__("assumptions", []), "declared source claims")
        self.refuse("family", lambda e: e.__setitem__("assumptions", ["anything"]))
        self.refuse("family", lambda e: e.__setitem__("problem_sha256", "0" * 64), "another goal")
        self.refuse("family", lambda e: e.__setitem__("status", "open"))

    def test_goal_limits(self):
        goal, _ = fixture("family")
        bad = [dict(goal, lower="0.5"), dict(goal, midpoint=[["1", "2"], ["0", "1"]]),
               dict(goal, remainder_radius=[["-1", "0"], ["0", "0"]]),
               dict(goal, parameters=[dict(goal["parameters"][0], lo="1", hi="0")]),
               dict(goal, parameters=goal["parameters"] * 2),
               dict(goal, midpoint=[["1"] * 10] * 10)]
        for doc in bad:
            with self.assertRaises(check.Rejected):
                check.read_goal(doc)
        with self.assertRaises(check.Rejected):
            check.strict_load(b'{"lower": 0.5}')


if __name__ == "__main__":
    unittest.main()
