"""Independent exact filter admission controls."""
from copy import deepcopy
from fractions import Fraction as Q
import unittest

import analysis_cli as cli
import positive_real as pr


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


if __name__ == "__main__":
    unittest.main()
