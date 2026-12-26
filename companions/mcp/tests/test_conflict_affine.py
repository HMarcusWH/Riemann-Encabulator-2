"""MCP adapters for linear conflicts (U9a) and affine matrix family bounds (U9b), issue #52."""

import json
import unittest

from encabulator_mcp import analytic, linear
from encabulator_mcp.failures import ToolFailure


class LinearConflict(unittest.TestCase):
    def test_example_returns_the_unique_protected_repair(self):
        result = linear.linear_conflict(**linear.EXAMPLES["linear_conflict"])
        self.assertEqual(json.loads(json.dumps(result, allow_nan=False)), result)
        self.assertEqual(result["status"], "inclusion_minimal")
        self.assertEqual(result["replay"]["conflict"], ["x", "y", "sum"])
        self.assertEqual(result["replay"]["repair"]["repairs"], [["sum", "3", "unique"]])
        self.assertNotIn("evidence", result)

    def test_detail_and_smallest(self):
        args = json.loads(json.dumps(linear.EXAMPLES["linear_conflict"]))
        args["rows"].append({"id": "z7", "coefficients": [[2, 1]], "rhs": 7})
        result = linear.linear_conflict(**args, smallest=True, detail=True)
        self.assertEqual(result["replay"]["smallest"]["cardinality"], 2)
        self.assertEqual(result["evidence"]["conflict"]["support"], ["z", "z7"])

    def test_consistent_rows(self):
        rows = [{"id": "a", "coefficients": [[0, 1]], "rhs": "1/2"}]
        self.assertEqual(linear.linear_conflict(rows=rows, columns=1)["status"], "consistent")

    def test_invalid_problems_are_refused_before_search(self):
        rows = [{"id": "a", "coefficients": [[3, 1]], "rhs": 1}]
        with self.assertRaises(ToolFailure):
            linear.linear_conflict(rows=rows, columns=1)
        rows = [{"id": "a", "coefficients": [[0, 1]], "rhs": 1}]
        with self.assertRaises(ToolFailure):
            linear.linear_conflict(rows=rows, columns=1, protected=["b"])


class AffineMatrixBound(unittest.TestCase):
    def test_example_is_positive_over_the_family(self):
        result = analytic.affine_matrix_bound(**analytic.EXAMPLES["affine_matrix_bound"])
        self.assertEqual(json.loads(json.dumps(result, allow_nan=False)), result)
        self.assertEqual((result["status"], result["replay"]["vertices"]), ("positive", 2))
        self.assertEqual(result["replay"]["least_determinant"], "1/9")

    def test_remainder_controls(self):
        args = json.loads(json.dumps(analytic.EXAMPLES["affine_matrix_bound"]))
        args["remainder_radius"] = [["1/24", "0"], ["0", "1/24"]]
        self.assertEqual(analytic.affine_matrix_bound(**args)["replay"]["least_determinant"], "17/576")
        args["remainder_radius"] = [["1/12", "0"], ["0", "1/12"]]
        result = analytic.affine_matrix_bound(**args, detail=True)
        self.assertEqual(result["status"], "negative")
        self.assertIn("counterexample", result["evidence"])

    def test_source_claim_stays_an_assumption(self):
        args = {"midpoint": [["2"]], "remainder_radius": [["0"]], "lower": "0", "source_claim": "u = 2 s^2 - 1",
                "parameters": [{"id": "u", "lo": "-1", "hi": "1", "matrix": [["1"]],
                                "source": {"variable": "s", "lo": "-1", "hi": "1", "polynomial": [[2, "2"], [0, "-1"]]}}]}
        result = analytic.affine_matrix_bound(**args)
        self.assertEqual(result["assumptions"], ["source-to-family map: u = 2 s^2 - 1"])
        args["parameters"][0]["lo"] = "1"  # the endpoint-value shortcut
        with self.assertRaisesRegex(ToolFailure, "does not enclose"):
            analytic.affine_matrix_bound(**args)


if __name__ == "__main__":
    unittest.main()
