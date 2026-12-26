"""Scope, transfer, arithmetic, budget and tamper controls for the offline recurrence selector."""

from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "companions/discovery/recurrence_route.py"
EXAMPLE = SCRIPT.parent / "examples/recurrence-route.json"
spec = importlib.util.spec_from_file_location("_routes", SCRIPT)
route = importlib.util.module_from_spec(spec)
spec.loader.exec_module(route)
check = route.judge.check


class ScopeFirst(unittest.TestCase):
    def setUp(self):
        self.p = json.loads(EXAMPLE.read_bytes())

    def test_refit_and_ties(self):
        answer = route.propose(self.p)
        self.assertEqual(answer["route"], "support")
        self.assertEqual(answer["law"]["taps"], ["-2", "1"])
        self.assertEqual(answer["attempts"][0]["outcome"], "screen_mismatch")
        self.p["stored"] = [["-2", "1"], ["-2", "1"]]
        answer = route.propose(self.p)
        self.assertEqual(answer["route"], "transfer")
        self.assertEqual(answer["attempts"][0]["slot"], 0)
        self.assertEqual(answer, route.propose(self.p))

    def test_all_states_cannot_borrow_orbit(self):
        orbit = route.propose(self.p)["evidence"]
        self.p["scope"] = "all_states"
        del self.p["model"]["initial"]
        forged = dict(orbit, scope=self.p["scope"], problem_sha256=route.law.digest(self.p))
        with self.assertRaises(ValueError):
            check(self.p, forged)
        universal = route.propose(self.p)
        self.assertEqual(universal["route"], "observable")
        self.assertEqual(universal["law"]["taps"], ["6", "-5", "1"])
        for arm in ("hankel", "ratio"):
            self.assertFalse(route.propose(self.p, strategy=arm)["checked"])

    def test_later_mismatch(self):
        self.p["model"] = dict(matrix=[["0","1"],["1","1"]], output=["1","0"], initial=["1","1"])
        self.p["stored"] = [["-1","1"]]
        result = route.propose(self.p)
        self.assertEqual(result["attempts"][0]["outcome"], "rejected")
        self.assertEqual(result["route"], "hankel")
        self.assertEqual(result["law"]["taps"], ["-1", "-1", "1"])
        self.p["model"]["matrix"][0][0] = "2"
        with self.assertRaises(ValueError):
            check(self.p, result["evidence"])

    def test_sample_ratio(self):
        p = dict(format=route.judge.PROBLEM, scope="samples", degree_cap=3,
                 samples=["1", "1", "2", "6", "24", "120", "720", "5040"])
        answer = route.propose(p)
        self.assertEqual(answer["route"], "ratio")
        self.assertEqual(answer["status"], "sample_fit")
        altered = deepcopy(answer["evidence"])
        altered["law"]["denominator"] = ["0", "1"]
        with self.assertRaises(ValueError):
            check(p, altered)
        p["samples"][-1] = "5041"
        with self.assertRaises(ValueError):
            check(p, dict(answer["evidence"], problem_sha256=route.law.digest(p)))
        p["samples"] = ["1", "2", "4", "8"]
        answer = route.propose(p)
        self.assertEqual(answer["route"], "fixed")
        self.assertEqual(answer["status"], "sample_fit")

    def test_limits(self):
        for limit in (0, 25, 45):
            answer = route.propose(self.p, {"work": limit})
            self.assertEqual(answer["status"], "open")
            self.assertNotIn("evidence", answer)
            self.assertGreaterEqual(answer["remaining"], 0)
        for limit in (-1, True, 2_000_001):
            with self.assertRaises(ValueError):
                route.propose(self.p, {"work": limit})
        self.p["scope"] = "samples"
        with self.assertRaises(ValueError):
            route.propose(self.p)
        p = dict(format=route.judge.PROBLEM, scope="samples", degree_cap=8,
                 samples=[str(10**230+i**8) for i in range(16)])
        answer = route.propose(p, strategy="hankel")
        self.assertTrue(any(x["outcome"] == "arithmetic_capacity" for x in answer["attempts"]))

    def test_canonical_model_and_empty_output(self):
        self.p["model"]["output"] = ["0", "0"]
        self.p["stored"] = []
        self.p["degree_cap"] = 0
        self.assertEqual(route.propose(self.p)["law"], {"taps": ["1"]})
        self.p["model"]["output"][1] = "0\n"
        with self.assertRaises(ValueError):
            route.propose(self.p)

    def test_cli(self):
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "law.json"
            proposal = subprocess.check_output([sys.executable, "-IB", SCRIPT, EXAMPLE, "--out", path])
            report = subprocess.check_output([sys.executable, "-IB", ROOT / "verification/check_recurrence_route.py",
                                              EXAMPLE, path])
            self.assertEqual(json.loads(report)["law"], json.loads(proposal)["law"])
            self.assertNotIn("attempts", json.loads(path.read_bytes()))
