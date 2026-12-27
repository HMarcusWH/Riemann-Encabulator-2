"""Scope, transfer, arithmetic, budget and tamper controls for the offline recurrence selector."""

from copy import deepcopy
import importlib.util
import json
from pathlib import Path
from random import Random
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

    def test_integral_equations_match_the_rational_solver(self):
        random = Random(27122026)
        for h in (1, 3, 5, 12):
            for w in (0, 1, 3, 6):
                for _ in range(10):
                    rows = [[random.randrange(-2, 3) for _ in range(w)] for _ in range(h)]
                    target = [random.randrange(-2, 3) for _ in range(w)]
                    exact = [sum(a*b for a, b in zip(row, target)) for row in rows]
                    for rhs in (exact, exact[:-1] + [exact[-1]+1]):
                        self.assertEqual(route._integer_fit(rows, rhs), route.solver.solve(rows, rhs)[0])
        for rows, rhs in (([[0, 2, 0], [0, 4, 0]], [1, 2]),
                          ([[0, 0], [0, 0]], [0, 1]), ([[2, 1], [1, -3]], [-7, 10])):
            self.assertEqual(route._integer_fit(rows, rhs), route.solver.solve(rows, rhs)[0])

    def test_integral_and_rational_samples_agree_under_rescaling(self):
        from fractions import Fraction
        for seq in ([1, 1, 2, 6, 24, 120, 720, 5040], [0, 1, 1, 2, 3, 5, 8, 13],
                    [0] * 8, [3, 5, 4, -2, 12, 9, 0, 0]):
            p = dict(format=route.judge.PROBLEM, scope="samples", degree_cap=4,
                     stored=[["-3", "0", "1"]], samples=list(map(str, seq)))
            rational = dict(p, samples=[str(Fraction(x, 7)) for x in seq])
            for method in ("auto", "fixed", "support", "hankel", "ratio"):
                a, b = [route.propose(goal, strategy=method) for goal in (p, rational)]
                for key in ("law", "attempts", "remaining", "status"):
                    self.assertEqual(a.get(key), b.get(key))
                if a["checked"]:
                    self.assertEqual(check(p, a["evidence"])["status"], "sample_fit")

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

    def test_large_bank_cannot_starve_the_full_scan(self):
        self.p["stored"] = [[str(-v), "1"] for v in range(3, 35)]
        for scope, method, taps in (("given_initial_state", "hankel", ["-2", "1"]),
                                    ("all_states", "observable", ["6", "-5", "1"])):
            problem = dict(self.p, scope=scope)
            _, n, setup = route.judge.inputs(problem)
            budget = setup + route._scan_cost(n, 2, setup)
            planned = route.propose(problem, {"work": budget})
            self.assertEqual(len(planned["attempts"]), 1)
            self.assertEqual(planned["attempts"][0]["scan_through"], 2)
            self.assertEqual(planned["remaining"], 0)
            self.assertEqual(planned["route"], method)
            self.assertEqual(check(problem, planned["evidence"])["law"]["taps"], taps)
            self.assertFalse(route.propose(problem, {"work": budget}, strategy="transfer")["checked"])
            self.assertEqual(route.propose(problem, strategy="support")["checked"], scope != "all_states")

    def test_single_elimination_matches_separate_rational_degree_fits(self):
        rng = Random(50126)
        for n in range(1, 7):
            def vector():
                return [str(rng.randint(-2, 2)) for _ in range(n)]

            for _ in range(10):
                model = dict(matrix=[vector() for _ in range(n)], output=vector())
                for scope, method in (("all_states", "observable"), ("given_initial_state", "hankel")):
                    if scope == "given_initial_state":
                        model["initial"] = vector()
                    problem = dict(format=route.judge.PROBLEM, scope=scope, model=model, degree_cap=n)
                    auto = route.propose(problem)
                    explicit = route.propose(problem, strategy=method)
                    self.assertEqual(auto["route"], method)
                    self.assertEqual(auto["evidence"], explicit["evidence"])
                    self.assertTrue(check(problem, auto["evidence"])["checked"])
                    degree = len(auto["law"]["taps"]) - 1
                    if degree:
                        short = route.propose(dict(problem, degree_cap=degree-1))
                        self.assertFalse(short["checked"])
                        self.assertNotIn("evidence", short)

    def test_scan_capacity_falls_back_to_bounded_routes(self):
        # One mode grows rapidly. A full-width elimination
        # estimate exceeds capacity but the narrow stored law still replays.
        n = 16
        matrix = [["0"]*n for _ in range(n)]
        matrix[0][0], matrix[1][1] = "2", str(10**35)
        vector = ["1", "1"] + ["0"]*(n-2)
        model = dict(matrix=matrix, output=vector, initial=["1"] + ["0"]*(n-1))
        problem = dict(self.p, model=model, scope="all_states", degree_cap=n,
                       stored=[[str(2*10**35), str(-2-10**35), "1"]])
        result = route.propose(problem)
        self.assertEqual(result["route"], "transfer")
        self.assertNotIn("scan_through", result["attempts"][0])
        self.assertTrue(check(problem, result["evidence"])["checked"])

    def test_benchmark_control_rejects_vacuous_or_wrong_scope_answers(self):
        path = ROOT / "research/recurrence-benchmarks/route_selection.py"
        spec = importlib.util.spec_from_file_location("_benchmark", path)
        benchmark = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(benchmark)
        sample = dict(format=route.judge.PROBLEM, scope="samples", degree_cap=4, samples=["1", "2"])
        fit = route.propose(sample)
        self.assertTrue(benchmark.control(sample, fit))
        for taps in (["1", "1", "1"], ["-4", "2"], []):
            self.assertFalse(benchmark.control(sample, dict(fit, law={"taps": taps})))
        orbit = route.propose(self.p)
        universal = dict(self.p, scope="all_states", model=dict(self.p["model"]))
        del universal["model"]["initial"]
        self.assertFalse(benchmark.control(universal, dict(orbit, scope="all_states")))
        self.assertTrue(benchmark.control(universal, route.propose(universal)))

    def test_cli(self):
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "law.json"
            proposal = subprocess.check_output([sys.executable, "-IB", SCRIPT, EXAMPLE, "--out", path])
            report = subprocess.check_output([sys.executable, "-IB", ROOT / "verification/check_recurrence_route.py",
                                              EXAMPLE, path])
            self.assertEqual(json.loads(report)["law"], json.loads(proposal)["law"])
            self.assertNotIn("attempts", json.loads(path.read_bytes()))


if __name__ == "__main__":
    unittest.main()
