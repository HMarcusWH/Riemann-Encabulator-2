"""Run from the comparison root with python -m b07.tests."""
from copy import deepcopy
from itertools import product
import json
import unittest

from .peer import controls, produce, request, review, _prove_equivalence
from fractions import Fraction


class TestShift(unittest.TestCase):
    def exercise(self, q):
        p = json.loads(json.dumps(produce(q)))
        result = review(q, p)
        self.assertEqual(result["status"], "verified")
        self.assertEqual(result["z3_counterexample"], "unsat")
        return result

    def test_examples(self):
        for kind in ("sum", "product"):
            for a, b in ((0, 7), (1, 0), (2, 0), (1, 1), (-1, 0), (-1, -3), (0, -10**6)):
                q = request()
                q["family"]["assembly"] = kind
                q["assignment"] = [a, b]
                r = self.exercise(q)
                self.assertEqual(r["admissible"], kind == "product" or a*b == 0)
                self.assertEqual(r["within"], abs(a) <= 1)
                self.assertEqual(r["objective_met"], r["admissible"] and r["within"])

    def test_transient_and_unequal_maps(self):
        q = request()
        q["family"].update(successor=[1, 2, 1], weights=["a", "b", "b"],
                           q=[3, 5, 1], d=[1, 1, 7])
        r = self.exercise(q)
        self.assertEqual(r["zero_products"], ["b"])
        self.assertFalse(r["objective_met"])  # transient edge has weight zero
        q["family"].update(successor=[0, 2, 1])
        self.assertEqual(self.exercise(q)["zero_products"], ["a", "b"])

    def test_integral(self):
        q = request()
        q["assignment"] = [-3, 0]
        q["moment"].update(affine_factor=[0, 1], interval=[0, 1], upper=3)
        r = self.exercise(q)
        self.assertEqual((r["energy"], r["abs_a_at_most"], r["within"]), ("3", 3, True))
        q["moment"]["upper"] = 2
        self.assertFalse(self.exercise(q)["within"])

    def test_controls(self):
        q = request()
        proof = produce(q)
        for label, other, p in controls(q, proof):
            with self.subTest(label=label), self.assertRaises(ValueError):
                review(other, p)
        for bad in ([True, 7], [0.0, 7], [0], [1, 2, 3]):
            with self.assertRaises(ValueError):
                produce(dict(q, assignment=bad))
        corrupted = deepcopy(proof)
        corrupted["assignment"]["admissible"] = 1
        with self.assertRaises(ValueError):
            review(q, corrupted)

    def test_smt_detects_weaker_predicate(self):
        # Dropping ab = 0 admits (1,1). Raising the radius admits (2,0).
        for clauses, radius in (([], 1), (["ab"], 2)):
            with self.assertRaisesRegex(ValueError, "symbolic equivalence"):
                _prove_equivalence(request()["family"], clauses, Fraction(1), 1, radius)

    def test_all_small_graphs(self):
        for n in range(1, 4):
            q = request()
            q["family"].update(q=[2]*n, d=[1]*n)
            for edges in product(range(n), repeat=n):
                for weights in product("ab", repeat=n):
                    q["family"].update(successor=list(edges), weights=list(weights))
                    self.exercise(q)


if __name__ == "__main__":
    unittest.main()
