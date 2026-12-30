"""Run from the comparison root with python -m b11.tests."""
from fractions import Fraction
from itertools import product
import json
import random
import unittest

from .peer import controls, produce, request, review


class LagTests(unittest.TestCase):
    def checked(self, **changes):
        q = {**request(), **changes}
        evidence = json.loads(json.dumps(produce(q)))
        return review(q, evidence)

    def test_reference(self):
        q = request()
        evidence = produce(q)
        self.assertEqual(evidence["gain"], "16/9")
        result = review(q, evidence)
        self.assertEqual(result["upper"], "1/72")
        lo, hi = map(Fraction, result["worst_case_interval"])
        self.assertLess(Fraction("0.0078141940295416615"), lo)
        self.assertLess(hi, Fraction("0.0078141940295416618"))
        self.assertEqual(hi - lo, Fraction(1, 5188146770730811392))
        for name, new_q, new_p in controls(q, evidence):
            with self.subTest(name=name), self.assertRaises(ValueError):
                review(new_q, new_p)

    def test_shift_and_uniform_bound(self):
        before = self.checked()
        after = self.checked(start=9)
        self.assertEqual(after["upper"], "1/144")
        lo0, hi0 = map(Fraction, before["worst_case_interval"])
        lo1, hi1 = map(Fraction, after["worst_case_interval"])
        self.assertEqual(hi0 - hi1, lo0 - lo1)
        self.assertGreater(lo0, lo1)
        self.assertEqual(self.checked(start=0, stop=1)["upper"], "32/9")

    def test_exhaustive_corner_holdout(self):
        # Independent check on all 2^8 extreme inputs of a changed signed problem.
        result = self.checked(diagonal=1, slope=-1, offset=4, divisor=3,
                              input_base=7, weight_base=10, start=1, stop=8)
        best = 0
        for signs in product([-1, 1], repeat=8):
            x = [signs[0]]
            for i in range(1, 8):
                x.append(signs[i]*7**i + (4-i)*x[i//3])
            best = max(best, sum(Fraction(abs(x[i]), 10**i) for i in range(1, 8)))
        self.assertEqual(result["worst_case_interval"][0], str(best))
        self.assertEqual(self.checked(slope=0, offset=0)["upper"], "1/128")

    def test_parameter_sweep(self):
        rng = random.Random(8227)
        for _ in range(48):
            a, b = rng.randint(-7, 7), rng.randint(-10, 10)
            B = max(2, 2*abs(a) + abs(b) + rng.randint(1, 20))
            result = self.checked(slope=a, offset=b, divisor=rng.randint(2, 64),
                                  input_base=B, weight_base=B+rng.randint(1, 12),
                                  diagonal=rng.choice([-1, 1]), start=rng.randint(0, 40),
                                  stop=rng.randint(41, 100))
            self.assertEqual(result["status"], "bounded")

    def test_open_vs_unsupported(self):
        for changes, cause in [({"input_base": None}, "missing_envelope"),
                               ({"input_base": 7}, "insufficient_domination"),
                               ({"weight_base": 16}, "no_geometric_decay")]:
            result = self.checked(**changes)
            self.assertEqual(result["status"], "open")
            self.assertEqual(result["reason"], cause)
            self.assertNotIn("upper", result)
        for changes in (dict(diagonal=2), dict(divisor=1), dict(start=-1), dict(stop=8)):
            with self.assertRaises(ValueError):
                self.checked(**changes)


if __name__ == "__main__":
    unittest.main()
