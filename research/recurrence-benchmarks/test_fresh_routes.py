"""Run as a standalone file with SymPy and ACC_BIN set to the locked worker."""

from collections import Counter
from copy import deepcopy
import importlib.util
from pathlib import Path
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location("_fresh", Path(__file__).with_name("fresh_routes.py"))
fresh = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fresh)


class NewFamilies(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.banks, cls.controls = fresh.archives()
        cls.panels = list(fresh.fresh(fresh.SEED))

    def test_inventory_and_no_overlap(self):
        self.assertEqual(list(map(fresh.digest, self.panels)), fresh.FRESH_PINS)
        self.assertEqual(fresh.check_fresh(self.banks, self.panels), dict(distinct_laws=400, laws_seen_before=0))
        duplicate = deepcopy(self.panels)
        duplicate[0][0][0]["train"] = self.banks[0][0][0]["train"]
        with self.assertRaises(ValueError):
            fresh.check_fresh(self.banks, duplicate)

    def test_independent_minimum_laws_and_mutations(self):
        counts = Counter()
        for panel in self.panels:
            for batch in panel:
                for model in batch:
                    counts[model["family"], len(model["x"])] += 1
                    result, _ = fresh.judge(model, dict(v=model["reference"]))
                    self.assertTrue(result["ok"], model["id"])
                    fresh.reject_mutations(model, result["proof"])
        self.assertEqual(len(counts), 20)
        self.assertEqual(set(counts.values()), {20})

    def test_all_arms_receive_only_prefixes_and_keep_state(self):
        state = self.controls["methods"][-1]
        # Strip all labels, matrices, IDs and references from the input.
        cases = [dict(train=m["train"]) for m in self.panels[0][0][:4]]
        with patch.object(fresh, "propose", return_value={"v": []}) as infer:
            outputs, _ = fresh.batch_predictions(cases, state, None, 2)
        self.assertEqual(infer.call_count, 4*len(cases))
        self.assertEqual(list(outputs), list(fresh.ARMS[2:] + fresh.ARMS[:2]))
        for call in infer.call_args_list:
            self.assertEqual(len(call.args[1]), 32)
            self.assertIs(call.args[2], state)

    def test_qualified_fallback_on_both_panels(self):
        state = self.controls["methods"][-1]
        worker = fresh.Native()
        try:
            for panel in self.panels:
                # Include one degree-eight and one degree-sixteen target per family.
                selected = {}
                for batch in panel:
                    for m in batch:
                        if len(m["x"]) in (8, 16):
                            selected.setdefault((m["family"], len(m["x"])), m)
                models = list(selected.values())
                results, _ = fresh.batch_predictions(models, state, worker, 0)
                fallback = []
                for i, m in enumerate(models):
                    for arm in ("wide", "BM", "screen_then_full"):
                        self.assertEqual(results[arm][i]["v"], m["reference"])
                    miss = not results["screen_only"][i]["v"]
                    self.assertEqual(results["screen_then_full"][i]["fallback_used"], miss)
                    fallback.append(miss)
                self.assertEqual(set(fallback), {False, True})
        finally:
            worker.close()
            worker.p.stdout.close()


if __name__ == "__main__":
    unittest.main()
