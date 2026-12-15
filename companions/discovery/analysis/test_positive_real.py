"""Independent exact filter admission controls."""
from copy import deepcopy
from fractions import Fraction as Q
import unittest

import analysis_cli as cli
import positive_real as pr
import positive_real_bernstein as bernstein


class FilterOracleTests(unittest.TestCase):
    def setUp(self):
        self.p = pr.samples()[0]["problem"]
        self.w = pr.propose(self.p)

    def test_receipt_and_digest(self):
        g = pr.samples()[0]
        self.assertEqual(pr.verify(self.p, self.w), {
            "type": "positiveRealFilterOptimum", "value": "1",
            "problemSha256": "47cd74f5023c28b8b23cc49a2b638c63d58c5cf6ba00239d5e3b49a5e3d76143"})
        batch = {"kind": "all", "goals": [g, g]}
        e = cli.construct(batch)
        result = cli.replay(batch, e)
        self.assertEqual((result["unique_goals"], result["status"]), (1, "established"))
        self.assertEqual(result["results"][0]["value"], "1")
        with self.assertRaises(ValueError):
            cli.replay(g, e)

    def test_discovery_flags_require_explicit_booleans(self):
        for bad in ("false", "true", 1, None):
            for options in (dict(filter_lp=bad), dict(filter_lp=True, allow_bounds=bad)):
                with self.subTest(options=options), self.assertRaisesRegex(ValueError, "boolean"):
                    cli.construct(pr.samples()[0], **options)

    def test_repeated_rationals_and_signed_moments_keep_exact_cost(self):
        matrix = [[Q(3), Q(1, 2)], [Q(-1, 2), Q(1)], [Q(-2), Q(-1)]]
        for sign in ("-1", "1"):
            box = dict(sign=sign, box=[[0, "1"], [1, "1"], [2, "1/4"]])
            # Three parses (one repeated), six products and six additions.
            meter = pr.Meter(15, 3)
            result = pr._moments(matrix, box, sign, meter)
            self.assertEqual(result, [int(sign)*x for x in (Q(2), Q(5, 4))])
            self.assertEqual((meter.work, meter.peak), (15, 3))
            with self.assertRaises(pr.Capacity):
                meter.parse("1")
            with self.assertRaises(pr.Capacity):
                pr._moments(matrix, box, sign, pr.Meter(14, 3))
        meter = pr.Meter(10, 4)
        meter.parse("1")
        for bad in ("1/1", "01", True, ["1"]):
            with self.assertRaises(ValueError):
                meter.parse(bad)

    def test_tied_and_asymmetric_targets(self):
        for r, s, t, sign, q in [(2, 2, 1, "1", "1"), (5, 9, 2, "1", "3"),
                                  (11, 6, 2, "-1", "4")]:
            g = dict(self.p, rowMajor=list(map(str, (r, t, -s, t))))
            w = pr.propose(g)
            self.assertEqual(w["sign"], sign)
            self.assertEqual(pr.verify(g, w)["value"], q)
        g = dict(self.p, signs=["-1"])
        self.assertEqual(pr.verify(g, pr.propose(g))["value"], "1")

    def test_gap_is_not_an_optimum(self):
        w = dict(self.w, lower=self.w["lower"][:1])
        self.assertEqual(pr.bounds(self.p, w), {
            "covered": ["-1"], "lower": "0", "upper": "1", "complete": False})
        for altered in [w, dict(self.w, value="1/2"), dict(self.w, lower=[])]:
            with self.assertRaises(ValueError):
                pr.verify(self.p, altered)
        for i in range(2):
            altered = deepcopy(self.w)
            altered["lower"][i]["box"] = []
            with self.assertRaises(ValueError):
                pr.verify(self.p, altered)

    def test_input_and_witness_mutations(self):
        for bad in [dict(self.p, rowMajor=["2", "1", "-2", "3"]),
                    dict(self.p, signs=["1", "-1"]), dict(self.p, signs=[-1, 1]),
                    dict(self.p, signs=["-1", "-1"]), dict(self.p, columns=True),
                    dict(self.p, rows=4097), dict(self.p, rows=1),
                    dict(self.p, extra=None)]:
            with self.assertRaises(ValueError):
                pr.verify(bad, self.w)
        for changes in [{"a": ["-1", "1"]}, {"a": ["1","2"]}, {"boundary": "sampled"},
                        {"sign": 1}, {"sign": "-1"}, {"value": "2/2"},
                        {"value": "-0"}, {"proof": {}}, {"value": "9"*257},
                        {"lower": self.w["lower"][::-1]}]:
            with self.assertRaises(ValueError):
                pr.verify(self.p, dict(self.w, **changes))
        for box in [[[1, "2"]], [[2, "1"]], [[True, "1"]], [[1, "0"]], [[1,"1"], [1,"1"]]]:
            bad = deepcopy(self.w)
            bad["lower"][0]["box"] = box
            with self.assertRaises(ValueError):
                pr.verify(self.p, bad)

    def test_exact_pivots_and_intervals(self):
        meter = pr.Meter(10000, 256)
        pr.check_psd([Q(2), Q(1)], Q(1), meter)
        pr.check_psd([Q(1), Q(0)], Q(1), meter)
        with self.assertRaisesRegex(ValueError, "cross term"):
            pr.check_psd([Q(1), Q(1)], Q(1), meter)
        with self.assertRaisesRegex(ValueError, "negative shifted pivot"):
            pr.check_psd([Q(2), Q(2)], Q(1), meter)
        pr.boundary([Q(1), Q(3,4), Q(1,2)], "chebyshev", meter)
        with self.assertRaisesRegex(ValueError, "negative boundary"):
            pr.boundary([Q(1), Q(0), Q(2)], "chebyshev", meter)
        with self.assertRaises(pr.Capacity):
            pr.boundary([Q(1), Q(0), Q(1)], "chebyshev", meter)

    def test_resource_boundary(self):
        snapshots = []
        pr.verify(self.p, self.w, track=snapshots.append)
        cost, peak = snapshots[0]()
        pr.verify(self.p, self.w, max_work=cost, max_bits=peak)
        for limits in [dict(max_work=cost-1), dict(max_bits=peak-1)]:
            with self.assertRaises(pr.Capacity):
                pr.verify(self.p, self.w, **limits)


class FilterBoundTests(unittest.TestCase):
    def setUp(self):
        # P(x) = 2 x^2. The two lower certificates use disjoint contacts.
        self.problem = dict(pr.samples()[0]["problem"], columns=3,
                            rowMajor=["2", "0", "1", "-2", "0", "1"])
        self.proof = dict(a=["1", "0", "1"], sign="-1", value="1", upper="1",
                          boundary=dict(kind="bernsteinV1", left=0, right=0, square=["0", "1"],
                                        residual=["2"], tree="0"),
                          lower=[dict(sign="-1", value="1", box=[[1, "1"]], contacts=[["0", "1"]]),
                                 dict(sign="1", value="1", box=[[0, "1"]],
                                      contacts=[["-1", "1/2"], ["1", "1/2"]])])

    def test_strict_separation_of_claims_and_metering(self):
        snapshots = []
        claim = pr.verify_bounds(self.problem, self.proof, track=snapshots.append)
        self.assertEqual(claim, dict(type=pr.BOUNDS, lower="1", upper="1",
                                     problemSha256=pr.problem_sha256(self.problem)))
        with self.assertRaises(ValueError):
            pr.verify(self.problem, self.proof)
        with self.assertRaises(ValueError):
            pr.encode_optimum(self.problem, self.proof, claim)
        with self.assertRaises(ValueError):
            pr.encode_filter(self.problem, self.proof, dict(claim, upper="2"))
        cost, peak = snapshots[0]()
        self.assertEqual(pr.verify_bounds(self.problem, self.proof, max_work=cost, max_bits=peak), claim)
        for limits in [dict(max_work=cost-1), dict(max_bits=peak-1)]:
            with self.assertRaises(pr.Capacity):
                pr.verify_bounds(self.problem, self.proof, **limits)

    def test_altered_bounds_and_contacts(self):
        lower = self.proof["lower"]
        for invalid in [dict(value="0"), dict(value="2"), dict(upper="3/2"),
                        dict(sign="0"), dict(a=["1", "1", "0"]),
                        dict(lower=lower[:1]), dict(lower=lower[::-1]), dict(extra=0)]:
            with self.assertRaises(ValueError):
                pr.verify_bounds(self.problem, dict(self.proof, **invalid))
        for bad in [dict(value="0"), dict(box=[[0, "1"]]), dict(contacts=[]),
                    dict(contacts=[["0", "-1"]]), dict(contacts=[["0", "2"]]),
                    dict(contacts=[["3", "1"]]), dict(contacts=[["0", "1/2"]]*2),
                    dict(contacts=[["1", "1/2"], ["-1", "1/2"]]),
                    dict(contacts=[["-1", "1"]]*4), dict(contacts=[[True, "1"]])]:
            with self.assertRaises(ValueError):
                pr.verify_bounds(self.problem, dict(self.proof, lower=[dict(lower[0], **bad), lower[1]]))

    def test_bernstein_factors_and_tree(self):
        def meter():
            return pr.Meter(pr.MAX_WORK, pr.MAX_BITS)

        for a, l, r in [([1, 1], 1, 0), ([1, -1], 0, 1), ([1, 0, -1], 1, 1),
                        ([1, 0, 1], 0, 0), ([1], 0, 0)]:
            coeff = list(map(Q, a))
            cert = bernstein.propose(coeff, [Q(0)], meter())
            self.assertEqual((cert["left"], cert["right"]), (l, r))
            bernstein.verify(coeff, cert, meter())
        # Without the square factor, the global Bernstein vector has a negative
        # component, but subdividing at zero certifies both complete subintervals.
        tree = dict(self.proof["boundary"], square=["1"], residual=["0", "0", "2"], tree="100")
        pr.verify_bounds(self.problem, dict(self.proof, boundary=tree))
        for bad in [dict(residual=["0", "0", "3"]), dict(square=["-1", "0"]), dict(square=[]),
                    dict(kind="bernstein"), dict(left=True), dict(right=-1), dict(left=1),
                    dict(tree="0"), dict(tree="10"), dict(tree="1000"), dict(tree="1x0"),
                    dict(tree="1"*31+"0"*32), dict(tree="0"*4096), dict(tree=[])]:
            with self.assertRaises(ValueError):
                pr.verify_bounds(self.problem, dict(self.proof, boundary=dict(tree, **bad)))

    def test_full_degree_bernstein_expansion(self):
        # The two degree-23 polynomials agree at 24 distinct points. This test uses
        # exact evaluation of T_j at scalar arguments rather than power expansion.
        a = [Q(1)] + [Q((-1)**j*j, 300) for j in range(1, 24)]
        b = bernstein.propose(a, [], pr.Meter(pr.MAX_WORK, pr.MAX_BITS))
        bernstein.verify(a, b, pr.Meter(pr.MAX_WORK, pr.MAX_BITS))
        residual = list(map(Q, b["residual"]))
        for i in range(24):
            x = Q(2*i-23, 23)
            t = [Q(1), x]
            while len(t) < len(a):
                t.append(2*x*t[-1]-t[-2])
            self.assertEqual(sum(v*x**k for k, v in enumerate(residual)),
                             sum(c*v for c, v in zip(a, t, strict=True)))

    def test_bounds_require_an_explicit_policy_even_for_a_point(self):
        goal = dict(kind="positive-real-filter", problem=self.problem)
        key = cli.digest(goal)
        envelope = dict(format=cli.FORMAT, target=key, proofs={key: self.proof})
        with self.assertRaises(ValueError):
            cli.replay(goal, envelope)
        result = cli.replay(goal, envelope, allow_bounds=True)
        self.assertEqual(result["results"][0]["type"], pr.BOUNDS)
        with self.assertRaises(ValueError):
            cli.construct(goal, allow_bounds=True)


if __name__ == "__main__":
    unittest.main()
