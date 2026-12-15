import unittest
from fractions import Fraction as Q
from itertools import combinations

from signed_sums import enclose_sum, gaussian_weights, separated_pairs


class SignedSumsTest(unittest.TestCase):
    def test_gaussian_knots(self):
        weights, radii = gaussian_weights([(-1, -1), (0, 0), (1, 1)], (0, 0))
        self.assertEqual(weights, [1, 1])
        self.assertTrue(all(r <= Q(1, 2**128) for r in radii))
        with self.assertRaises(ValueError):
            gaussian_weights([(0, 1), (0, 1)], (1, 1))
        with self.assertRaises(ValueError):
            gaussian_weights([(0, 0), (1, 1)], (41, 41))

    def test_radius_uses_absolute_values_and_external_tail(self):
        finite = enclose_sum([1, 1], [2, -2], radii=[Q(1, 4)]*2)
        self.assertEqual(finite["finite"], (-1, 1))
        self.assertNotIn("conditional_total", finite)
        with_tail = enclose_sum([1], [-1], radii=[1], bias=2, tail=3)
        self.assertEqual(with_tail["conditional_total"], (-7, 5))
        for bad in (-1, 1.0, True):
            with self.assertRaises(ValueError):
                enclose_sum([1], [1], radii=[bad])

    def test_separation_and_signed_mixed_moments(self):
        data = [(i, (1-i, 2*i+1, 2-i)) for i in [2, 3, 5, 6, 8, 10]]
        for gap in range(10):
            terms = [a*f+c*d-2*b*e for (x, (a, b, c)), (y, (d, e, f))
                     in combinations(data, 2) if y-x > gap]
            answer = separated_pairs(((x, [(z, z) for z in v]) for x, v in data),
                                     gap, scale=2)
            self.assertEqual(answer["pairs"], len(terms))
            self.assertEqual(answer["lower"], Q(sum(terms), 4))
            self.assertEqual(answer["upper"], answer["lower"])
        row = [(0, [(-1, 1)]*3), (2, [(-1, 1)]*3)]
        self.assertEqual(separated_pairs(row, 1)["lower"], -4)
        self.assertEqual(separated_pairs(row, 2)["pairs"], 0)
        with self.assertRaises(ValueError):
            separated_pairs(reversed(row), 1)
        with self.assertRaises(ValueError):
            separated_pairs(row, 2, max_window=1)


if __name__ == "__main__":
    unittest.main()
