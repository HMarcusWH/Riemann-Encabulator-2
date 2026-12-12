"""Exact reference and adversarial tests for the finite trace-rank witness."""

import copy
import math
import random
import unittest
from fractions import Fraction
from unittest.mock import patch

import rankbound


def direct_rank(goal):
    # The rank of a real sum of vv^T equals the column rank of its
    # factor. Compute that rank by exact row elimination on the input.
    rows = [[Fraction(x) for x in row] for row in goal["signal"]]
    rank = 0
    for column in range(goal["dimension"]):
        pivot = next((i for i in range(rank, len(rows)) if rows[i][column]), None)
        if pivot is None:
            continue
        rows[rank], rows[pivot] = rows[pivot], rows[rank]
        for i in range(rank + 1, len(rows)):
            multiplier = rows[i][column] / rows[rank][column]
            rows[i] = [x - multiplier * y for x, y in zip(rows[i], rows[rank])]
        rank += 1
    return rank


class RankBounds(unittest.TestCase):
    def test_mixed_denominators_and_sparse_entries(self):
        goal = dict(kind="trace-rank", dimension=3, signal=[["-1/2", "0", "1/3"]],
                    plus=[["1/3", "0", "2/5"]], minus=[["1/3", "0", "2/5"]])
        with patch("rankbound.Fraction", wraps=Fraction) as parse:
            self.assertEqual(rankbound._parse(goal), (3, [
                ("signal", [-15, 0, 10]), ("plus", [10, 0, 12]), ("minus", [10, 0, 12])], 30))
            self.assertEqual(parse.call_count, 4)
            rankbound._parse(goal)
            self.assertEqual(parse.call_count, 8)
        self.assertEqual(rankbound._by_entries(goal), rankbound._by_pairings(goal))
        self.check_bound(goal)

    def test_unique_token_budget(self):
        n = rankbound.MAX_DIMENSION
        rows = [[str(i*n+j) for j in range(n)] for i in range(rankbound.MAX_TOTAL_ROWS)]
        goal = dict(kind="trace-rank", dimension=n, signal=rows, plus=[], minus=[])
        self.assertEqual(rankbound._parse(goal)[1][-1][1][-1], n*len(rows)-1)
        with patch("rankbound.MAX_CACHED_TOKENS", 1):
            self.assertEqual(rankbound._parse(goal)[1][-1][1][-1], n*len(rows)-1)
        with self.assertRaisesRegex(ValueError, "factor row limit"):
            rankbound._parse(dict(goal, plus=[rows[0]]))

    def check_bound(self, goal):
        cert = rankbound.propose(goal)
        answer = rankbound.verify(goal, cert)
        self.assertLessEqual(answer["rank_lower"], direct_rank(goal))
        self.assertGreaterEqual(answer["rank_lower"], answer["optimized_scale_lower"])
        self.assertGreaterEqual(answer["rank_lower"], answer["equal_weight_lower"])
        self.assertGreaterEqual(answer["optimized_scale_lower"], answer["fixed_lemma_lower"])
        return answer

    def test_separated_and_signed(self):
        first, signed, cancelled = [self.check_bound(goal) for goal in rankbound.samples()]
        self.assertEqual(first["rank_lower"], 3)
        self.assertEqual(first["relative_weight"], "9")
        self.assertEqual(first["optimized_scale_lower"], 2)
        self.assertEqual(first["fixed_lemma_lower"], 0)
        self.assertEqual(first["equal_weight_lower"], 1)
        self.assertEqual(signed["rank_lower"], 1)
        self.assertEqual(cancelled["rank_lower"], 0)

    def test_sharp_example_rotated_orthogonal_axes(self):
        # A normalized Hadamard change hides the maximizing decomposition.
        rows = [["1/2", "1/2", "1/2", "1/2"], ["1/2", "-1/2", "1/2", "-1/2"],
                ["1/2", "1/2", "-1/2", "-1/2"]]
        for multiplier in (1, 2, 3, 13):
            half = Fraction(multiplier, 2)
            goal = {"kind": "trace-rank", "dimension": 4, "signal": rows,
                    "plus": [[str(x) for x in (half, -half, -half, half)]], "minus": []}
            result = self.check_bound(goal)
            self.assertEqual(result["relative_weight"], str(multiplier**2))
            self.assertEqual(result["rank_lower"], 3)

    def test_zero_and_flat_cases(self):
        base = {"kind": "trace-rank", "dimension": 1, "signal": [], "plus": [], "minus": []}
        for goal in (base, dict(base, plus=[["3"]]), dict(base, minus=[["3"]])):
            self.assertEqual(self.check_bound(goal)["rank_lower"], 0)
        self.assertEqual(self.check_bound(dict(base, signal=[["1/7"]]))["rank_lower"], 1)
        self.assertEqual(self.check_bound(dict(base, signal=[["1"]], minus=[["3"]]))["rank_lower"], 0)

    def test_exact_reference_sweep(self):
        rng = random.Random(7919)
        for _ in range(200):
            n = rng.randint(1, 8)
            goal = {"kind": "trace-rank", "dimension": n}
            for key in ("signal", "plus", "minus"):
                goal[key] = [[str(Fraction(rng.randint(-4, 4), rng.randint(1, 5)))
                              for _ in range(n)] for _ in range(rng.randint(0, n))]
            result = self.check_bound(goal)
            cert = rankbound.propose(goal)
            energy = Fraction(cert["frobenius_squared"])
            if energy:
                # Compare against fixed weights chosen independently of the optimum.
                for weight in (1, Fraction(3, 2), 2, Fraction(9, 4), 10, 105):
                    numerator = Fraction(cert["trace_signal"]) + weight * Fraction(cert["trace_signed"])
                    score = max(0, numerator)**2 / energy - cert["positive_index_cap"] * weight**2
                    self.assertGreaterEqual(result["rank_lower"], math.ceil(score))

    def test_altered_output_and_changed_subject(self):
        goal = rankbound.samples()[0]
        cert = rankbound.propose(goal)
        for key, value in cert.items():
            altered = dict(cert)
            altered[key] = value + 1 if type(value) is int else value + "0"
            with self.assertRaises(ValueError):
                rankbound.verify(goal, altered)
        with self.assertRaises(ValueError):
            rankbound.verify(goal, dict(cert, positive_index_cap=True))
        with self.assertRaises(ValueError):
            rankbound.verify(goal, dict(cert, unrelated=True))
        changed = copy.deepcopy(goal)
        changed["signal"][0][0] = "-1"  # Identical component, different source.
        with self.assertRaises(ValueError):
            rankbound.verify(changed, cert)

    def test_resource_limits_and_invalid_domains(self):
        base = {"kind": "trace-rank", "dimension": 1, "signal": [], "plus": [], "minus": []}
        cases = [dict(base, extra=True), dict(base, dimension=True), dict(base, dimension=25),
                 dict(base, signal=[["1", "0"]]), dict(base, plus=None), dict(base, minus=[["0"]] * 65),
                 dict(base, signal=[["1/2147483647"], ["1/2147483646"], ["1/2147483645"]])]
        for x in (False, 0, "1/0", "0/2", "0.5", "1e100000000", str(2**32), None):
            cases.append(dict(base, signal=[[x]]))
        for case in cases:
            with self.assertRaises(ValueError):
                rankbound.propose(case)
            with self.assertRaises(ValueError):
                rankbound.verify(case, {})


if __name__ == "__main__":
    unittest.main()
