"""MCP adapter for fewest-term laws with a certificate of optimality (issue #52, U6a)."""

import json
import os
import unittest

from encabulator_mcp import laws
from encabulator_mcp.failures import ToolFailure

CUBIC = {"matrix": [["0", "0", "-1"], ["1", "0", "-2"], ["0", "1", "-4"]], "output": ["1", "0", "0"],
         "initial": ["1", "0", "0"]}


class LawMinSupport(unittest.TestCase):
    def test_example_is_the_sparse_degree_three_law(self):
        result = laws.law_min_support(**laws.EXAMPLES["law_min_support"])
        self.assertEqual(json.loads(json.dumps(result, allow_nan=False)), result)
        self.assertEqual(result["status"], "optimal")
        self.assertEqual(result["replay"]["winner"]["taps"], ["-1", "0", "0", "1"])
        self.assertNotIn("evidence", result)

    def test_rational_and_integer_optima_differ(self):
        q = laws.law_min_support(model=CUBIC, degree_cap=4, max_terms=4)
        z = laws.law_min_support(model=CUBIC, degree_cap=4, max_terms=4, domain="Z")
        self.assertEqual(q["replay"]["winner"]["taps"], ["-1/2", "0", "0", "7/2", "1"])
        self.assertNotIn("orbit_check", q)  # a rational law never reaches the integer orbit checker
        self.assertEqual(z["replay"]["winner"]["taps"], ["1", "2", "4", "1"])
        self.assertIn(z["orbit_check"]["status"], ("verified", "unavailable"))

    @unittest.skipUnless(os.environ.get("ENCABULATOR_NATIVE"), "needs the native executable")
    def test_integer_winner_is_rechecked_natively(self):
        z = laws.law_min_support(model=CUBIC, degree_cap=4, max_terms=4, domain="Z")
        self.assertEqual(z["orbit_check"], {"status": "verified", "scope": "given_initial_state"})

        detailed = laws.law_min_support(model=CUBIC, degree_cap=4, max_terms=4, domain="Z", detail=True)
        self.assertEqual(detailed["orbit_check"]["taps"], z["replay"]["winner"]["taps"])
        self.assertEqual(detailed["orbit_check"]["validity"], "holds")

    def test_negative_search_and_detail(self):
        result = laws.law_min_support(**dict(laws.EXAMPLES["law_min_support"], degree_cap=1), detail=True)
        self.assertEqual(result["status"], "excluded_through")
        self.assertTrue(result["replay"]["no_law_at_any_support"])
        self.assertEqual(len(result["evidence"]["exclusions"]), 2)

    def test_invalid_model(self):
        with self.assertRaises(ToolFailure):
            laws.law_min_support(model={"matrix": [["1", "2"]], "output": ["1"], "initial": ["1"]},
                                 degree_cap=2, max_terms=2)


if __name__ == "__main__":
    unittest.main()
