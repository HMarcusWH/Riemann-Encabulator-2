"""Small direct S5 checks, without a parent solver or external result file."""
from fractions import Fraction
import os
import unittest

from . import green


class GreenTests(unittest.TestCase):
    def test_horizons(self):
        for r in range(5, 11):
            with self.subTest(r=r):
                full = Fraction(1, 5)
                proof = green.produce(r, full)
                self.assertGreater(green.review(r, full, proof), 0)

    @unittest.skipUnless(os.environ.get("GREEN_STRESS") == "1", "set GREEN_STRESS=1")
    def test_energy_swap(self):
        full = Fraction(4381728564, 10**12)
        positive = Fraction(4381525359, 10**12)
        q = green.review(28, full, green.produce(28, full))
        self.assertLess((1+q)**32, 28**3)
        self.assertGreater((1+q)**48, 28**3)
        with self.assertRaisesRegex(ValueError, "underpaid full energy"):
            green.review(28, positive, green.produce(28, positive))

    def test_controls(self):
        full = Fraction(1, 20)
        proof = green.produce(8, full)
        q = green.review(8, full, proof)
        self.assertLess((1+q)**8, 8**3)
        self.assertGreater((1+q)**16, 8**3)
        self.assertLess(q**16, 8**3)
        # A mathematically valid weaker upper is distinct from a review error.
        self.assertEqual(green.review(8, full, dict(proof, q=3*green.GRID)), 3)
        for key, changed in (
            ("background", "B_local + B_short"), ("long", "local + short"),
            ("support", "A <= mk <= x"), ("order", True), ("extra", 1),
            ("short_squared", 1), ("cutoff", 7), ("floor_A", 14), ("q", 1),
            ("fit", [-v for v in proof["fit"]]), ("extra_field", 1),
        ):
            with self.subTest(key=key):
                with self.assertRaises(ValueError):
                    green.review(8, full, dict(proof, **{key: changed}))
        # Even if the producer is given a falsely cheap parent, check E anew.
        cheap = Fraction(1, 1000)
        with self.assertRaisesRegex(ValueError, "underpaid full energy"):
            green.review(8, cheap, green.produce(8, cheap))
        with self.assertRaises(ValueError):
            green.review(9, full, proof)
        with self.assertRaises(ValueError):
            green.produce(29, full)


if __name__ == "__main__":
    unittest.main()
