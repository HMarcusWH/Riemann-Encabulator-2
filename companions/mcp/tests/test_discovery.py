"""Small mathematical and negative controls for the discovery interface."""

from copy import deepcopy
from fractions import Fraction
from itertools import product
import json
import unittest

from encabulator_mcp import discovery as d
from encabulator_mcp.proofs import verify_proof


class DiscoveryTests(unittest.TestCase):
    def test_short_law_stops_before_unneeded_high_powers(self):
        value = "1" + "0" * 200
        matrix = [[value if i == j else "0" for j in range(8)] for i in range(8)]
        result = d.discover_recurrence(matrix, ["1"] * 8)
        self.assertEqual(result["coefficients"], [value])
        self.assertTrue(result["minimal"])
        zero = d.discover_recurrence(matrix, ["1"] * 8, ["0"] * 8)
        self.assertEqual(zero["order"], 0)
        self.assertEqual(zero["status"], "verified")

    def test_wide_seed_preserves_model_verification(self):
        # A redundant 31-step law has a seed wider than the decimal input cap.
        value = "1" + "0" * 150
        decision = d.check_recurrence([[value]], ["1"], ["0"] * 30 + [value], ["1"])
        self.assertEqual(decision["status"], "verified")
        self.assertFalse(decision["minimal"])
        self.assertIn("seed_omitted", decision)

    def test_fast_fit_agrees_with_independent_hankel_reduction(self):
        engine, _ = d._engine()
        for bits in product(("0", "1/2"), repeat=8):
            seq = list(map(Fraction, bits))
            for order in range(5):
                width = len(seq) - order
                span = engine.Span(width, engine.Work(10000, 4096))
                for j in range(order):
                    span.insert(seq[j:j+width])
                if not any(span.reduce(seq[order:])[0]):
                    break
            else:
                order = None
            self.assertEqual(d.fit_recurrence(list(bits)).get("order"), order, bits)
        impulse = ["0"] * 31 + ["1"] + ["0"] * 96
        self.assertEqual(d.fit_recurrence(impulse)["coefficients"], ["0"] * 32)
        self.assertEqual(d.fit_recurrence(["1", "1/2", "1/4", "1/8"])["coefficients"], ["1/2"])

    def test_examples_are_executable(self):
        for name, args in d.EXAMPLES.items():
            with self.subTest(name=name):
                result = getattr(d, name)(**args)
                # distinguish_models reports a replayed optimum over its stated menu.
                self.assertIn(result["status"], ("accepted", "verified", "conditional", "proposed", "optimal"))
                self.assertTrue(result.get("verified", True))
                self.assertEqual(json.loads(json.dumps(result, allow_nan=False)), result)

    def test_hidden_mode_requires_a_fresh_check(self):
        matrix = [["2", "0"], ["0", "3"]]
        output = ["1", "1"]
        law = d.discover_recurrence(matrix, output, ["5", "0"])
        self.assertEqual(law["coefficients"], ["2"])
        self.assertEqual(law["scope"], "given_initial_state")
        self.assertEqual(law["seed"], ["5"])
        self.assertEqual(d.check_recurrence(matrix, output, ["2"])["status"], "rejected")
        self.assertEqual(d.check_recurrence(matrix, output, ["2"], ["0", "1"])["status"], "rejected")
        universal = d.discover_recurrence(matrix, output)
        self.assertEqual(universal["coefficients"], ["-6", "5"])
        self.assertTrue(universal["minimal"])
        self.assertEqual(universal["scope"], "all_initial_states")
        reused = d.check_recurrence(matrix, output, universal["coefficients"], ["1", "0"])
        self.assertEqual(reused["status"], "verified")
        self.assertFalse(reused["minimal"])
        self.assertEqual(d.forecast_recurrence(["-6", "5"], reused["seed"], 3)["terms"],
                         ["4", "8", "16"])

    def test_samples_do_not_establish_a_model(self):
        fit = d.fit_recurrence(["0", "1", "1", "2", "3", "5"])
        self.assertEqual(fit["status"], "proposed")
        self.assertEqual(fit["coefficients"], ["1", "1"])
        self.assertEqual(d.fit_recurrence(["0", "0", "1"])["status"], "open")
        self.assertEqual(d.fit_recurrence(["0", "0"])["order"], 0)
        self.assertEqual(d.discover_recurrence([["1"]], ["0"])["coefficients"], [])
        self.assertEqual(d.forecast_recurrence([], [], 2)["terms"], ["0", "0"])
        self.assertEqual(d.forecast_recurrence(["1/2"], ["1"], 2)["terms"], ["1/2", "1/4"])
        self.assertEqual(d.forecast_recurrence(["9"*100], ["1"], 20)["status"], "open")

    def test_bad_inputs(self):
        for bad in ["2/2", "1/0", "0.5", "01", True, 1, "1"*4097]:
            with self.assertRaises(ValueError):
                d.discover_recurrence([["1"]], [bad])
        with self.assertRaises(ValueError):
            d.discover_recurrence([["1", "2"]], ["1"])
        with self.assertRaises(ValueError):
            d.forecast_recurrence(["2"], [], 3)
        with self.assertRaises(ValueError):
            d.forecast_recurrence(["2"], ["1"], True)
        with self.assertRaises(ValueError):
            d.solve_strategy({"kind": "orderedWordSumV1", "weightStream": "data"})
        with self.assertRaises(ValueError):
            d.solve_strategy({"kind": "unsupported", "dimension": 1})
        with self.assertRaises(ValueError):
            d.solve_strategy(d.EXAMPLES["solve_strategy"]["problem"], max_work=2_000_001)

    def test_filter_binds_an_independent_goal(self):
        problem = d.EXAMPLES["solve_strategy"]["problem"]
        result = d.solve_strategy(problem)
        self.assertEqual(result["evidence"], d.EXAMPLES["check_strategy"]["evidence"])
        evidence = deepcopy(result["evidence"])
        goal = {"type": "positiveRealFilterOptimum", "value": "1",
                "problemSha256": "47cd74f5023c28b8b23cc49a2b638c63d58c5cf6ba00239d5e3b49a5e3d76143"}
        self.assertEqual(result["result"], goal)
        proof = result["portable_proof"]
        self.assertEqual(verify_proof(proof, goal, "filter")["status"], "established")
        self.assertEqual(verify_proof(proof, dict(goal, value="2"), "filter")["status"], "rejected")
        self.assertEqual(d.solve_strategy(problem, max_work=1)["status"], "open")
        self.assertEqual(d.check_strategy(problem, evidence, max_work=1)["status"], "open")
        altered = dict(problem, rowMajor=["3", "1", "-2", "1"])
        self.assertEqual(d.check_strategy(altered, evidence)["status"], "rejected")
        evidence["proof"]["certificate"]["value"] = "2"
        self.assertEqual(d.check_strategy(problem, evidence)["status"], "rejected")

    def test_every_inline_strategy_family(self):
        a = [["1", "0"], ["0", "2"]]
        eye = [["1", "0"], ["0", "1"]]
        field = [[{"exp": [1, 0], "coef": "1"}], [{"exp": [0, 1], "coef": "2"}]]
        obs = dict(rows=eye, rhs=["3", "5"], target=["1", "0"], word=[0])
        cases = {
            "linear_solve": dict(matrix=a, rhs=["3", "4"]),
            "observable": dict(operators=[a], **obs),
            "quotient": dict(operators=[a], outputs=[["1", "0"]]),
            "tangent_observable": dict(vector_field=field, points=[["0", "0"]], **obs),
            "polynomial": dict(vector_field=field, outputs=[["1", "0"]]),
            "polynomial_blocks": dict(vector_field=field, metric=eye),
            "block_decomposition": dict(operators=[a], metric=eye),
            "orderedWordSumV1": dict(operators=[a, eye], initial=["2", "3"], masks=[[0, 1], [0, 1]]),
        }
        for kind, args in cases.items():
            with self.subTest(kind=kind):
                problem = dict(kind=kind, dimension=2, **args)
                answer = d.solve_strategy(problem)
                self.assertEqual(answer["status"], "verified")
                replay = d.check_strategy(problem, answer["evidence"])
                self.assertEqual(replay["status"], "accepted")
                self.assertEqual(answer["result"], replay["result"])


if __name__ == "__main__":
    unittest.main()
