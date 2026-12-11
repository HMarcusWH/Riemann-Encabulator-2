from fractions import Fraction
import unittest

import matrix_bounds as mb


def point_enclosure(matrix):
    return [[[str(value), str(value)] for value in row] for row in matrix]


class UpperWitnessTests(unittest.TestCase):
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


if __name__ == "__main__":
    unittest.main()
