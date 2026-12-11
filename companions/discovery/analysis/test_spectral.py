"""Independent known-answer tests for the spectral analysis profile."""

import copy
import random
import unittest
from fractions import Fraction

import spectral


def solve(goal):
    cert = spectral.propose(goal)
    return spectral.verify(goal, cert)


def diagonal(polys, interval=("-2", "2"), change=None):
    n = len(polys)
    if change is None:
        change = [[int(i == j) for j in range(n)] for i in range(n)]
    coefficients = []
    for k in range(max(map(len, polys))):
        values = [p[k] if k < len(p) else 0 for p in polys]
        matrix = [[str(sum(values[r] * change[r][i] * change[r][j] for r in range(n)))
                   for j in range(n)] for i in range(n)]
        coefficients.append(matrix)
    return {"kind": "spectral-inertia", "interval": list(interval), "coefficients": coefficients}


class SpectralTests(unittest.TestCase):
    def test_permanent_kernel_and_irrational_boundaries(self):
        goal = spectral.samples()[0]
        cert = spectral.propose(goal)
        profile = spectral.verify(goal, cert)
        self.assertEqual(profile["genericRank"], 2)
        self.assertEqual([c["inertia"] for c in profile["openCells"]],
                         [[2, 0, 1], [1, 1, 1], [2, 0, 1]])
        for bounds in cert["boxes"]:
            a, b = map(Fraction, bounds)
            self.assertLess((a * a - 2) * (b * b - 2), 0)
        for point in profile["exceptional"]:
            self.assertEqual(point, {"inertia": [1, 0, 2], "contactOrders": [1]})

    def test_dense_congruences_with_prescribed_partial_multiplicities(self):
        for seed in range(7):
            rng = random.Random(seed)
            # Unit triangular changes are invertible over the rationals.
            change = [[rng.randrange(-4, 5) if j > i else int(j == i)
                       for j in range(4)] for i in range(4)]
            polys = [[0, -1], [0, 0, 1], [0, 0, 0, 0, -1], [0]]
            profile = solve(diagonal(polys, change=change))
            self.assertEqual(profile["exceptional"], [
                {"inertia": [0, 0, 4], "contactOrders": [1, 2, 4]}])
            self.assertEqual([c["inertia"] for c in profile["openCells"]],
                             [[2, 1, 1], [1, 2, 1]])

    def test_repeated_algebraic_crossings_and_ambiguous_signs(self):
        # Opposing linear branches in (t² - 2) cancel in the trace.
        profile = solve(diagonal([[-2, 0, 1], [2, 0, -1], [4, 0, -4, 0, 1], [0, 1]]))
        self.assertEqual([p["inertia"] for p in profile["exceptional"]],
                         [[0, 1, 3], [2, 1, 1], [1, 0, 3]])
        self.assertEqual([p["contactOrders"] for p in profile["exceptional"]],
                         [[1, 1, 2], [1], [1, 1, 2]])

    def test_rational_endpoints_zero_and_nontrivial_high_order_touch(self):
        profile = solve(diagonal([[-4, 0, 1], [0, 0, 1]]))
        self.assertEqual([p["contactOrders"] for p in profile["endpoints"]], [[1], [1]])
        self.assertEqual(profile["exceptional"], [{"inertia": [0, 1, 1], "contactOrders": [2]}])
        high = solve(diagonal([[0] * 16 + [1]]))
        self.assertEqual(high["exceptional"][0]["contactOrders"], [16])
        self.assertEqual(solve(diagonal([[0], [0]]))["openCells"][0]["inertia"], [0, 0, 2])

    def test_close_simple_roots_without_sampling(self):
        profile = solve(diagonal([[0, 1], [Fraction(-1, 50000003), 1]], ("-1", "1")))
        self.assertEqual([c["inertia"] for c in profile["openCells"]],
                         [[0, 2, 0], [1, 1, 0], [2, 0, 0]])

    def test_reject_false_algebraic_coverage_and_source_mutations(self):
        goal = spectral.samples()[0]
        cert = spectral.propose(goal)
        for mutation in ("omission", "wrong-root", "order", "endpoint", "charpoly", "hash"):
            changed = copy.deepcopy(cert)
            if mutation == "omission":
                changed["boxes"].pop()
            elif mutation == "wrong-root":
                changed["boxes"][0] = ["-1", "-1"]
            elif mutation == "order":
                changed["result"]["exceptional"][0]["contactOrders"] = [2]
            elif mutation == "endpoint":
                changed["result"]["endpoints"][0]["inertia"][0] = True
            elif mutation == "charpoly":
                changed["charpoly"][1][0] = "32"
            else:
                changed["source"] = "0" * 64
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                spectral.verify(goal, changed)
        goal["interval"][0] = "-3"
        with self.assertRaises(ValueError):
            spectral.verify(goal, cert)

    def test_invalid_domains(self):
        for goal in [diagonal([[1]], ("0", "0")), diagonal([[1], [1], [1]] * 3),
                     diagonal([[1, 2]] * 7), diagonal([[1] * 18]),
                     diagonal([[1] * 14, [1] * 14]), diagonal([[2**99]]),
                     dict(diagonal([[1]]), coefficients=[[["3/3"]]]),
                     dict(diagonal([[1]]), coefficients=[[[True]]]),
                     dict(spectral.samples()[1], typo=1)]:
            with self.subTest(goal=goal), self.assertRaises(ValueError):
                spectral.propose(goal)
        dense = spectral.samples()[1]
        dense["coefficients"][0][0][1] = "42"
        with self.assertRaises(ValueError):
            spectral.propose(dense)

    def test_noncommuting_blocks_pass_and_false_claim_fails(self):
        goal = spectral.samples()[2]
        self.assertEqual(solve(goal)["kind"], "psd")
        cert = spectral.propose(goal)
        cert["result"]["principalMinors"][2][0] = "-1"
        with self.assertRaises(ValueError):
            spectral.verify(goal, cert)
        goal["coupling"][0][0] = "1"
        with self.assertRaisesRegex(ValueError, "unresolved"):
            spectral.propose(goal)

    def test_sharp_scalar_boundary(self):
        # epsilon=5, eta=3, gamma*=2, C=-1, two equal couplings of 2.
        goal = {"kind": "spectral-complement", "core": [["2", "0"], ["0", "2"]],
                "coupling": [["2"], ["2"]], "shift": [["5"]], "perturbation": [["-1"]],
                "residualSquared": [["9"]], "gamma": "2"}
        self.assertEqual(solve(goal)["principalMinors"], [["0", "0", "0"], ["0"], ["0"]])
        goal["core"][0][0] = "19/10"
        with self.assertRaisesRegex(ValueError, "unresolved"):
            spectral.propose(goal)

    def test_singular_base_and_punctured_response(self):
        goal = spectral.samples()[3]
        result = solve(goal)
        self.assertEqual(result["point"]["scalar"], "0")
        self.assertEqual(result["scalar"], {"order": 0, "series": ["1", "0", "0", "0"]})
        self.assertEqual(result["vector"][0]["order"], -1)
        self.assertEqual(result["schur"], {"zero": True})
        goal["coefficients"][0] = [["0", "1"], ["1", "1"]]
        goal["coefficients"][1] = [["0", "0"], ["0", "0"]]
        result = solve(goal)
        self.assertEqual(result["point"], {"range": "incompatible"})
        self.assertEqual(result["scalar"]["order"], -2)
        cert = spectral.propose(goal)
        cert["witness"]["kernel"] = ["0"]
        with self.assertRaises(ValueError):
            spectral.verify(goal, cert)

    def test_regular_base_recurrence_and_cubic_normalization(self):
        goal = {"kind": "spectral-schur-germ", "base": "1",
                "coefficients": [[["2", "1"], ["1", "0"]], [["-1", "0"], ["0", "0"]]]}
        result = solve(goal)
        self.assertEqual(result["vector"], [{"order": 0, "series": ["1", "1", "1", "1"]}])
        self.assertEqual(result["point"]["vector"], ["1"])
        cert = spectral.propose(goal)
        cert["result"]["scalar"]["series"][3] = "6"
        with self.assertRaises(ValueError):
            spectral.verify(goal, cert)
        cert = spectral.propose(goal)
        cert["polynomials"][0][0] = "20"
        with self.assertRaises(ValueError):
            spectral.verify(goal, cert)
        goal["coefficients"] = [[["0", "1"], ["1", "0"]]]
        with self.assertRaisesRegex(ValueError, "identically singular"):
            spectral.propose(goal)


if __name__ == "__main__":
    unittest.main()
