"""Explicit policy preference, unchanged independent product admission."""
from copy import deepcopy
from pathlib import Path
import unittest

from .check import admit
from .common import MAX_BITS, read
from .engine import solve


class Refinement(unittest.TestCase):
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
