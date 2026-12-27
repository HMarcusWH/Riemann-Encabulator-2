"""Explicit policy preference, unchanged independent product admission."""
from copy import deepcopy
from pathlib import Path
import unittest
from unittest.mock import patch

from .check import admit
from .common import MAX_BITS, BudgetStop, read
from .engine import solve
from .product import propose
from .test_product import independent_hidden_example, wire
from .test_scored_refinement import permute


class Refinement(unittest.TestCase):
    def test_adaptive_predicts_late_interactions_within_one_attempt(self):
        template = read(Path(__file__).parent / "examples" / "late-coupling.json")
        for weight in ("1", "-2", "7/3"):
            template["vector_field"][0][-1]["coef"] = weight
            for order, preferred in ((range(6), "refine"), (reversed(range(6)), "qualified")):
                goal = permute(template, tuple(order))
                with self.subTest(weight=weight, preferred=preferred):
                    reference = solve(goal, "auto", 500_000, MAX_BITS, policy=preferred)
                    result = solve(goal, "auto", 2_200, MAX_BITS, max_attempts=1, policy="adaptive")
                    self.assertEqual(result["status"], "verified", result)
                    self.assertEqual(result["metrics"]["attempts"], 1)
                    self.assertEqual(result["evidence"], reference["evidence"])
                    self.assertEqual(admit(goal, result["evidence"])["result"], result["result"])
                    support, = [s for s in result["stages"] if s["step"] == "polynomial_support"]
                    self.assertEqual(result["metrics"]["work"],
                                     reference["metrics"]["work"] + support["operations"])
                    stopped = solve(goal, "auto", result["metrics"]["work"] - 1, MAX_BITS,
                                    max_attempts=1, policy="adaptive")
                    self.assertEqual(stopped["status"], "open")
                    self.assertNotIn("evidence", stopped)

    def test_late_coefficient(self):
        goal = read(Path(__file__).parent / "examples" / "late-coupling.json")
        for weight in ("1", "-2", "7/3"):
            goal["vector_field"][0][-1]["coef"] = weight
            fixed = solve(goal, "auto", 2_000_000, MAX_BITS)
            refined = solve(goal, "auto", 2_000_000, MAX_BITS, policy="refine")
            self.assertEqual(fixed["status"], "open")
            self.assertEqual(refined["status"], "verified")
            self.assertTrue(any(e["status"] == "refine" for e in refined["trace"]))
            proof = refined["evidence"]
            result = admit(goal, proof)["result"]
            self.assertEqual(sorted(result["sizes"]), [1, 1, 1, 1, 2])
            self.assertEqual(result["selected_coefficients"], 2)
            bad = deepcopy(proof)
            bad["proof"]["certificate"]["decomposition"]["inverse"][0][0] = "2"
            with self.assertRaises(ValueError):
                admit(goal, bad)

    def test_budget_is_open(self):
        goal = read(Path(__file__).parent / "examples" / "late-coupling.json")
        outcome = solve(goal, "auto", 1, MAX_BITS, policy="refine")
        self.assertEqual(outcome["status"], "open")

    def test_adaptive_support_routes_sparse_and_dense_fields(self):
        examples = [(wire([{(2, 0): 1}, {(0, 3): 1}], 2), "qualified"),
                    (independent_hidden_example(), "refine")]
        for goal, preferred in examples:
            with self.subTest(preferred=preferred):
                result = solve(goal, "auto", 500_000, MAX_BITS, policy="adaptive")
                self.assertEqual(result["status"], "verified", result)
                self.assertEqual(admit(goal, result["evidence"])["result"], result["result"])
                self.assertTrue(any(event["route"] == "polynomial_support" and event["work"] > 0
                                    for event in result["trace"]))
                self.assertEqual(next(event["product_policy"] for event in result["trace"]
                                      if "product_policy" in event), preferred)

    def test_adaptive_uses_next_candidate_with_its_own_attempt(self):
        goal = wire([{(2, 0): 1}, {(0, 3): 1}], 2)

        def decline_prefix(problem, budget, *, refinement_trace=None):
            if refinement_trace is None:
                raise BudgetStop("test: prefix search leaves the goal open")
            return propose(problem, budget, refinement_trace=refinement_trace)

        with patch("strategy.product.propose", side_effect=decline_prefix):
            kept_open = solve(goal, "auto", 500_000, MAX_BITS, max_attempts=1, policy="adaptive")
            result = solve(goal, "auto", 500_000, MAX_BITS, max_attempts=2, policy="adaptive")
        self.assertEqual(kept_open["status"], "open")
        self.assertEqual(result["status"], "verified", result)
        self.assertEqual(result["metrics"]["attempts"], 2)
        self.assertEqual(admit(goal, result["evidence"])["result"], result["result"])
