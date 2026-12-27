"""Mutation, transfer, packing and exhaustive controls for the comparison cases."""
from copy import deepcopy
from fractions import Fraction
from itertools import product
import json
from pathlib import Path
from random import Random
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
DISCOVERY = ROOT / "companions/discovery"
sys.path.insert(0, str(DISCOVERY))
import research_case as rc
from tensor_transfer import judge, propose_gain, propose_lifts


def example(name):
    return json.loads((DISCOVERY / "examples" / (name + ".json")).read_bytes())


class Gain(unittest.TestCase):
    def setUp(self):
        self.g = example("gain-exclusion")
        self.e = propose_gain(self.g)

    def test_tail_and_shared_context(self):
        result = judge.check_gain(self.g, self.e)
        self.assertEqual((result["first_scale"], result["stride"], result["gain_at_least"]), (7, 2, "6"))
        self.assertEqual(len(result["conditional_on"]), 1)
        self.assertEqual(self.e["newton"][1], ["0", "18", "8"])
        for change in (dict(family="another"), dict(stride=1), dict(origin=2),
                       dict(charge=["0"]), dict(cap="6"), dict(admissibility=[["1"]])):
            with self.assertRaisesRegex(ValueError, "context"):
                judge.check_gain(dict(self.g, **change), self.e)

    def test_zero_and_late_failure(self):
        for change in (dict(lanes=["0"]), dict(admissibility=[["1000000", "-1"]]),
                       dict(final_price=["0", "6"]), dict(admissibility=[["-10000000000000", "1"]])):
            self.assertIsNone(propose_gain(dict(self.g, **change)))
        almost = dict(self.g, final_price=["0", "6"])
        with self.assertRaises(ValueError):
            judge.check_gain(almost, dict(self.e, goal_sha256=judge.digest(almost)))
        for change in (dict(epsilon="0"), dict(epsilon="-1"), dict(lanes=["1/2"]),
                       dict(cap_from=True), dict(stride=0), dict(cap="2/2"), dict(charge=["1e2"]),
                       dict(lanes=["0"]*9 + ["1"]), dict(admissibility=[]), dict(excess=True)):
            with self.assertRaises(ValueError):
                propose_gain(dict(self.g, **change))

    def test_reject_earlier_cutoff_and_mutated_coefficients(self):
        for wrong in (True, 0, 2, 4, 10**12+1):
            with self.assertRaises(ValueError):
                judge.check_gain(self.g, dict(self.e, start_index=wrong))
        for i, row in enumerate(self.e["newton"]):
            for j in range(len(row)):
                bad = deepcopy(self.e)
                bad["newton"][i][j] = str(Fraction(row[j]) + 1)
                with self.assertRaises(ValueError):
                    judge.check_gain(self.g, bad)

    def test_other_progressions_and_exact_fractional_margin(self):
        # Compare (3s²+3s-10) and (3s-2) operations with s lanes.
        g = dict(self.g, origin=3, stride=1, cap_from=3, cap="0", epsilon="1/2",
                 initial_price=["-2", "3"], final_price=["-10", "3", "3"],
                 charge=["0"], admissibility=[["-3", "1"]])
        self.assertEqual(judge.check_gain(g, propose_gain(g))["first_scale"], 3)
        delayed = dict(g, cap_from=10**12, stride=5)
        work = {}
        self.assertEqual(judge.check_gain(delayed, propose_gain(delayed, work))["first_scale"], 10**12+3)
        self.assertEqual(work, {"unit": "tail_trials", "count": 1})
        later = dict(g, cap_from=8, admissibility=[["-17", "1"]])
        self.assertEqual(judge.check_gain(later, propose_gain(later))["first_scale"], 17)


class Lifts(unittest.TestCase):
    def test_forced_rows_do_not_consume_the_search_budget(self):
        # The first 11 choices always leave the last pair incompatible.
        # Re-visiting 20 singleton rows on every branch used to exhaust 20,000
        # visits despite being inside the independent 4,096-assignment limit.
        g = dict(format=judge.LIFTS, thresholds=["1/2", "1"],
                 cells=[[["0", "0"], ["-1/24", "0"]]]*11
                       + [[["0", "0"]]]*20 + [[["1", "0"], ["0", "1"]]])
        work = {}
        result = judge.check_lifts(g, propose_lifts(g, work))
        self.assertEqual(result, {"status": "no_common_lift", "assignments": 4096})
        self.assertEqual(work["count"], 8191)

    def test_forced_offsets_preserve_order_and_signed_margins(self):
        g = dict(format=judge.LIFTS, thresholds=["1/6", "-1/9"],
                 cells=[[["-1/3", "0"]], [["0", "0"], ["1/2", "1/9"]], [["0", "-2/9"]]])
        self.assertEqual(propose_lifts(g)["choices"], [0, 1, 0])
        g["cells"][1].pop(0)
        result = judge.check_lifts(g, propose_lifts(g))
        self.assertEqual(result["choices"], [0, 0, 0])
        self.assertEqual(result["margins"], ["0", "0"])
        with self.assertRaisesRegex(ValueError, "exists"):
            judge.check_lifts(g, dict(goal_sha256=judge.digest(g), choices=None))

    def test_scaled_negative_decisions_against_fraction_enumeration(self):
        rng = Random(299)
        outcomes = set()
        for _ in range(120):
            def vector():
                return [Fraction(rng.randint(-6, 6), rng.choice([3, 5, 6, 11, 13])) for _ in range(3)]
            cells = [[vector() for _ in range(rng.randint(1, 3))] for _ in range(5)]
            target = vector()
            g = dict(format=judge.LIFTS, thresholds=list(map(str, target)),
                     cells=[[list(map(str, row)) for row in cell] for cell in cells])
            expected = next((list(ids) for ids in product(*(range(len(c)) for c in cells))
                             if all(sum(c[i][j] for c, i in zip(cells, ids)) >= t
                                    for j, t in enumerate(target))), None)
            outcomes.add(expected is not None)
            proposal = propose_lifts(g)
            self.assertEqual(proposal["choices"], expected)
            judge.check_lifts(g, proposal)
            if expected is not None:
                with self.assertRaisesRegex(ValueError, "exists"):
                    judge.check_lifts(g, dict(proposal, choices=None))
        self.assertEqual(outcomes, {True, False})

    def test_closed_band_needs_endpoints_and_open_cells(self):
        g = example("interval-lifts")
        e = propose_lifts(g)
        r = judge.check_lifts(g, e)
        self.assertEqual((r["coverage"], r["choices"]), ("closed_band", [0, 1]))
        self.assertEqual(r["margins"], ["0", "0", "1", "0", "0"])
        # A negative contribution at a single point cannot be skipped.
        g["cells"] = [[[["0", "1", "1"], ["1/2", "1/2", "-1"]]]]
        self.assertEqual(judge.check_lifts(g, propose_lifts(g))["status"], "no_common_lift")
        # The endpoints alone miss the open interval.
        g["cells"] = [[[["0", "0", "1"], ["1", "1", "1"]]]]
        self.assertEqual(judge.check_lifts(g, propose_lifts(g))["status"], "no_common_lift")
        g["cells"][0][0][0][0] = "-1"
        with self.assertRaises(ValueError):
            propose_lifts(g)

    def test_joint_only(self):
        g = example("simultaneous-lifts")
        e = propose_lifts(g)
        self.assertEqual(judge.check_lifts(g, e)["margins"], ["0"]*3)
        for choices in ([0, 1], [1, 0], [1, True], [1], [1, -1], [1, 2], None):
            with self.assertRaises(ValueError):
                judge.check_lifts(g, dict(e, choices=choices))
        with self.assertRaises(ValueError):
            judge.check_lifts(dict(g, thresholds=["0"]*3), e)

    def test_individual_successes_do_not_compose(self):
        g = dict(format=judge.LIFTS, thresholds=["1", "1"], cells=[[["0", "1"], ["1", "0"]]])
        self.assertEqual(judge.check_lifts(g, propose_lifts(g)), dict(status="no_common_lift", assignments=2))
        g.update(cells=g["cells"] * 13, thresholds=["14", "1"])
        self.assertIsNone(propose_lifts(g))
        with self.assertRaisesRegex(ValueError, "limit"):
            judge.check_lifts(g, dict(goal_sha256=judge.digest(g), choices=None))

    def test_search_against_cartesian_product(self):
        rng = Random(53)
        for _ in range(80):
            cells = [[[rng.randint(-4, 4) for _ in range(3)] for _ in range(3)] for _ in range(4)]
            target = [rng.randint(-2, 7) for _ in range(3)]
            g = dict(format=judge.LIFTS, thresholds=list(map(str, target)),
                     cells=[[list(map(str, v)) for v in c] for c in cells])
            feasible = any(all(sum(xs) >= t for xs, t in zip(zip(*chosen), target)) for chosen in product(*cells))
            self.assertEqual(judge.check_lifts(g, propose_lifts(g))["status"],
                             "common_lift" if feasible else "no_common_lift")


class CaseIntegration(unittest.TestCase):
    def test_independent_scopes(self):
        plan = ROOT / "qa/integration/tensor-transfer/plan.json"
        expected = rc.read_expected(plan.with_name("expected.json"))
        with tempfile.TemporaryDirectory() as tmp:
            case = Path(tmp) / "case"
            rc.pack(plan, case)
            report = rc.check_case(case, expected)
            self.assertEqual(report["unresolved"], [])
            self.assertEqual(report["established"], ["lifts"])
            self.assertEqual(report["conditional"], ["gain", "flags"])
            expected["nodes"]["gain"]["allowed_assumptions"] = []
            self.assertEqual(rc.check_case(case, expected)["unresolved"], ["gain"])


if __name__ == "__main__":
    unittest.main()
