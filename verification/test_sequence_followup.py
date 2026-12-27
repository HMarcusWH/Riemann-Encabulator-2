"""Finite sequence follow-up controls independent of the frozen theorem score."""

from collections import Counter
from copy import deepcopy
import importlib.util
from pathlib import Path
import unittest
from unittest.mock import patch

PATH = Path(__file__).parent / "research/sequence_followup.py"
spec = importlib.util.spec_from_file_location("_followup", PATH)
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)


class SequenceFollowup(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        events = []
        load, propose = lab.load, lab.propose

        def observe(name):
            events.append(name)
            return load(name)

        def infer(train):
            events.append("fit")
            return propose(train)

        with patch.object(lab, "load", observe), patch.object(lab, "propose", infer):
            cls.report = lab.run()
        cls.events = events
        cls.rows = cls.report["rows"]

    def test_only_prefixes_enter_search(self):
        self.assertEqual(self.events, ["public"] + ["fit"]*46 + ["private", "registry"])
        self.assertEqual(self.report["scope"], "finite_holdout")
        self.assertTrue(self.report["post_reveal"])
        self.assertEqual(self.report["universal_claims"], 0)
        self.assertEqual(self.report["outcomes"], dict(matched_48=39, mismatch=6, abstained=1))
        self.assertEqual(self.report["claims"], dict(matched_80=2, mismatch=7))
        self.assertEqual(Counter(r["archived_native"] for r in self.rows),
                         dict(proved=31, supported=1, unresolved=8, falsified=6))
        self.assertEqual([r["family"] for r in self.rows if r["status"] == "abstained"], ["Noise"])
        self.assertEqual(sorted(r["model"]["k"] for r in self.rows if r["family"] == "Staircase disruption"),
                         [5, 9, 19])

    def test_identical_prefixes_keep_the_same_answer_on_delayed_controls(self):
        rows = {r["id"]: r for r in self.rows}
        grouped = {}
        for x in lab.load("public"):
            if x["kind"] == "seq":
                grouped.setdefault(tuple(x["train"]), []).append(rows[x["id"]])
        delayed = []
        for group in grouped.values():
            if any(r["family"] == "Delayed binomial" for r in group):
                self.assertEqual(len(group), 3)
                self.assertTrue(all(r["model"] == group[0]["model"] for r in group))
                self.assertEqual(Counter(r["status"] for r in group), dict(matched_48=1, mismatch=2))
                delayed.extend(r["first_failure"] for r in group if r["status"] == "mismatch")
        self.assertEqual(sorted(delayed), [32, 32, 48, 48, 71, 71])
        self.assertEqual(sorted(r["supplied_claim"]["first_failure"] for r in self.rows
                                if r.get("supplied_claim", {}).get("status") == "mismatch"),
                         [1, 5, 9, 19, 32, 48, 71])

    def test_inferred_steps_and_adversarial_tail(self):
        for base, k in ((3, 2), (4, 7), (10, 13), (2, 19), (7, 31)):
            expected = [base**n + n//k for n in range(80)]
            train = expected[:32]
            model, values = lab.propose(train)
            self.assertEqual((model["base"], model["k"], model["observed_jumps"]), (base, k, 31//k))
            self.assertEqual(lab.score(train, (model, values), expected)["status"], "matched_48")
            expected[79] += 1
            self.assertEqual(lab.score(train, (model, values), expected)["first_failure"], 79)
            mutated = deepcopy(model)
            mutated["taps"][0] += 1
            with self.assertRaises(ValueError):
                lab.check_forecast(train, mutated, values)
        self.assertIsNone(lab.staircase([2**n for n in range(32)]))
        self.assertIsNone(lab.staircase([2**n + (n == 5) for n in range(32)]))

    def test_corrupted_forecasts_fail_independent_replay(self):
        for name, reference in lab.templates():
            train = reference[:32]
            model, forecast = lab.propose(train)
            self.assertEqual(model["method"], name)
            lab.check_forecast(train, model, forecast)
            forecast[-1] += 1
            with self.subTest(method=name), self.assertRaises(ValueError):
                lab.score(train, (model, forecast), forecast)
        for train in ([2**n for n in range(32)], [1]*32):
            model, forecast = lab.propose(train)
            forecast[40] += 1
            with self.assertRaises(ValueError):
                lab.check_forecast(train, model, forecast)

    def test_bad_inputs_or_changed_archive_fail_closed(self):
        for invalid in ([0]*31, [0]*33, [0]*31+[True], [2**801]*32):
            with self.assertRaises(ValueError):
                lab.propose(invalid)
        with patch.object(Path, "read_bytes", return_value=b"[]"), self.assertRaises(ValueError):
            lab.load("public")
        with self.assertRaises(ValueError):
            lab.score([1]*32, (None, None), [0]*80)


if __name__ == "__main__":
    unittest.main()
