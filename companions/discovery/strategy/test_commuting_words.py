"""Ordered, exchangeable and slot-separable sums on the original vector."""
from copy import deepcopy
from fractions import Fraction
from itertools import product
from math import prod
from pathlib import Path
import unittest

from . import engine
from .check import admit, envelope
from .common import Budget, BudgetStop, read


def example():
    return {"kind": "orderedWordSumV1", "dimension": 2,
            "operators": [[["1","1"],["0","1"]], [["2","1"],["0","2"]]],
            "initial": ["0","1"], "masks": [[0, 1] for _ in range(8)]}


def solve(g, mode="auto", cap=2000000, **kwargs):
    return engine.solve(g, mode, cap, 12288, **kwargs)


class WordTests(unittest.TestCase):
    def test_count_classes(self):
        from .commuting_words import classes
        self.assertEqual(len(list(classes(8, 2))), 9)
        self.assertEqual(sum(m for _, m in classes(8, 2)), 256)
        for g in [example(), dict(example(), weights=[str(sum(w)) for w in product(range(2), repeat=8)])]:
            a, b = solve(g), solve(g, "direct")
            self.assertEqual(a["result"], b["result"])
            self.assertEqual(a["evidence"]["proof"]["rule"], "grouped_words")
            self.assertLess(a["metrics"]["search_work"], b["metrics"]["search_work"])
            for report in [a, b]:
                cost = report["metrics"]["fresh_admission_work"]
                self.assertEqual(admit(g, report["evidence"], Budget(cost))["result"], report["result"])
                with self.assertRaises(BudgetStop):
                    admit(g, report["evidence"], Budget(cost-1))
        self.assertEqual(solve(example())["result"]["value"], ["34992", "6561"])

    def test_masks_weights_and_commutation(self):
        g = example()
        for bad in [dict(g, masks=[[0]]+g["masks"][1:]), dict(g, weights=["1","2"]+["1"]*254),
                    dict(g, operators=[g["operators"][0], [["1","0"],["1","1"]]])]:
            original = solve(bad, "direct")
            a = solve(bad)
            self.assertEqual(a["result"], original["result"])
            self.assertEqual(a["evidence"]["proof"]["rule"], "ordered_words")
            self.assertEqual(solve(bad, "structured")["status"], "open")
            self.assertEqual(solve(bad, max_attempts=1)["status"], "verified")
            fake = envelope(bad, {"rule":"grouped_words", "certificate":{"value": a["result"]["value"]}})
            with self.assertRaises(ValueError):
                admit(bad, fake)

    def test_order_and_binding(self):
        g = dict(example(), operators=[[["1","1"],["0","1"]],[["1","0"],["1","1"]]],
                 masks=[[0], [1]])
        run = solve(g)
        self.assertEqual(run["result"]["value"], ["1", "2"])
        changed = dict(g, masks=[[1],[0]])
        self.assertEqual(solve(changed)["result"]["value"], ["1","1"])
        with self.assertRaises(ValueError):
            admit(changed, run["evidence"])
        for bad in [dict(g, masks=[[0,0]]),dict(g, masks=[[True]]),dict(g, weights=[]),
                    dict(g, masks=[[1,0]]),dict(g, masks=[[0]]*11),dict(g, initial=[0,1])]:
            self.assertEqual(solve(bad)["status"], "unsupported")


def million_words():
    # Multiplication by a + bi on Q[i]. The initial mask differs from every later one.
    return read(Path(__file__).resolve().parents[3] / "qa/integration/strategies/million.json")


class SlotTests(unittest.TestCase):
    def test_one_million_in_one_proof(self):
        g = million_words()
        self.assertEqual(prod(map(len, g["masks"])), 2**20)
        run = solve(g, cap=2000, policy="research", max_attempts=1)
        self.assertEqual(run["status"], "verified")
        proof = run["evidence"]["proof"]
        self.assertEqual(proof["rule"], "slot_sum_words")
        self.assertEqual(len(proof["certificate"]["prefixes"]), 9)
        # Independently summed from 16 prefix partitions of 65,536 words each.
        self.assertEqual(run["result"]["value"],
                         ["1698126615439951/24690355200", "7824451723416283/74071065600"])
        self.assertEqual(admit(g, run["evidence"])["result"], run["result"])
        self.assertEqual(solve(g, "compose")["result"], run["result"])
        # A distinct mask layout reaches the same word limit within the old slot count.
        seven = dict(g, masks=[[0, 1, 2, 3]] + [list(range(8)) for _ in range(6)])
        self.assertEqual(solve(seven, cap=2000)["evidence"]["proof"]["rule"], "slot_sum_words")
        for too_large in (g["masks"] + [[0]], [[0, 1, 2, 3, 4]] + seven["masks"][1:]):
            self.assertEqual(solve(dict(g, masks=too_large))["status"], "unsupported")

    def test_boundaries_and_retention(self):
        from .research_budget import knowledge
        g = million_words()
        run = solve(g, policy="research")
        evidence = run["evidence"]
        known = knowledge(g, evidence, "research")
        warm = solve(g, policy="research", knowledge=known)
        self.assertEqual(warm["trace"][-1]["route"], "research_replay")
        replay_cost = run["metrics"]["fresh_admission_work"]
        self.assertEqual(warm["metrics"]["fresh_admission_work"], replay_cost)
        self.assertEqual(admit(g, evidence, Budget(replay_cost))["status"], "accepted")
        with self.assertRaises(BudgetStop):
            admit(g, evidence, Budget(replay_cost-1))
        for row, record in ((run, None), (warm, known)):
            total = row["metrics"]["aggregate_work"]
            ok = solve(g, policy="research", knowledge=record, max_total_work=total)
            self.assertEqual(ok["status"], "verified")
            short = solve(g, policy="research", knowledge=record, max_total_work=total-1)
            self.assertEqual(short["status"], "open")
            self.assertNotIn("evidence", short)
            self.assertLess(short["metrics"]["aggregate_work"], total)
        self.assertEqual(engine.solve(g, "auto", 2000, 16)["status"], "open")
        with self.assertRaises(BudgetStop):
            admit(g, evidence, Budget(2000, 16))

    def test_noncommuting_separable_weights(self):
        g = dict(example(), operators=[[["1", "1"], ["0", "1"]], [["1", "0"], ["1", "1"]],
                                      [["0", "-1"], ["1", "0"]]],
                 masks=[[1, 2], [0, 2], [1]], slotWeights=[["-2", "3/5"], ["3", "7"], ["-1/2"]])
        flat = g.copy()
        factors = flat.pop("slotWeights")
        flat["weights"] = [str(prod(map(Fraction, w))) for w in product(*factors)]
        answer = solve(g)
        self.assertEqual(answer["result"]["value"], ["-31/10", "2"])
        self.assertEqual(answer["result"], solve(flat, "direct")["result"])
        self.assertEqual(answer["evidence"]["proof"]["rule"], "slot_sum_words")
        reverse = dict(g, masks=g["masks"][::-1], slotWeights=factors[::-1])
        self.assertEqual(solve(reverse)["result"]["value"], ["-31/10", "1/5"])
        zero = dict(g, slotWeights=[factors[0], ["0", "0"], factors[2]])
        self.assertEqual(solve(zero)["result"]["value"], ["0", "0"])
        with self.assertRaises(ValueError):
            admit(reverse, answer["evidence"])
        # Even with a new subject binding, the checker must recompute from the changed factors.
        changed = dict(g, slotWeights=[["1", "3/5"], *factors[1:]])
        with self.assertRaises(ValueError):
            admit(changed, envelope(changed, answer["evidence"]["proof"]))
        no_weights = dict(g)
        del no_weights["slotWeights"]
        alternate = solve(no_weights, "compose")
        self.assertEqual(alternate["evidence"]["proof"]["rule"], "slot_sum_words")
        self.assertEqual(alternate["result"], solve(no_weights, "direct")["result"])
        self.assertEqual(solve(no_weights)["evidence"]["proof"]["rule"], "ordered_words")

    def test_prefix_coverage_and_original_binding(self):
        g = million_words()
        original = solve(g)["evidence"]
        cert = original["proof"]["certificate"]
        prefixes = cert["prefixes"]
        for corrupt in (None, prefixes[1:], prefixes + [cert["value"]], prefixes[::-1],
                        [["0", "0"]] + prefixes[1:], [[1, 2]] + prefixes[1:]):
            bad = deepcopy(original)
            bad["proof"]["certificate"]["prefixes"] = corrupt
            with self.assertRaises(ValueError):
                admit(g, bad)
        for update in ({"value": ["0", "0"]}, {"extra": True}):
            bad = deepcopy(original)
            bad["proof"]["certificate"].update(update)
            with self.assertRaises(ValueError):
                admit(g, bad)
        single = dict(example(), masks=[[1]])
        cert = solve(single, "compose")["evidence"]["proof"]["certificate"]
        self.assertEqual(cert, {"value": ["1", "2"], "prefixes": []})

    def test_weights_and_legacy_rule_isolation(self):
        from .commuting_words import propose
        g = dict(example(), masks=[[0, 1]])
        factorized = dict(g, slotWeights=[["1", "1"]])
        for bad in (None, [], [["1"]], [["1", "2", "3"]], [["1", 2]], [["1", "2/2"]]):
            self.assertEqual(solve(dict(g, slotWeights=bad))["status"], "unsupported")
        self.assertEqual(solve(dict(factorized, weights=["1", "1"]))["status"], "unsupported")
        flat = dict(g, weights=["1", "1"])
        self.assertEqual(solve(flat, "compose")["evidence"]["proof"]["rule"], "grouped_words")
        with self.assertRaisesRegex(ValueError, "flat word weights"):
            admit(flat, envelope(flat, solve(factorized)["evidence"]["proof"]))
        self.assertEqual(solve(dict(flat, masks=[[0]]*9, weights=["1"]))["status"], "unsupported")
        for expanded in (factorized, million_words(), dict(g, masks=[[0]]*9)):
            self.assertEqual(solve(expanded, "direct")["status"], "open")
            value = solve(expanded)["result"]["value"]
            for rule in ("ordered_words", "grouped_words"):
                with self.assertRaisesRegex(ValueError, "outside ordered enumeration profile"):
                    propose(expanded, Budget(100), grouped=rule == "grouped_words")
                forged = envelope(expanded, {"rule": rule, "certificate": {"value": value}})
                with self.assertRaisesRegex(ValueError, "outside ordered enumeration profile"):
                    admit(expanded, forged, Budget(100))


if __name__ == "__main__":
    unittest.main()
