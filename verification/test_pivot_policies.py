"""Small deterministic controls for the optional Bareiss policy experiment."""
from dataclasses import replace
from itertools import islice
import unittest

import compare_pivot_policies as experiment


class PivotControls(unittest.TestCase):
    def test_integer_validation_and_boundaries(self):
        for matrix, width in (([[True]], 1), ([[1 << 127]], 1), ([[-(1 << 127)-1]], 1),
                              ([[1]], 2), ([], -1), ([], 13), ([()] * 13, 0)):
            with self.assertRaises(ValueError):
                experiment.bareiss(matrix, width, "first")
        with self.assertRaises(ValueError):
            experiment.bareiss((), 0, "random")
        self.assertEqual(experiment.bareiss((), 0, "first").determinant, 1)
        self.assertIsNone(experiment.bareiss((), 3, "first").determinant)
        self.assertIsNone(experiment.bareiss([[experiment.MIN_I128]], 1, "first").i128)

    def test_skipped_column_and_zero_factor(self):
        skipped = ((0, 1, 2, 1), (0, 2, 4, 0), (0, -1, -2, 3))
        first = experiment.bareiss(skipped, 4, "first")
        self.assertEqual(first.pivots, ((0, 1, 1), (1, 3, -2)))
        for result, _ in experiment.check_case(3, ((2, 1, 0), (0, 3, 0), (0, 0, -5))).values():
            self.assertEqual(result.determinant, -30)
            self.assertEqual(result.divisions, 5)

    def test_trace_mutations_fail_rational_replay(self):
        matrix = ((0, 2), (3, 4))
        good = experiment.bareiss(matrix, 2, "first")
        self.assertEqual((good.swaps, good.determinant), (1, -6))
        for bad in (replace(good, swaps=0), replace(good, determinant=6),
                    replace(good, pivots=good.pivots[:1]),
                    replace(good, pivots=((1, 0, 3), (0, 1, 5))),
                    replace(good, pivots=((1, 0, 3), (1, 1, 6))),
                    replace(good, pivots=((1, 1, 3), (0, 1, 6)))):
            with self.assertRaises(ValueError):
                experiment.gaussian(matrix, 2, bad)

    def test_small_ternary_and_empty_inputs(self):
        # The full experiment adds all 19,683 ternary 3x3 matrices.
        report = experiment.compare(islice(experiment.small_cases(), 1563), False)
        for totals in report.values():
            self.assertEqual(totals["cases"], 1563)
            self.assertEqual(totals["capacity"]["i128"], {"completed": 1563})
        self.assertLess(report["fill"]["fill"], report["first"]["fill"])

    def test_wide_inputs_changing_winners_and_overflow_stages(self):
        cases = list(experiment.stress_cases())
        first = {name: experiment.bareiss(a, n, "first") for name, n, a in cases}
        self.assertEqual(first["product"].i128, "EliminationProduct")
        self.assertEqual(first["product"].determinant, 0)
        self.assertEqual(first["difference"].i128, "EliminationDifference")
        self.assertEqual(first["sign"].i128, "DeterminantRecovery")
        self.assertEqual(first["wide-diagonal"].magnitude2048, "EliminationProduct")
        results = experiment.compare(cases, False)
        for policy, expected in zip(experiment.POLICIES, (45, 50, 49), strict=True):
            totals = results[policy]
            self.assertEqual(totals["cases"], 133)
            self.assertEqual(totals["capacity"]["i128"]["completed"], expected)
            self.assertEqual(totals["capacity"]["magnitude2048"]["completed"], 132)
            if policy != "first":
                self.assertGreater(totals["i128_lost"], 0)
                self.assertGreater(totals["i128_rescued"], 0)
                self.assertGreater(totals["wider"], 0)
                self.assertGreater(totals["narrower"], 0)


if __name__ == "__main__":
    unittest.main()
