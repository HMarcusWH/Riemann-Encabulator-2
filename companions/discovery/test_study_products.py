"""Controls for the isolated repeated-word product experiment."""
import json
from itertools import product
import unittest

from campaign_cases import BITS, generate, wire
from strategy.common import Budget, BudgetStop
import study_products as study


def meter(work=study.MAX_WORK):
    return Budget(work, BITS)


class ProductStudy(unittest.TestCase):
    def setUp(self):
        self.goal, _ = generate((0, 2, True, 4, 32, "original"), 4, variant=1)
        self.data = study.build(self.goal, meter())

    def test_exact_row_and_logarithmic_product_count(self):
        for n in (4, 6):
            goal, _ = generate((0, 2, True, 4, 32, "original"), n, variant=1)
            for repeats in (1, 4, 16, 32):
                problem = dict(goal, word=goal["word"] * repeats)
                data = study.build(problem, meter())
                products = 3 + repeats.bit_length() - 1
                self.assertEqual(len(json.loads(data)["nodes"]), products + 2)
                check, direct = meter(), meter()
                self.assertEqual(study.replay(problem, data, check), study.direct(problem, direct))
                self.assertEqual(check.work, 2 * n**2 * (products * n + 1))
                self.assertEqual(direct.work, 2 * n**2 * len(problem["word"]))

    def test_wrong_order_even_when_the_operators_are_equal(self):
        goal = dict(self.goal, operators=[self.goal["operators"][0]] * 2)
        graph = json.loads(study.build(goal, meter()))
        root = graph["nodes"][-1]
        root[2], root[3] = root[3], root[2]
        with self.assertRaisesRegex(ValueError, "ordered interval"):
            study.replay(goal, wire(graph), meter())

    def test_shifted_five_symbol_motif_and_amortized_cost(self):
        word = [1] + [0, 1, 0, 0, 1] * 25 + [1, 0]
        plan = study.plan(word, 6, 1)
        self.assertEqual((plan["balanced_products"], plan["motif_products"]), (28, 11))
        self.assertEqual(plan["prefer"], "direct")
        self.assertEqual(study.plan(word, 6, 4)["prefer"], "motif")
        self.assertEqual(study.plan(word, 4, 1)["prefer"], "motif")
        goal = dict(self.goal, word=word)
        construction, replay = meter(), meter()
        data = study.build(goal, construction, motifs=True)
        self.assertEqual(study.replay(goal, data, replay), study.direct(goal, meter()))
        self.assertEqual((construction.work, replay.work), (1408, 1440))
        self.assertEqual(study.build(goal, meter(construction.work), motifs=True), data)
        with self.assertRaises(BudgetStop):
            study.build(goal, meter(construction.work - 1), motifs=True)
        with self.assertRaises(ValueError):
            study.plan(word + [1], 6, 1)
        for uses in (0, True, 5):
            with self.assertRaises(ValueError):
                study.plan(word, 6, uses)

    def test_motif_order_matters_for_noncommuting_operators(self):
        goal = dict(self.goal, word=[1] + [0, 1, 0, 0, 1] * 25 + [1, 0])
        self.assertNotEqual(study.direct(dict(goal, word=[0, 1]), meter()),
                            study.direct(dict(goal, word=[1, 0]), meter()))
        graph = json.loads(study.build(goal, meter(), motifs=True))
        pair = graph["nodes"][2]
        self.assertEqual(pair[:2], [0, 2])
        pair[2], pair[3] = pair[3], pair[2]
        with self.assertRaisesRegex(ValueError, "wrong product"):
            study.replay(goal, wire(graph), meter())

    def test_overlap_ties_and_small_binary_words(self):
        # Adjacent identical-symbol pairs overlap. A left-to-right pass may
        # merge positions (0,1) and (2,3) but must leave position 4 in order.
        for length in range(1, 7):
            for word in product((0, 1), repeat=length):
                problem = dict(self.goal, word=list(word))
                plan = study.plan(problem["word"], 4, 1)
                data = study.build(problem, meter(), motifs=True)
                nodes = len(json.loads(data)["nodes"])
                self.assertEqual(nodes - len(set(word)),
                                 min(plan["balanced_products"], plan["motif_products"]))
                self.assertEqual(study.replay(problem, data, meter()), study.direct(problem, meter()))
                if plan["proposal"] == "balanced":
                    self.assertEqual(data, study.build(problem, meter()))

    def test_tamper_stale_unused_and_invalid_references(self):
        with self.assertRaisesRegex(ValueError, "stale"):
            study.replay(dict(self.goal, rhs=["0"] * 3), self.data, meter())
        for ref in (True, -1, 2):
            graph = json.loads(self.data)
            graph["nodes"][2][2] = ref
            with self.assertRaisesRegex(ValueError, "predecessor"):
                study.replay(self.goal, wire(graph), meter())
        graph = json.loads(self.data)
        graph["nodes"][2][4][0][0] = "0"
        with self.assertRaisesRegex(ValueError, "wrong product"):
            study.replay(self.goal, wire(graph), meter())
        graph = json.loads(self.data)
        graph["nodes"].append(graph["nodes"][-1])
        with self.assertRaisesRegex(ValueError, "unused"):
            study.replay(self.goal, wire(graph), meter())
        graph["nodes"] = graph["nodes"][:3]
        with self.assertRaisesRegex(ValueError, "root word"):
            study.replay(self.goal, wire(graph), meter())

    def test_byte_node_width_and_exact_work_caps(self):
        graph = json.loads(self.data)
        graph["nodes"] = [[0, 1]] * (study.MAX_NODES + 1)
        for data in (wire(graph), b" " * (study.MAX_BYTES + 1), self.data + b"\n"):
            with self.assertRaises(ValueError):
                study.replay(self.goal, data, meter())
        with self.assertRaises(BudgetStop):
            study.replay(self.goal, self.data, Budget(study.MAX_WORK, 4))
        for fn, args in ((study.build, ()), (study.direct, ()), (study.replay, (self.data,))):
            used = meter()
            expected = fn(self.goal, *args, used)
            self.assertEqual(fn(self.goal, *args, meter(used.work)), expected)
            with self.assertRaises(BudgetStop):
                fn(self.goal, *args, meter(used.work - 1))


if __name__ == "__main__":
    unittest.main()
