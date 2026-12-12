"""Independent exact regression pencils for the inertia-to-positivity edge."""

from copy import deepcopy
from fractions import Fraction as Q
import unittest
from unittest.mock import patch

import proof_graph as graph
import spectral


def plan_for(goal, interval, strict=True):
    return {"format": graph.GRAPH, "target": "positive", "nodes": [
        {"id": "source", "goal": goal},
        {"id": "positive", "rule": "inertia-to-positivity", "parents": ["source"],
         "parameters": {"interval": interval, "strict": strict}},
    ]}


def retarget(proof, plan):
    return dict(proof, target=graph.leaf.digest(plan))


class SpectralRestriction(unittest.TestCase):
    def test_strictly_positive_child_inside_irrational_isolator(self):
        # Eigenvalues of the diagonal pencil are t^2-2 and 1, exactly.
        smaller, larger = Q(7071, 5000), Q(14143, 10000)
        self.assertLess(smaller**2, 2)
        self.assertGreater(larger**2, 2)
        pencil = {"interval": ["1", "2"], "coefficients": [
            [["-2", "0"], ["0", "1"]], [["0", "0"], ["0", "0"]],
            [["1", "0"], ["0", "0"]],
        ]}
        for kind in ("spectral-inertia", "spectral-sectors", "spectral-auto"):
            with self.subTest(kind=kind):
                goal = dict(pencil, kind=kind)
                if kind != "spectral-inertia":
                    goal["metric"] = [["1", "0"], ["0", "1"]]
                plan = plan_for(goal, [str(larger), "2"])
                proof, _ = graph.construct(plan)
                source = proof["proofs"]["source"]
                analysis = graph.leaf.replay(goal, source)["results"][0]
                [(a, b)] = analysis["exceptional_isolators"]
                self.assertLess(Q(a), smaller)
                self.assertLess(larger, Q(b))
                # Reuse the same source proof at a narrower target without
                # constructing fresh leaf evidence or isolating roots.
                narrow = plan_for(goal, [str(larger), str((larger + Q(b)) / 2)])
                with patch("spectral._isolators", side_effect=AssertionError("re-isolated root")):
                    self.assertEqual(graph.verify(narrow, retarget(proof, narrow))["status"],
                                     "established")
                for interval in ([b, "2"], [str(larger), b]):
                    boundary = plan_for(goal, interval)
                    self.assertEqual(graph.verify(boundary, retarget(proof, boundary))["status"],
                                     "established")
                negative = plan_for(goal, [str(smaller), "2"], strict=False)
                with self.assertRaisesRegex(ValueError, "does not certify"):
                    graph.verify(negative, retarget(proof, negative))
                before = plan_for(goal, [a, str(smaller)], strict=False)
                with self.assertRaisesRegex(ValueError, "does not certify"):
                    graph.verify(before, retarget(proof, before))

    def test_even_contact_on_closed_boundary_of_a_strict_isolator(self):
        # (5003t - 6067)^2 is nonnegative and vanishes only at the given
        # rational. Its denominator exceeds the singleton proposal limit.
        p, q = 6067, 5003
        goal = {"kind": "spectral-inertia", "interval": ["1", "2"],
                "coefficients": [[[str(c)]] for c in (p * p, -2 * p * q, q * q)]}
        root = str(Q(p, q))
        weak = plan_for(goal, [root, "2"], strict=False)
        proof, _ = graph.construct(weak)
        source = proof["proofs"]["source"]
        [(a, b)] = graph.leaf.replay(goal, source)["results"][0]["exceptional_isolators"]
        self.assertLess(Q(a), Q(root))
        self.assertLess(Q(root), Q(b))
        self.assertEqual(graph.verify(weak, proof)["status"], "established")
        strict = plan_for(goal, [root, "2"])
        with self.assertRaisesRegex(ValueError, "does not certify"):
            graph.verify(strict, retarget(proof, strict))
        later = plan_for(goal, [str((Q(root) + Q(b)) / 2), "2"])
        self.assertEqual(graph.verify(later, retarget(proof, later))["status"], "established")
        tampered = deepcopy(retarget(proof, later))
        spectral = tampered["proofs"]["source"]["proofs"][graph.leaf.digest(goal)]
        spectral["charpoly"][1][0] = "0"
        with self.assertRaisesRegex(ValueError, "wrong characteristic polynomial"):
            graph.verify(later, tampered)

    def test_width_exhaustion_preserves_coarse_positive_semidefinite_proof(self):
        # (t^3 - 3)^2 has one spectral transition in the parent interval.
        goal = {"kind": "spectral-inertia", "interval": ["1", "2"],
                "coefficients": [[[str(c)]] for c in (9, 0, 0, -6, 0, 0, 1)]}
        endpoint = Q(14423, 10000) + Q(1, 10**1690)
        self.assertGreater(endpoint**3, 3)
        plan = plan_for(goal, [str(endpoint), "2"], strict=False)
        proof, _ = graph.construct(plan)
        source = proof["proofs"]["source"]
        [(a, b)] = graph.leaf.replay(goal, source)["results"][0]["exceptional_isolators"]
        self.assertLess(Q(a), endpoint)
        self.assertLess(endpoint, Q(b))
        with self.assertRaises(spectral.RationalWidthLimit):
            spectral._evaluate(tuple(map(Q, (-3, 0, 0, 1))), endpoint)
        self.assertEqual(graph.verify(plan, proof)["status"], "established")
        strict = plan_for(goal, [str(endpoint), "2"])
        with self.assertRaisesRegex(ValueError, "does not certify"):
            graph.verify(strict, retarget(proof, strict))
