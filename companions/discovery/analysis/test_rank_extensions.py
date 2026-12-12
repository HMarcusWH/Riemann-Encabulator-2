"""Opt-in positive span and positive spectral multiplicity receipts."""
from collections import Counter
from copy import deepcopy
from fractions import Fraction as Q
import json
import random
import unittest
from unittest.mock import patch

import analysis_cli as api
import minrank
from qualify import rank_cases
import rankbound
from test_rankbound import direct_rank


def split(goal):
    # This preserves every entry of the positive Gram matrix.
    return dict(goal, plus=[[str(c * Q(x)) for x in row]
                            for row in goal["plus"] for c in (Q(3, 5), Q(4, 5))])


def replay(goal):
    proof = json.loads(api.wire(api.construct(goal)))
    return api.replay(goal, proof)["results"][0]


class PositiveSpan(unittest.TestCase):
    def test_splits_and_corruptions(self):
        counts = Counter()
        for _, _, _, goal in rank_cases():
            variant = split(goal)
            requested = dict(variant, positive_cap="span-v1")
            original = rankbound.propose(goal)
            relaxed = rankbound.propose(variant)
            for key in ("trace_signal", "trace_signed", "frobenius_squared"):
                self.assertEqual(relaxed[key], original[key])
            answer = replay(requested)
            self.assertEqual(answer["positive_index_cap"], direct_rank(dict(goal, signal=goal["plus"])))
            self.assertEqual(answer["rank_lower"], original["rank_lower"])
            self.assertEqual(answer["aggregate_optimum"]["minimum_rank"], answer["rank_lower"])
            self.assertLessEqual(answer["rank_lower"], direct_rank(goal))
            counts["split" if variant["plus"] else "empty"] += 1
            if relaxed["rank_lower"] < original["rank_lower"]:
                counts["weaker"] += 1
                counts["zero"] += relaxed["rank_lower"] == 0
            corrupt = rankbound.propose(requested)
            span = corrupt["span"]
            if span["R"]:
                span["R"][0][span["columns"][0]] = "2"
            else:
                span["R"].append([])
            with self.assertRaises(ValueError):
                rankbound.verify(requested, corrupt)
        self.assertEqual(counts, {"split": 134, "empty": 82, "weaker": 84, "zero": 75})

    def test_multiplication_and_binding(self):
        legacy = split(rankbound.samples()[0])
        goal = dict(legacy, positive_cap="span-v1")
        self.assertEqual(replay(legacy)["rank_lower"], 0)
        proof = rankbound.propose(goal)
        self.assertEqual(proof["span"], {"columns": [3], "R": [["0", "0", "0", "1"]]})
        with patch("rankbound._span", side_effect=AssertionError):
            self.assertEqual(rankbound.verify(goal, proof)["rank_lower"], 3)
        bad = deepcopy(proof)
        bad["span"]["R"][0][0] = "1"  # Leaves the selected column intact.
        with self.assertRaisesRegex(ValueError, "product"):
            rankbound.verify(goal, bad)
        for changed in (legacy, dict(goal, plus=goal["plus"][::-1])):
            with self.assertRaises(ValueError):
                rankbound.verify(changed, proof)
        with self.assertRaises(ValueError):
            rankbound.verify(goal, rankbound.propose(legacy))
        with self.assertRaises(ValueError):
            rankbound.propose(dict(goal, positive_cap="unknown"))
        # A tighter cap changes the aggregate minimum and needs its own dual.
        packet = api.construct(goal)
        packet["proofs"][api.digest(goal)]["optimality"] = api.construct(legacy)["proofs"][
            api.digest(legacy)]["optimality"]
        with self.assertRaises(ValueError):
            api.replay(goal, packet)

    def test_span_limits_and_zero_rows(self):
        base = dict(kind="trace-rank", dimension=2, signal=[], minus=[], plus=[["0", "0"]],
                    positive_cap="span-v1")
        self.assertEqual(replay(base)["positive_index_cap"], 0)
        goal = dict(base, plus=[["1", "1"]])
        proof = rankbound.propose(goal)
        for invalid in [None, {}, {"columns": [False], "R": [["1", "1"]]},
                        {"columns": [2], "R": [["1", "1"]]},
                        {"columns": [0, 0], "R": [["1", "1"], ["1", "1"]]},
                        {"columns": [0], "R": [["1"]]}, {"columns": [], "R": []}]:
            with self.assertRaises(ValueError):
                rankbound.verify(goal, dict(proof, span=invalid))
        for bad in [True, "1/0", "1e90", "2/2", "0" * 1501, str(1 << 2400), "1/" + str(1 << 2400)]:
            with self.assertRaises(ValueError):
                rankbound.verify(goal, dict(proof, span={"columns": [0], "R": [["1", bad]]}))

    def test_large_basis(self):
        # The last column needs the inverse of an upper bidiagonal matrix.
        n = rankbound.MAX_DIMENSION
        plus = [["1" if j == i else str(2**32-1) if j == i+1 else "0" for j in range(n)]
                for i in range(n-1)]
        goal = dict(kind="trace-rank", dimension=n, signal=[], minus=[], plus=plus, positive_cap="span-v1")
        self.assertEqual(replay(goal)["positive_index_cap"], n-1)
        self.assertGreater(len(rankbound.propose(goal)["span"]["R"][0][-1]), 200)


def paired(**changes):
    return {**minrank.samples()[0], "positive_multiplicity": 2, **changes}


class SpectralMultiplicity(unittest.TestCase):
    def test_terminal_group_and_sharp_threshold(self):
        for a, total, f, expected in [(4, 4, "4", 4), (3, 4, "4", None), (3, 4, "9/2", 4),
                                      (3, 12, "84", None), (3, 12, "171/2", 2)]:
            goal = paired(a=str(a), T=str(total), F=f)
            result = replay(goal)
            self.assertEqual(result["feasible"], expected is not None)
            self.assertEqual(result.get("minimum_rank"), expected)
            self.assertEqual(result["positive_multiplicity"], 2)
            if expected is not None:
                self.assertEqual(result["used_energy"], f)
                self.check_diagonal(goal, result)
        self.assertEqual(replay(minrank.samples()[0])["minimum_rank"], 3)

    def check_diagonal(self, goal, result):
        # Expand only tiny examples, independently of the block-size formula.
        a, h = [], []
        for d, x, z in result["signal_and_sum_blocks"]:
            a.extend([Q(x)] * d)
            h.extend([Q(z)] * d)
        self.assertEqual(len(a), goal["n"])
        self.assertTrue(all(c % goal["positive_multiplicity"] == 0 for c in Counter(a).values()))
        self.assertEqual(sum(x > 0 for x in a), result["minimum_rank"])
        self.assertLessEqual(sum(z > x for x, z in zip(a, h)), goal["p"])
        self.assertLessEqual(sum(a), Q(goal["a"]))
        self.assertGreaterEqual(sum(h), Q(goal["T"]))
        self.assertLessEqual(sum(x*x for x in h), Q(goal["F"]))

    def test_replay_does_not_optimize_and_rejects_mutations(self):
        goal = paired(T="4", F="9/2")
        proof = minrank.propose(goal)
        with patch("minrank._allocation", side_effect=AssertionError):
            self.assertEqual(minrank.verify(goal, proof)["minimum_rank"], 4)
        for changes in ({"rank": 3}, {"rank": True}, {"positive_multiplicity": True},
                        {"rates": ["1", "1", "1"]}, {"rates": ["3/2", "1", "0"]},
                        {"rates": ["3/2", "1", "1/2", "0"]}, {"lower": "trace"},
                        {"lower": ["0", "0"]}, {"lower": ["1", "-1"]}, {"lower": ["1e5", "0"]},
                        {"lower": [str(1 << 3750), "0"]}, {"rule": "foreign"}):
            with self.assertRaises(ValueError):
                minrank.verify(goal, dict(proof, **changes))
        with self.assertRaises(ValueError):
            minrank.verify(dict(goal, positive_multiplicity=1), proof)
        with self.assertRaises(ValueError):
            minrank.verify(goal, minrank.propose(minrank.samples()[0]))
        with self.assertRaises(ValueError):
            minrank.verify(goal, minrank.propose(dict(goal, F="4")))  # strict equality cannot exclude
        for b in (True, 0, -1, 3, 5, "2", None):
            with self.assertRaises(ValueError):
                minrank.propose(dict(goal, positive_multiplicity=b))

    def test_zero_and_large_capacities(self):
        self.assertEqual(replay(paired(T="-1", F="0"))["minimum_rank"], 0)
        self.assertEqual(replay(paired(a="0", p=0))["obstruction"], "trace")
        self.assertEqual(replay(paired(T="1", p=0))["excluded_by"], "trace")
        self.assertEqual(replay(paired(a="0", p=4))["minimum_rank"], 0)
        self.assertEqual(replay(paired(n=10**9, p=0, T="100", a="100", F="1/100",
                                       positive_multiplicity=10**5))["minimum_rank"], 10**6)

    def test_ordinary_and_diagonal_controls(self):
        rng = random.Random(463)
        for _ in range(250):
            n = rng.randint(1, 10)
            a, t, f = (str(rng.randint(0, 24)) for _ in range(3))
            base = dict(kind="hidden-rank", n=n, p=rng.randint(0, n), a=a, T=t, F=f)
            ordinary = replay(base)
            unit = replay(dict(base, positive_multiplicity=1))
            self.assertEqual(unit.get("minimum_rank"), ordinary.get("minimum_rank"))
            b = rng.choice([j for j in range(1, n+1) if n % j == 0])
            signal = [rng.randint(0, 5) for _ in range(n // b)]
            values = [x for x in signal for _ in range(b)]
            sums = [rng.randint(-2, 6) for _ in range(n)]
            goal = paired(n=n, positive_multiplicity=b, p=sum(z > x for x, z in zip(values, sums)),
                          a=str(sum(values)), T=str(sum(sums)), F=str(sum(x*x for x in sums)))
            result = replay(goal)
            self.assertTrue(result["feasible"])
            self.assertLessEqual(result["minimum_rank"], sum(x > 0 for x in values))
            self.check_diagonal(goal, result)


if __name__ == "__main__":
    unittest.main()
