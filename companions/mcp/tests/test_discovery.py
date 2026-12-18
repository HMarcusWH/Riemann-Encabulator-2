"""Small mathematical and negative controls for the discovery interface."""

from copy import deepcopy
import json
import unittest

from encabulator_mcp import discovery as d
from encabulator_mcp.proofs import verify_proof


class DiscoveryTests(unittest.TestCase):
    def test_examples_are_executable(self):
        for name, args in d.EXAMPLES.items():
            with self.subTest(name=name):
                result = getattr(d, name)(**args)
                self.assertIn(result["status"], ("accepted", "verified", "conditional", "proposed"))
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
