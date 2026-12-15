"""Small independent checks on the rational minor and finite substitution."""
from copy import deepcopy
import unittest

from minor_errors import analyze_cut, dyadic_window, verify_cut, verify_window


def example():
    return dict(field="Q", rows=[0, 1], columns=[0, 1], modulus=4, maxErrorSquared="5/64",
                Y=[["1", "0"], ["0", "1"]], Z=[["-13/4", "0"], ["0", "7/8"]],
                G=[["4", "0"], ["0", "0"]], E=[["1/4", "0"], ["0", "1/8"]])


class MinorControls(unittest.TestCase):
    def test_denominators(self):
        g = example()
        w = analyze_cut(g)
        self.assertTrue(verify_cut(g, w))
        self.assertEqual((w["row"]["factor"], w["column"]["factor"], w["uniform"]["factor"]), (32, 32, 64))
        self.assertEqual(w["errorSquared"], "5/64")
        self.assertEqual(w["detZ"], "-91/32")
        self.assertEqual(w["detB"], "21/32")
        self.assertFalse(verify_cut(dict(g, rows=[1, 0], columns=[1, 0]), w))
        for mutate in [lambda x: x["row"]["mixed"].pop(), lambda x: x["column"]["clearers"].reverse(),
                       lambda x: x.update(detB="21/31")]:
            altered = deepcopy(w)
            mutate(altered)
            self.assertFalse(verify_cut(g, altered))
        for g2 in [dict(g, field="F2"), dict(g, rows=[1, 1]), dict(g, columns=[0, True]),
                   dict(g, modulus=3), dict(g, maxErrorSquared="1/16"), dict(g, E=g["G"])]:
            with self.assertRaises(ValueError):
                analyze_cut(g2)

    def test_local_units_do_not_clear_global_denominators(self):
        # G is divisible by 8. The rank-one Z has denominator 7, a unit at 2.
        g = dict(example(), modulus=8, maxErrorSquared="2/49",
                 Z=[["1", "-8"], ["-1/7", "8/7"]],
                 G=[["0", "8"], ["0", "0"]], E=[["0", "0"], ["1/7", "-1/7"]])
        w = analyze_cut(g)
        self.assertEqual((w["rankZ"], w["row"]["rankLower"], w["detB"]), (1, 1, "8/7"))
        self.assertLess(49+65, 8*2*49)  # Dropping 7 would exclude the true rank.
        self.assertEqual(w["row"]["factor"], 7)

    def test_dyadic_endpoints(self):
        def term(j, c="1", low=0, high=0):
            return dict(exponent=j, coefficient=c, low=low, high=high)

        def evaluate(*terms):
            return dyadic_window(z=2, b=2, units=1, low_cap=1, high_cap=1, terms=list(terms))

        w = evaluate(term(-7), term(-6), term(1), term(2), term(-3, low=2), term(1, "2", high=2))
        goal = dict(z=2, b=2, units=1, low_cap=1, high_cap=1,
                    terms=[term(-7), term(-6), term(1), term(2), term(-3, low=2), term(1, "2", high=2)])
        self.assertTrue(verify_window(goal, w))
        self.assertFalse(verify_window(dict(goal, terms=goal["terms"][:-1]), w))
        damaged = deepcopy(w)
        damaged["classes"][3] = "kept"
        self.assertFalse(verify_window(goal, damaged))
        self.assertEqual(w["window"], [-6, 2])
        self.assertEqual(w["classes"], ["low", "kept", "kept", "high", "low", "high"])
        self.assertEqual(w["kept"], "129/64")
        self.assertEqual(evaluate(term(3, "1/2"))["denominatorBits"], [1])
        self.assertEqual(evaluate(term(-1, "1/2", low=2))["absoluteLow"], "1/4")
        for t in (term(2, "1/2"), term(-1, low=2), term(1, high=2), term(0, "1/3")):
            with self.assertRaises(ValueError):
                evaluate(t)
        with self.assertRaises(ValueError):
            evaluate(term(-2, low=2), term(-2, "-1", low=2))
