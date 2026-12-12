import copy
from fractions import Fraction as Q
import json
import unittest
from unittest.mock import patch

import laplace


def round_trip(goal):
    cert = json.loads(json.dumps(laplace.propose(goal)))
    with patch.object(laplace, "_solve", side_effect=AssertionError("solve in replay")):
        return laplace.verify(goal, cert)


class LaplaceTests(unittest.TestCase):
    def test_exact_representer(self):
        goal = laplace.samples()[0]
        cert = laplace.propose(goal)
        self.assertEqual(cert["witness"], [["0", "0"], ["2", "-1"]])
        self.assertEqual(cert["scaled_moments"], [["1/2", "-1/4"], ["5/4", "-5/8"]])
        self.assertEqual(round_trip(goal)["lower_sq"], "5/4")

    def test_more_observations_and_shift_invariance(self):
        goal = laplace.samples()[1]
        full = round_trip(goal)
        self.assertGreater(Q(full["unexplained_sq"]), 0)
        self.assertEqual(full, round_trip(dict(goal, delay="0")))
        goal["nodes"] = goal["nodes"][:1]
        self.assertLess(Q(round_trip(goal)["lower_sq"]), Q(full["lower_sq"]))

    def test_observation_innovation(self):
        for delta in (Q(1, 2), Q(1, 1024), Q(1, 10**8)):
            rate = str(1 + delta)
            goal = {"kind": "delayed-jets", "delay": "0",
                    "nodes": [{"z": ["1", "0"], "multiplicity": 1}],
                    "modes": [{"coefficient": ["1", "0"], "rate": [rate, "0"],
                               "degree": 0}]}
            exact = delta ** 2 / (2 * (1 + delta) * (2 + delta) ** 2)
            self.assertEqual(Q(round_trip(goal)["unexplained_sq"]), exact)
            goal["nodes"].append({"z": [rate, "0"], "multiplicity": 1})
            self.assertEqual(round_trip(goal)["unexplained_sq"], "0")

    def test_volterra_closed_form(self):
        goal = dict(laplace.samples()[2], gain=["1/2", "0"], q="1/2", order=0,
                    amplitude=["1", "0"], nodes=[{"z": ["1", "0"], "multiplicity": 1}])
        result = round_trip(goal)
        # Error exp(-s/2)-exp(-s). Residual (s/2) exp(-s).
        self.assertEqual(result["lower_sq"], "1/18")
        self.assertEqual(result["exact_target_sq"], "1/6")
        self.assertEqual(result["residual_sq"], "1/16")
        self.assertEqual(result["upper_sq"], "1/4")
        self.assertEqual(result["geometric_upper_sq"], "1/2")

    def test_volterra_complex_orders(self):
        for order in (0, 1, 3, 7, 12):
            result = round_trip(dict(laplace.samples()[2], order=order))
            bounds = [Q(result[key]) for key in ("lower_sq", "exact_target_sq", "upper_sq",
                                                 "geometric_upper_sq")]
            self.assertEqual(bounds, sorted(bounds))
        goal = dict(laplace.samples()[2], gain=["0", "0"], q="0")
        self.assertEqual(round_trip(goal)["upper_sq"], "0")

    def test_volterra_negative_feedback_sharp_resolvent(self):
        goal = dict(laplace.samples()[2], gain=["-49/50", "0"], q="49/50", order=12)
        result = round_trip(goal)
        self.assertEqual(result["resolvent_norm_sq"], "1")
        self.assertEqual(result["resolvent_upper_sq"], result["residual_sq"])
        self.assertLess(Q(result["exact_target_sq"]), Q(result["resolvent_upper_sq"]))
        self.assertEqual(Q(result["upper_sq"]), 2500 * Q(result["resolvent_upper_sq"]))

    def test_volterra_complex_resolvent_and_legacy_evidence(self):
        goal = dict(laplace.samples()[2], gain=["0", "1/2"], q="1/2", order=7)
        cert = laplace.propose(goal)
        with patch.object(laplace, "_resolvent_bound", side_effect=AssertionError("search in replay")):
            result = laplace.verify(goal, cert)
        h = Q(result["resolvent_norm_sq"])
        # The optimal h is the larger root of 4h² - 9h + 4.
        self.assertGreaterEqual(4 * h ** 2 - 9 * h + 4, 0)
        self.assertGreater(h, Q(41, 25))
        self.assertLess(h, Q(33, 20))
        self.assertLessEqual(Q(result["exact_target_sq"]), Q(result["resolvent_upper_sq"]))
        self.assertEqual(Q(result["upper_sq"]), 4 * Q(result["residual_sq"]))
        for value in ("1", "3/2", "4"):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "invalid resolvent bound"):
                laplace.verify(goal, dict(cert, resolvent_norm_sq=value))
        del cert["resolvent_norm_sq"]
        del result["resolvent_norm_sq"]
        del result["resolvent_upper_sq"]
        self.assertEqual(laplace.verify(goal, cert), result)

    def test_robust_sharp_scalar(self):
        goal = laplace.samples()[3]
        self.assertEqual(round_trip(goal)["lower_sq"], "1/8")
        self.assertEqual(round_trip(dict(goal, radius="0"))["lower_sq"], "1/2")
        self.assertEqual(round_trip(dict(goal, radius="1/2"))["lower_sq"], "0")

    def test_robust_covariance(self):
        base = laplace.samples()[3]
        # Nominal projection is the constant-degree witness. A perturbation
        # restricted to the first derivative leaves its pairing intact.
        goal = dict(base, nodes=[{"z": ["1", "0"], "multiplicity": 2}],
                    scaled_center=[["1/2", "0"], ["5/4", "0"]],
                    scaled_columns=[[["0", "0"], ["1", "1"]]])
        self.assertEqual(round_trip(goal)["lower_sq"], "1/2")
        goal["scaled_columns"] = [[["1", "1"], ["2", "2"]]]
        self.assertGreater(Q(round_trip(goal)["lower_sq"]), 0)
        # A one-dimensional observation has no uncertainty-free direction.
        # Its nonzero witness must pay the reported support penalty.
        cert = laplace.propose(base)
        cert["penalty"] = "0"
        with self.assertRaises(ValueError):
            laplace.verify(base, cert)

    def test_robust_search_escapes_nominal_ray(self):
        goal = {
            "kind": "uncertain-jets", "delay": "0",
            "nodes": [{"z": ["1", "0"], "multiplicity": 1},
                      {"z": ["2", "0"], "multiplicity": 1}],
            "scaled_center": [["1/2", "0"], ["1/3", "0"]],
            "scaled_columns": [[["1", "0"], ["0", "0"]]],
            "radius": "1/2",
        }
        # The nominal witness (1,0) pays its entire nominal gain. The second
        # observation forces 4/9, attained by (4/3) exp(-2s).
        result = round_trip(goal)
        self.assertEqual(result["lower_sq"], "4/9")
        self.assertEqual(result["upper_sq"], "4/9")
        self.assertEqual(result["optimality_gap_sq"], "0")

    def test_complex_correlation_defeats_both_coordinate_rays(self):
        goal = {
            "kind": "uncertain-jets", "delay": "1/2",
            "nodes": [{"z": ["1", "0"], "multiplicity": 1},
                      {"z": ["2", "0"], "multiplicity": 1}],
            "scaled_center": [["1/2", "5/6"], ["5/6", "1/4"]],
            "scaled_columns": [[["0", "1"], ["1", "0"]],
                               [["0", "2"], ["2", "0"]]],
            "radius": "2",
        }
        # Both coordinate centers lie within their uncertainty radii. The
        # correlated uncertainty vanishes along the complex witness (1,i).
        result = round_trip(goal)
        self.assertEqual(result["lower_sq"], "3/4")
        self.assertEqual(result["penalty"], "0")
        self.assertEqual(laplace.propose(goal)["witness"], [["1", "0"], ["0", "1"]])

        # Zero is admissible when the uncertainty spans both axes.
        goal["scaled_columns"] = [[["1", "0"], ["0", "0"]],
                                  [["0", "0"], ["1", "0"]]]
        self.assertEqual(round_trip(goal)["lower_sq"], "0")

    def test_active_ellipsoid_has_exact_primal_and_dual(self):
        goal = {
            "kind": "uncertain-jets", "delay": "2",
            "nodes": [{"z": ["1", "-1"], "multiplicity": 2}],
            "scaled_center": [["9/5", "1"], ["87/20", "17/5"]],
            "scaled_columns": [[["1", "0"], ["2", "0"]],
                               [["0", "0"], ["1", "0"]]],
            "radius": "1/2",
        }
        # In recentered coordinates v=-c/10 satisfies the active optimality
        # condition for c=(3,4i), achieving the stated energy.
        result = round_trip(goal)
        self.assertEqual(result["lower_sq"], "17/2")
        self.assertEqual(result["upper_sq"], "17/2")
        self.assertEqual(result["optimality_gap_sq"], "0")

    def test_active_irrational_optimum_is_bracketed(self):
        goal = dict(laplace.samples()[3], scaled_center=[["1", "1"]], radius="1/2")
        cert = laplace.propose(goal)
        result = round_trip(goal)
        lower, upper = Q(result["lower_sq"]), Q(result["upper_sq"])
        # The true value is 9/2 - 2 sqrt(2), neither bound is exact.
        self.assertGreaterEqual(Q(9, 2) - upper, 0)
        self.assertLess((Q(9, 2) - upper)**2, 8)
        self.assertGreater((Q(9, 2) - lower)**2, 8)
        self.assertLess(upper - lower, Q(1, 10**24))
        for field, value in (("offset", [["2", "0"]]),
                             ("coefficients", [["0", "0"]]),
                             ("upper_sq", "1")):
            broken = dict(cert, primal=dict(cert["primal"], **{field: value}))
            with self.subTest(field=field), self.assertRaises(ValueError):
                laplace.verify(goal, broken)

    def test_lower_only_receipts_keep_their_verdict_schema(self):
        goal = laplace.samples()[3]
        original = {"source_sha256": laplace._hash(goal), "witness": [["1/2", "0"]],
                    "penalty": "1/8", "lower_sq": "1/8"}
        self.assertEqual(laplace.verify(goal, original), {
            "kind": "uncertain-jets", "jets": 1, "lower_sq": "1/8",
            "witness_energy_sq": "1/8", "penalty": "1/8",
        })

    def test_dyadic_robust_search_is_opt_in(self):
        base = laplace.samples()[3]
        for radius, optimum in (("0", "1/2"), ("1/4", "1/8"), ("1", "0")):
            goal = dict(base, radius=radius)
            self.assertEqual(laplace.propose(goal), laplace.propose(goal, robust_search="exact"))
            cert = laplace.propose(goal, robust_search="dyadic")
            result = laplace.verify(goal, cert)
            self.assertEqual(result["lower_sq"], optimum)
            self.assertEqual(result["upper_sq"], optimum)
            self.assertEqual(result["optimality_gap_sq"], "0")
        for goal, policy in ((base, "auto"), (laplace.samples()[0], "dyadic")):
            with self.assertRaisesRegex(ValueError, "unsupported robust search"):
                laplace.propose(goal, robust_search=policy)
        with self.assertRaises(ValueError):
            laplace.propose(dict(base, robust_search="dyadic"))

    def test_dyadic_nearly_dependent_complex_columns(self):
        goal = dict(laplace.samples()[3], radius="1/7",
                    nodes=[{"z": ["1", "0"], "multiplicity": 1},
                           {"z": ["2", "0"], "multiplicity": 1}],
                    scaled_center=[["2", "-1"], ["3", "0"]],
                    scaled_columns=[[["1", "0"], ["0", "1"]],
                                    [["1", "0"], ["1/1000000", "1"]]])
        with patch.object(laplace, "_solve_many", wraps=laplace._solve_many) as solves:
            cert = laplace.propose(goal, robust_search="dyadic")
            self.assertEqual(solves.call_count, 2)
        with patch.object(laplace, "_dyadic_offset", side_effect=AssertionError("search in replay")), \
                patch.object(laplace, "_solve_many", side_effect=AssertionError("solve in replay")):
            result = laplace.verify(goal, json.loads(json.dumps(cert)))
        # Both intervals must contain the same optimum, with no numerical tolerance.
        original = round_trip(goal)
        self.assertLessEqual(Q(result["lower_sq"]), Q(original["upper_sq"]))
        self.assertLessEqual(Q(original["lower_sq"]), Q(result["upper_sq"]))
        self.assertLess(Q(result["optimality_gap_sq"]), Q(1, 10**18))
        for pair in cert["witness"] + cert["primal"]["offset"]:
            for scalar in pair:
                self.assertEqual((Q(scalar) * 2**96).denominator, 1)
        # Lower the support payment by a single unit on the 64-bit ceiling grid.
        bad = dict(cert, penalty=str(Q(cert["penalty"]) - Q(1, 2**64)))
        with self.assertRaisesRegex(ValueError, "insufficient support"):
            laplace.verify(goal, bad)

    def test_dyadic_projection_retains_nominal_fallback(self):
        goal = laplace.samples()[3]
        # A feasible step in the wrong direction increases the primal energy.
        with patch.object(laplace, "_dyadic_offset", return_value=[laplace._C(Q(1, 4))]):
            cert = laplace.propose(goal, robust_search="dyadic")
        result = laplace.verify(goal, cert)
        self.assertEqual(result["lower_sq"], "1/8")
        self.assertEqual(result["upper_sq"], "1/2")
        self.assertEqual(cert["primal"]["offset"], [["0", "0"]])
        with patch.object(laplace, "_dyadic_offset", return_value=[laplace.ONE]):
            with self.assertRaisesRegex(ValueError, "outside ball"):
                laplace.propose(goal, robust_search="dyadic")

    def test_mutations_and_source_binding(self):
        for goal in laplace.samples():
            original = laplace.propose(goal)
            for name in original:
                bad = copy.deepcopy(original)
                if type(bad[name]) is list:
                    bad[name][0][0] = "7"
                else:
                    bad[name] = "999"
                with self.subTest(kind=goal["kind"], field=name), self.assertRaises(ValueError):
                    laplace.verify(goal, bad)
            with self.assertRaises(ValueError):
                laplace.verify(dict(goal, delay="17"), original)
            with self.assertRaises(ValueError):
                laplace.verify(goal, dict(original, extra=True))

    def test_reject_invalid_domains(self):
        source, _, causal, robust = laplace.samples()
        goals = [dict(source, nodes=source["nodes"] * 2),
                 dict(source, delay="-1"), dict(source, delay="0/2"),
                 dict(source, delay="1/00"), dict(source, delay=1),
                 dict(source, nodes=[{"z": ["0", "1"], "multiplicity": 1}]),
                 dict(source, nodes=[{"z": ["1", "0"], "multiplicity": True}]),
                 dict(causal, q="1"), dict(causal, q="1/2"), dict(causal, decay="0"),
                 dict(causal, order=13), dict(robust, radius="-1"), dict(robust, scaled_columns=[])]
        for goal in goals:
            with self.subTest(goal=goal), self.assertRaises(ValueError):
                laplace.propose(goal)


if __name__ == "__main__":
    unittest.main()
