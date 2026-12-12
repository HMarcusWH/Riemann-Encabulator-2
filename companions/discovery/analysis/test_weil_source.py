from copy import deepcopy
from fractions import Fraction as Q
from itertools import combinations_with_replacement
from math import lcm
import unittest

import analysis_cli
import weil_source


# The pilot's rounded Rayleigh direction is merely a proposal. An interval
# evaluation checks it directly, with no numerical eigensolver on replay.
UPPER_DIRECTION = (
    "1000000004469465855932031/1000000000000000000000000",
    "-8109254587407073061755301/1000000000000000000000000",
    "14328512003020434702112973/500000000000000000000000",
    "-28822403527019654747480133/500000000000000000000000",
    "72194075238905843589807281/1000000000000000000000000",
    "-57644806989744352034692727/1000000000000000000000000",
    "28657023942091945785389133/1000000000000000000000000",
    "-8109254560246821591930373/1000000000000000000000000",
    "1",
)


def _positive_leading_minors(matrix):
    """Check all leading minors with fraction-free elimination."""
    scale = lcm(*(x.denominator for row in matrix for x in row))
    n = len(matrix)
    a = [[int(scale*x) for x in row] for row in matrix]
    prior = 1
    for i in range(n):
        pivot = a[i][i]
        if pivot <= 0:
            return False
        for j in range(i+1, n):
            for k in range(i+1, n):
                numerator = pivot*a[j][k] - a[j][i]*a[i][k]
                a[j][k], remainder = divmod(numerator, prior)
                if remainder:
                    raise RuntimeError("fraction-free identity failed")
        prior = pivot
    return True


class CanonicalSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.goal, = weil_source.samples()
        cls.proof = weil_source.propose(cls.goal)
        cls.result = weil_source.verify(cls.goal, cls.proof)

    def test_exact_source(self):
        result = self.result
        self.assertEqual(result["indices"], list(range(-4, 5)))
        self.assertEqual(result["metric"], "centered Euclidean")
        self.assertEqual(result["ledger"], {
            "cutoff": 208981,
            "events": 18855,
            "primes": 18716,
            "events_sha256": "67569a9970bade25b1c860032bd9c48556a5d86feb2df83272cf22b72b757b6e",
        })
        lo, hi = map(Q, result["exp_aperture"])
        self.assertGreater(lo, 208981)
        self.assertLess(hi, 208982)
        self.assertEqual(sum(map(len, result["channels"].values())), 19)
        # Pin every endpoint to the pre-optimization source transcript.
        self.assertEqual(analysis_cli.digest(self.proof),
                         "bd2555de739a1eb52c4116b19c9ae3726420c062adb1867d63aa509167f81698")
        self.assertEqual(analysis_cli.digest(result["matrix"]),
                         "1ec3588025b80f5a5e8475bd3f1ed3ea7fec2d9b74e3639498bc1b3ac35acdf6")
        self.assertEqual(len(result["matrix"]), 9)
        for i, row in enumerate(result["matrix"]):
            self.assertEqual(len(row), 9)
            for j, entry in enumerate(row):
                self.assertEqual(entry, result["matrix"][j][i])
                self.assertEqual(entry, result["matrix"][8-i][8-j])

    def test_independent_minors_and_rayleigh_bound(self):
        matrix = [[tuple(map(Q, pair)) for pair in row] for row in self.result["matrix"]]
        midpoint = [[(lo+hi)/2 for lo, hi in row] for row in matrix]
        radius = max(sum((hi-lo)/2 for lo, hi in row) for row in matrix)
        lower, upper = Q(277429, 10**32), Q(277430, 10**32)
        self.assertLess(radius, Q(1, 10**40))
        shifted = [[x - (lower + radius if i == j else 0) for j, x in enumerate(row)]
                   for i, row in enumerate(midpoint)]
        self.assertTrue(_positive_leading_minors(shifted))
        witness = list(map(Q, UPPER_DIRECTION))
        norm_sq = sum(x*x for x in witness)
        maximum = sum(x*y * matrix[i][j][int(x*y >= 0)]
                      for i, x in enumerate(witness) for j, y in enumerate(witness))
        self.assertLess(maximum, upper*norm_sq)
        self.assertGreater(maximum, lower*norm_sq)

    def test_rejects_bad_subject_and_transcripts(self):
        for goal in ({**self.goal, "aperture": "12.25"}, {**self.goal, "indices": [-4, 4]}):
            with self.assertRaises(ValueError):
                weil_source.verify(goal, self.proof)
        for patch in (
            lambda item: item["channels"]["archModes"][0].reverse(),
            lambda item: item["ledger"].update(events=18854),
            lambda item: item["indices"].reverse(),
            lambda item: item.update(pin="0"*40),
            lambda item: item.update(assumptions=[]),
        ):
            altered = deepcopy(self.proof)
            patch(altered)
            with self.assertRaises(ValueError):
                weil_source.verify(self.goal, altered)

    def test_intervals_outward_rounding(self):
        a = weil_source._interval(Q(-4, 3))
        b = weil_source._interval(Q(11, 6))
        for interval, exact in ((a*b, Q(-22, 9)), (a/b, Q(-8, 11)),
                                (a+b, Q(1, 2)), (b-a, Q(19, 6))):
            lo, hi = interval.endpoints()
            self.assertLessEqual(lo, exact)
            self.assertLessEqual(exact, hi)
        with self.assertRaises(ValueError):
            a / weil_source._interval(0)

    def test_dyadic_products_match_all_four_corners(self):
        scale = weil_source.SCALE
        points = (-scale-1, -scale, -1, 0, 1, scale, scale+1)
        pairs = list(combinations_with_replacement(points, 2))
        for a, b in pairs:
            for c, d in pairs:
                values = (a*c, a*d, b*c, b*d)
                expected = weil_source.Interval(min(values)//scale, -(-max(values)//scale))
                self.assertEqual(weil_source.Interval(a, b) * weil_source.Interval(c, d), expected)

    def test_integer_logs_match_rational_reduction(self):
        for value in (1, 2, 3, 7, 8, 127, 128, 208981):
            self.assertEqual(weil_source._log_q(value), weil_source._log_q(Q(value)))
        for value in (0, -1):
            with self.assertRaisesRegex(ValueError, "nonpositive"):
                weil_source._log_q(value)

    def test_trig_preserves_directed_horner_endpoints(self):
        scale = weil_source.SCALE
        interval = weil_source.Interval
        for lo, hi in (
            (0, 0), (0, 7*scale), (1, 2), (scale, 2*scale),
            (3*scale, 4*scale), (6*scale - 1, 6*scale + 1),
            (7*scale, 7*scale),
        ):
            angle = interval(lo, hi)
            square = angle * angle
            for coefficient_lo, coefficient_hi in (
                (-2*scale - 1, -scale + 1), (-1, 1),
                (0, 0), (scale - 1, 2*scale + 1),
            ):
                with self.subTest(angle=(lo, hi), coefficient=(coefficient_lo, coefficient_hi)):
                    product = interval(coefficient_lo, coefficient_hi) * square
                    for divisor in (2, 6, 90, 7656):
                        expected = (scale + (-product.hi) // divisor,
                                    scale - product.lo // divisor)
                        actual = weil_source._trig_horner_step(
                            coefficient_lo, coefficient_hi, square, scale * divisor)
                        self.assertEqual(actual, expected)


if __name__ == "__main__":
    unittest.main()
