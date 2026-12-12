from fractions import Fraction
import unittest
from unittest.mock import patch

import matrix_bounds as mb


def point_enclosure(matrix):
    return [[[str(value), str(value)] for value in row] for row in matrix]


class UpperWitnessTests(unittest.TestCase):
    def test_refine_uses_one_frozen_box_and_external_replay_is_fresh(self):
        bounds = point_enclosure([[3, 1], [1, 3]])
        box = mb.check_box(bounds)
        with self.assertRaises(TypeError):
            box[0][0][0][0] = 0
        with patch.object(mb, "check_box", wraps=mb.check_box) as validate:
            endpoints = mb.refine(bounds, "1", "3", digits=3)
            self.assertEqual(endpoints, ("999/500", "1001/500"))
            self.assertEqual(validate.call_count, 1)
            proof = mb.prepare(bounds, *endpoints)
            mb.verify(bounds, *endpoints, proof)
            self.assertEqual(validate.call_count, 3)
            bounds[0][0] = ["3", "2"]
            with self.assertRaisesRegex(ValueError, "reversed interval"):
                mb.verify(bounds, *endpoints, proof)

    def test_refine_preserves_caps(self):
        bounds = point_enclosure([[3]])
        for options in ({"steps": 0}, {"steps": 129}, {"digits": 25}, {"digits": True}):
            with self.assertRaisesRegex(ValueError, "invalid refinement"):
                mb.refine(bounds, "2", "4", **options)
        with self.assertRaisesRegex(ValueError, "bounded rational"):
            mb.refine(bounds, "2", "1"*3501)
        with self.assertRaisesRegex(ValueError, "bracket is reversed"):
            mb.refine(bounds, "4", "2")

    def test_zero_pivot_with_indefinite_pair(self):
        bounds = point_enclosure([[3, 1], [1, 3]])
        proof = mb.prepare(bounds, "1", "3")
        self.assertEqual(mb.verify(bounds, "1", "3", proof)["rayleigh_upper"], "2")

    def test_singular_prefix_with_schur_negative_direction(self):
        # Subtracting the requested upper bound leaves a zero first row and an
        # indefinite trailing block with positive diagonal entries.
        bounds = point_enclosure([[5, 0, 0], [0, 7, 3], [0, 3, 7]])
        proof = mb.prepare(bounds, "3", "5")
        self.assertLess(Fraction(mb.verify(bounds, "3", "5", proof)["rayleigh_upper"]), 5)

    def test_singular_suffix_does_not_hide_an_earlier_negative_pivot(self):
        bounds = point_enclosure([[1, 0], [0, 2]])
        proof = mb.prepare(bounds, "0", "2")
        self.assertEqual(mb.verify(bounds, "0", "2", proof)["rayleigh_upper"], "1")

    def test_semidefinite_shift_fails_strict_upper_bound(self):
        bounds = point_enclosure([[5, 0, 0], [0, 7, 1], [0, 1, 7]])
        with self.assertRaisesRegex(ValueError, "upper enclosure is inconclusive"):
            mb.prepare(bounds, "3", "5")

    def test_ignores_irrelevant_uncertain_column_in_upper_direction(self):
        bounds = [[["1", "1"], ["0", "0"]], [["0", "0"], ["7", "11"]]]
        proof = mb.prepare(bounds, "-2", "2")
        self.assertEqual(mb.verify(bounds, "-2", "2", proof)["rayleigh_upper"], "1")

    def test_uncertain_column_in_candidate_direction_is_still_checked(self):
        bounds = [[["0", "2"], ["0", "0"]], [["0", "0"], ["7", "11"]]]
        with self.assertRaisesRegex(ValueError, "upper enclosure is inconclusive"):
            mb.prepare(bounds, "-2", "2")

    def test_row_diagonal_shift_and_portable_target(self):
        bounds = [[["1", "1"], ["0", "0"]], [["0", "0"], ["7", "11"]]]
        with self.assertRaisesRegex(ValueError, "lower bound is inconclusive"):
            mb.prepare(bounds, "1/2", "2")
        options = {"uncertainty": mb.ROW_DIAGONAL}
        proof = mb.prepare(bounds, "1/2", "2", **options)
        result = mb.verify(bounds, "1/2", "2", proof, **options)
        self.assertEqual(result["midpoint_error_row_sums"], ["0", "2"])
        subject, _ = mb.portable_lower(bounds, "1/2", "1/4", **options)
        self.assertEqual(subject["matrix"], [["1/2", "0"], ["0", "13/2"]])
        with self.assertRaisesRegex(ValueError, "does not reconstruct"):
            mb.verify(bounds, "1/2", "2", proof)

    def test_symmetry_factor_requires_original_shifted_matrix(self):
        bounds = point_enclosure([[3, 1, 1], [1, 3, 1], [1, 1, 3]])
        options = {"factorization": mb.REVERSAL_FACTORS}
        proof = mb.prepare(bounds, "1", "3", **options)
        self.assertEqual([len(block["D"]) for block in proof["blocks"]], [2, 1])
        self.assertEqual(mb.verify(bounds, "1", "3", proof, **options)["lower_exclusive"], "1")
        proof["blocks"][1]["D"][0] = "4"
        with self.assertRaisesRegex(ValueError, "does not reconstruct"):
            mb.verify(bounds, "1", "3", proof, **options)
        bounds[0][0] = ["2", "2"]
        with self.assertRaisesRegex(ValueError, "lacks reversal symmetry"):
            mb.prepare(bounds, "1", "3", **options)


if __name__ == "__main__":
    unittest.main()
