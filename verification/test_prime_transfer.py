"""Finite B11 single-prime transfer, with negative and withheld-chart controls."""
from fractions import Fraction
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "companions/discovery"))
from prime_transfer import pilot, solve
from check_prime_transfer import boundary, check_prime_transfer, matrices


class PrimeTransfer(unittest.TestCase):
    def test_surface_faces_and_orientation(self):
        chain = boundary({(("S", 2, 3, 5, 7),): 1})
        self.assertEqual(chain, {
            (("G", 5, 7, Fraction(2, 3)),): 1, (("G", 5, 7, 1),): -1,
            (("G", 2, 3, Fraction(5, 7)),): -1, (("G", 2, 3, 1),): 1,
        })
        self.assertEqual(boundary(chain), {})
        self.assertEqual(boundary({(("G", 2, 3, Fraction(1)),): 1}), {
            (("point", Fraction(2, 3)),): 1, (("point", 2),): -1, (("point", 3),): 1,
        })

    def test_linear_and_extension(self):
        for m in (3, 4):
            for quadratic in (False, True):
                g = pilot(m, quadratic)
                evidence, result = solve(g)
                self.assertEqual((result["rank_A"], result["r_n"]), (4, 0))
                self.assertEqual(result["planted_rank_increment"], 2)
                self.assertEqual(result["conclusion"], "matrix_only")
                self.assertEqual(result["support_nullity"], 1)
                self.assertTrue(result["open_obligations"])
                self.assertTrue(evidence["dependence"]["a"])
                self.assertEqual(evidence["geometry"]["residue_terms"], 4**(m-1))
                for section in evidence["geometry"]["sections"]:
                    self.assertEqual(section["residue_degree"], 2 if quadratic else 1)
                    self.assertEqual(section["push_degree"], 1)
                    self.assertEqual(section["face_push_degree"], 1)
                    self.assertEqual(section["zero_multiplicity"], 1)
                    self.assertEqual(section["finite_poles"], [])
                if quadratic:
                    # At t+u², zero divisor is t²+2tu²+u⁴−2.
                    self.assertEqual(evidence["geometry"]["sections"][2]["zero"],
                                     [[0, 0, 0, -2], [0, 4, 0, 1], [1, 2, 0, 2], [2, 0, 0, 1]])

    def test_no_filling_required(self):
        goal = pilot(4, True)
        for dictionary in [goal["dictionary"][:1], []]:
            evidence, result = solve(dict(goal, dictionary=dictionary))
            self.assertEqual((result["planted_rank_increment"], result["r_n"]), (0, 2))
            self.assertEqual(result["conclusion"], "inconclusive")
            self.assertNotIn("dependence", evidence)

    def test_tampering(self):
        goal = pilot(3, True)
        for key in ["push_degree", "face_push_degree", "zero_multiplicity", "residue_degree"]:
            evidence, _ = solve(goal)
            evidence["geometry"]["sections"][0][key] += 1
            with self.assertRaises(ValueError):
                check_prime_transfer(goal, evidence)
        for key in ["dependence", "witness", "A", "T"]:
            ev, _ = solve(goal)
            if key == "dependence":
                ev.pop(key)
            elif key == "witness":
                ev[key]["X"][0] = []
            else:
                ev[key]["entries"].pop()
            with self.assertRaises(ValueError):
                check_prime_transfer(goal, ev)

    def test_refusals(self):
        for bad in [dict(surface=[0, 2, 3, 4]), dict(surface=[2, 2, 4, 5]),
                    dict(prime=[1, 2, 1]), dict(prime=[-4, 0, 1]),
                    dict(prime=[-2, 0, 0, 1]), dict(characteristic=2),
                    dict(weight=2), dict(model="F3(t)")]:
            with self.assertRaises(ValueError):
                matrices(dict(pilot(3), **bad))


if __name__ == "__main__":
    unittest.main()
