"""A valid linked example must answer the selected mathematical question."""
import unittest
from encabulator_mcp import guidance, solver_composition
from encabulator_mcp.failures import ToolFailure

class W68(unittest.TestCase):
    def test_selected_support(self):
        profile = "solver-composition"
        guide = guidance.lookup(profile, "workflow:W68")
        self.assertEqual(guide["entry"], "linked:J07")
        example = guidance.lookup(profile, guide["entry"])
        self.assertEqual(example["tool"], "linked_review")
        args = example["arguments"]
        self.assertEqual(args["question"]["journey"], "J07")
        self.assertEqual(args["question"]["requested_link"], "lp_to_support")
        result = solver_composition.linked_review(**args)
        self.assertTrue(result["conclusion"]["feasible"])
        self.assertFalse(result["conclusion"]["minimum_proved"])

    def test_profile_and_legacy_default(self):
        for profile in ("full", "solver", "linear", "analysis", "formal", "laws"):
            with self.assertRaises(ToolFailure):
                guidance.lookup(profile, "linked:J07")
            self.assertEqual(guidance.lookup(profile, "workflow:W68")["availability"], "other_profile")
        default = guidance.lookup("solver-composition", "linked_review")
        self.assertEqual(default["arguments"]["question"]["journey"], "J06")
