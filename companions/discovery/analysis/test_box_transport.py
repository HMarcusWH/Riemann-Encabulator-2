"""Independent finite-box checks for the optional weighted and sign transports."""
from copy import deepcopy
from fractions import Fraction as Q
from itertools import product
import json
from pathlib import Path
import unittest
from unittest.mock import patch

import matrix_bounds as mb
import proof_graph as graph


def positive_three(a, b, c, t):
    """Test I+J with perturbed upper entries by three explicit determinants."""
    d = 2 - t
    return (d > 0 and d*d > a*a
            and d**3 + 2*a*b*c > d*(a*a + b*b + c*c))


class SmallBoxes(unittest.TestCase):
    def setUp(self):
        self.triangle = [[["2", "2"] if i == j else ["1/2", "3/2"] for i in range(3)]
                         for j in range(3)]

    def test_all_vertices_agree_with_sign_reduction(self):
        # Exhaust all off-diagonal endpoints, independently of the sign reduction.
        for t in (Q(0), Q(1, 10), Q(11, 100), Q(12, 100)):
            passes = sum(positive_three(*entries, t)
                         for entries in product((Q(1, 2), Q(3, 2)), repeat=3))
            self.assertEqual(passes, 8 if t < Q(12, 100) else 5)
            with self.assertRaisesRegex(ValueError, "weighted lower bound"):
                mb.prepare(self.triangle, str(t), "4", uncertainty=mb.WEIGHTED_DIAGONAL)
            for policy in (mb.ADAPTIVE_BOX, mb.SIGN_CORNERS):
                if passes == 8:
                    witness = mb.prepare(self.triangle, str(t), "4", uncertainty=policy)
                    result = mb.verify(self.triangle, str(t), "4", witness, uncertainty=policy)
                    self.assertEqual(result["corners_checked"], 4)
                else:
                    with self.assertRaisesRegex(ValueError, "sign-corner lower bound"):
                        mb.prepare(self.triangle, str(t), "4", uncertainty=policy)
                    with self.assertRaisesRegex(ValueError, "fails the strict lower bound"):
                        mb.verify(self.triangle, str(t), "4", witness, uncertainty=policy)

    def test_strict_bound_in_one_coordinate(self):
        box = [[["2", "3"]]]
        for policy in mb.BOX_POLICIES:
            proof = mb.prepare(box, "1", "4", uncertainty=policy)
            result = mb.verify(box, "1", "4", proof, uncertainty=policy)
            self.assertEqual(result["rayleigh_upper"], "3")
            if policy == mb.SIGN_CORNERS:
                self.assertEqual(result["corners_checked"], 1)
            for bounds in (("2", "4"), ("1", "3")):
                with self.assertRaises(ValueError):
                    mb.verify(box, *bounds, proof, uncertainty=policy)

    def test_no_caller_selected_corners_or_policy_substitution(self):
        box = self.triangle
        proof = mb.prepare(box, "0", "4", uncertainty=mb.SIGN_CORNERS)
        for policy in (None, mb.ROW_DIAGONAL, mb.WEIGHTED_DIAGONAL):
            with self.assertRaises(ValueError):
                mb.verify(box, "0", "4", proof, uncertainty=policy)
        for entry in (None, {}, {"method": "unknown"},
                      {"method": mb.SIGN_CORNERS, "corners": [[1, 1, 1]]}):
            with self.assertRaises(ValueError):
                mb.verify(box, "0", "4", dict(proof, transport=entry), uncertainty=mb.ADAPTIVE_BOX)
        with self.assertRaisesRegex(ValueError, "direct minor checks"):
            mb.prepare(box, "0", "4", uncertainty=mb.SIGN_CORNERS, factorization=mb.REVERSAL_FACTORS)

    def test_integer_width_caps_and_weight_types(self):
        box = [[["2", "3"]]]
        options = dict(uncertainty=mb.WEIGHTED_DIAGONAL)
        proof = mb.prepare(box, "1", "4", **options)
        for weights in ([], ["0"], ["-1"], ["1/2"], ["01"], [True], [1], ["1", "1"],
                        [str(1 << 64)], ["1" * 1000]):
            proof["transport"]["weights"] = weights
            with self.assertRaises(ValueError):
                mb.verify(box, "1", "4", proof, **options)
        proof["transport"]["weights"] = [str((1 << 64)-1)]
        mb.verify(box, "1", "4", proof, **options)
        for left, right, bound in (("2", str(1 << 512), "1"),
                                   (str(Q(1, 2**300)), str(Q(1, 3**170)), "0"),
                                   ("2", "3", str(Q(1, 2**512)))):
            with self.assertRaisesRegex(ValueError, "bit limit"):
                mb.verify([[[left, right]]], bound, "4", proof, **options)
        with self.assertRaisesRegex(ValueError, "dimension"):
            mb.prepare([[["1", "1"]] * 10] * 10, "0", "1", **options)

    def test_upper_refinement_rechecks_the_sign_of_the_new_vector(self):
        # Both endpoints have minimum 1. The box also contains 2I.
        box = [[["2", "2"], ["-1", "3"]], [["-1", "3"], ["2", "2"]]]
        with self.assertRaisesRegex(ValueError, "upper enclosure is inconclusive"):
            mb.prepare(box, "-2", "3/2", uncertainty=mb.ADAPTIVE_BOX)


class CanonicalTransport(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        goal = Path(__file__).with_name("examples") / "graph-weil-sharp.goal.json"
        cls.plan = json.loads(goal.read_bytes())
        cls.proof, _ = graph.construct(cls.plan)
        cls.box = graph.weil_source.verify(cls.plan["nodes"][0]["goal"], next(iter(
            cls.proof["proofs"]["source"]["proofs"].values())))["matrix"]
        params = cls.plan["nodes"][-1]["parameters"]
        cls.lower, cls.upper = params["lower"], params["upper"]

    def test_weighted_witness_and_portable_rational_child(self):
        # Do not let a successful proposer accidentally replace verification.
        with patch.object(mb, "_weight_candidates", side_effect=AssertionError), \
             patch.object(mb, "_positive_corners", side_effect=AssertionError):
            result = graph.verify(self.plan, self.proof)
        self.assertEqual(result["status"], "established")
        c = result["conclusion"]
        self.assertEqual(c["method"], mb.WEIGHTED_DIAGONAL)
        weights = list(map(int, c["weights"]))
        self.assertEqual(max(weights).bit_length(), 47)
        self.assertEqual(Q(c["lower_exclusive"]), Q("2.7742965823188060854166070061506580405850218e-27"))
        self.assertEqual(Q(c["upper_exclusive"]), Q("2.7742965823188060997886161620235913677409734e-27"))
        self.assertLess(Q(c["rayleigh_upper"]), Q(self.upper))
        for policy in (None, mb.ROW_DIAGONAL):
            with self.assertRaisesRegex(ValueError, "lower bound is inconclusive"):
                mb.prepare(self.box, self.lower, self.upper, uncertainty=policy)

        goal, proof = graph.export_portable(self.plan, self.proof, str(Q(1, 10**72)))
        self.assertEqual(proof["statement"], goal)
        for i, row in enumerate(self.box):
            penalty = sum((Q(b)-Q(a))*d for (a, b), d in zip(row, weights, strict=True))/(2*weights[i])
            for j, (a, b) in enumerate(row):
                shift = penalty + Q(self.lower) if i == j else 0
                self.assertEqual(Q(goal["matrix"][i][j]), (Q(a)+Q(b))/2 - shift)

    def test_altered_graph_weights_and_upper_vector(self):
        for key in ("transport", "vector"):
            altered = deepcopy(self.proof)
            floor = altered["proofs"]["floor"]
            if key == "transport":
                floor[key]["weights"] = ["1"] * 9
            else:
                floor[key] = ["1"] * 9
            with self.assertRaisesRegex(ValueError, "strict"):
                graph.verify(self.plan, altered)

    def test_full_sign_fallback_and_sharpness_of_both_bounds(self):
        lower_plan = deepcopy(self.plan)
        node = lower_plan["nodes"][-1]
        node.update(rule="weil-spectrum-lower",
                    parameters={"uncertainty": mb.SIGN_CORNERS, "lower": self.lower})
        proof, _ = graph.construct(lower_plan)
        result = graph.verify(lower_plan, proof)["conclusion"]
        self.assertEqual(result["corners_checked"], 256)
        with self.assertRaisesRegex(ValueError, "no single portable matrix"):
            graph.export_portable(lower_plan, proof, str(Q(1, 10**72)))

        # The two alternating corners supply independent witnesses that
        # neither outward endpoint can advance by one grid step.
        step = Q(1, 10**70)
        low, high = Q(self.lower) + step, Q(self.upper) - step
        minimum = [[Q(pair[(i+j) % 2]) for j, pair in enumerate(row)]
                   for i, row in enumerate(self.box)]
        maximum = [[Q(pair[1 - (i+j) % 2]) for j, pair in enumerate(row)]
                   for i, row in enumerate(self.box)]
        direction = mb._negative_direction(minimum, low)
        self.assertIsNotNone(direction)
        self.assertLess(sum(x*y*minimum[i][j] for i, x in enumerate(direction)
                            for j, y in enumerate(direction)), low*sum(x*x for x in direction))
        self.assertGreater(min(mb.factor(maximum, high)[1]), 0)
        with self.assertRaisesRegex(ValueError, "sign-corner lower bound"):
            mb.prepare(self.box, str(low), self.upper, uncertainty=mb.SIGN_CORNERS)
        with self.assertRaisesRegex(ValueError, "upper enclosure is inconclusive"):
            mb.prepare(self.box, self.lower, str(high), uncertainty=mb.ADAPTIVE_BOX)


if __name__ == "__main__":
    unittest.main()
