"""Bounded Jacobian ranking, with the original whole-field checker as judge."""
from copy import deepcopy
from fractions import Fraction
from pathlib import Path
import unittest

from . import check, engine, product
from .common import Budget, MAX_BITS, read
from .test_product import independent_hidden_example, unit, wire


def fan(n):
    """Several narrow late couplings and one wide coupling to the same leaves."""
    rows = [{unit(i, n): i + 1} for i in range(n)]
    for i in range(1, n - 1):
        rows[0][tuple(2 * x for x in unit(i, n))] = 1
        rows[i][tuple(3 * x for x in unit(0, n))] = 1
    return wire(rows, n)


def permute(goal, order):
    """Relabel both input and output coordinates, including the metric."""
    changed = deepcopy(goal)
    changed["metric"] = [[goal["metric"][i][j] for j in order] for i in order]
    changed["vector_field"] = [
        [dict(term, exp=[term["exp"][j] for j in order]) for term in goal["vector_field"][i]]
        for i in order]
    return changed


def steps(run):
    return [event for event in run["trace"] if event["status"] == "refine"]


def run(goal, policy="refine-scored", work=2_000_000, bits=MAX_BITS):
    return engine.solve(goal, "auto", work, bits, policy=policy)


class ScoredRefinement(unittest.TestCase):
    def checked(self, goal, policy="refine-scored"):
        report = run(goal, policy)
        self.assertEqual(report["status"], "verified", report)
        fresh = check.admit(goal, report["evidence"])
        self.assertEqual(report["result"], fresh["result"])
        self.assertEqual(report["metrics"]["fresh_admission_work"], fresh["metrics"]["work"])
        return report

    def test_existing_late_controls_and_coordinate_permutations(self):
        template = read(Path(__file__).parent / "examples" / "late-coupling.json")
        for weight in ("1", "-2", "7/3"):
            template["vector_field"][0][-1]["coef"] = weight
            for order in (range(6), (5, 4, 3, 2, 1, 0), (3, 1, 5, 4, 0, 2)):
                with self.subTest(weight=weight, order=order):
                    goal = permute(template, order)
                    first, scored = self.checked(goal, "refine"), self.checked(goal)
                    self.assertEqual(first["evidence"], scored["evidence"])
                    self.assertEqual(first["metrics"]["peak_bits"], scored["metrics"]["peak_bits"])
                    self.assertEqual(sorted(scored["result"]["sizes"]), [1, 1, 1, 1, 2])
                    self.assertEqual(len(steps(first)), 1)
                    event, = steps(scored)
                    self.assertEqual((event["sampled_failures"], event["block_pairs"]), (1, 1))
                    self.assertEqual(event["value"], weight)
                    self.assertGreater(event["scan_work"], 0)

    def test_many_pairs_beat_a_cheaper_single_pair(self):
        goal = fan(5)
        first, scored = self.checked(goal, "refine"), self.checked(goal)
        self.assertEqual(first["result"]["sizes"], scored["result"]["sizes"])
        self.assertEqual((len(steps(first)), len(steps(scored))), (3, 1))
        event, = steps(scored)
        self.assertEqual(event["sampled_failures"], product.MAX_COUNTEREXAMPLES)
        self.assertEqual(event["block_pairs"], 3)
        self.assertEqual(event["estimated_arithmetic"], 80)
        self.assertEqual(event["exponent"], [2, 0, 0, 0, 0])
        self.assertEqual(event["off_block"], [1, 0])
        self.assertEqual(event["value"], "3")
        self.assertGreater(scored["metrics"]["work"], first["metrics"]["work"])
        # Rebind to an altered goal to test whole-field admission, even though
        # neither retained Jacobian coefficient has changed.
        altered = deepcopy(goal)
        altered["vector_field"][0].append({"coef": "1", "exp": [0, 0, 0, 0, 4]})
        with self.assertRaises(ValueError):
            check.admit(altered, check.envelope(altered, scored["evidence"]["proof"]))

    def test_cost_tie_break_then_exponent_order(self):
        rows = [{unit(i, 4): i + 1} for i in range(4)]
        rows[0][(0, 0, 2, 0)] = 1
        rows[0][(0, 2, 0, 0)] = 1
        tied = self.checked(wire(rows, 4))
        self.assertEqual(steps(tied)[0]["exponent"], [0, 0, 1, 0])
        rows[2][(0, 0, 2, 0)] = 1
        cheaper = self.checked(wire(rows, 4))
        self.assertEqual(steps(cheaper)[0]["exponent"], [0, 1, 0, 0])
        self.assertEqual([x["estimated_arithmetic"] for x in steps(cheaper)], [40, 48])

    def test_a_later_fan_enters_the_bounded_sample(self):
        goal = fan(8)
        self.assertEqual(run(goal, "refine")["status"], "open")
        scored = self.checked(goal)
        self.assertEqual(scored["result"]["sizes"], [7, 1])
        self.assertEqual(scored["result"]["selected_coefficients"], 5)
        self.assertEqual([s["block_pairs"] for s in steps(scored)], [1, 1, 1, 3])
        self.assertTrue(all(s["sampled_failures"] == 4 for s in steps(scored)))
        self.assertEqual(run(fan(10))["status"], "open")  # Still limited to six maps.

    def test_no_false_coupling_and_no_double_count(self):
        # C M B is diagonal for the swap matrix in its eigenbasis.
        columns = [[1, 1], [1, -1]]
        inverse = [[Fraction(x, 2) for x in col] for col in columns]
        detect = lambda entries: product._coupling(entries, inverse, columns, [0, 1], Budget(), True)
        self.assertIsNone(detect([0, 1, 1, 0]))
        self.assertEqual(detect([1, 0, 0, -1])["block_pairs"], 1)
        self.assertEqual(self.checked(independent_hidden_example())["result"]["sizes"], [2, 2])
        self.assertEqual(steps(self.checked(wire([{}, {}], 2))), [])

    def test_search_caps_and_policy_scope(self):
        goal = fan(5)
        metrics = self.checked(goal)["metrics"]
        work, bits = metrics["work"], metrics["peak_bits"]
        self.assertEqual(run(goal, work=work)["status"], "verified")
        for limit in (work - 1, steps(self.checked(goal))[0]["scan_work"] // 2):
            stopped = run(goal, work=limit)
            self.assertEqual(stopped["status"], "open")
            self.assertLessEqual(stopped["metrics"]["work"], limit)
            self.assertNotIn("evidence", stopped)
        self.assertEqual(run(goal, bits=bits - 1)["status"], "open")
        self.assertEqual(run({"kind": "linear_solve", "dimension": 1,
                              "matrix": [["1"]], "rhs": ["1"]})["status"], "unsupported")
