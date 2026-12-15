"""Original-coordinate ordered and exchangeable word sums."""
from itertools import product
import unittest

from . import engine
from .check import admit, envelope
from .common import Budget, BudgetStop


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
                    dict(g, masks=[[1,0]]),dict(g, masks=[[0]]*9),dict(g, initial=[0,1])]:
            self.assertEqual(solve(bad)["status"], "unsupported")


if __name__ == "__main__":
    unittest.main()
