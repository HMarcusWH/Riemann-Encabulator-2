"""Regression controls for the finite Zeta-23 case study."""

from fractions import Fraction as Q
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import replay_zeta23 as study


class FilterCases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = study.schur_ratios()
        cls.cases = {key: study.budget(*params) for key, params in study.BUDGETS.items()}
        cls.cases.update(study.blocks(cls.rows))

    def test_pinned_inputs_and_optima(self):
        self.assertEqual(len(self.cases), 88)
        self.assertEqual(self.cases["wide"]["value"], "-15065625432481063/3732796200000000")
        self.assertEqual(self.cases["long"]["value"], "-301880603/20000000")
        self.assertEqual(sha256(b"".join(map(study.encode, self.cases.values()))).hexdigest(),
                         study.GOALS)
        for case in self.cases.values():
            model = case["problem"]
            point = list(map(Q, case["point"]))
            self.assertGreaterEqual(min(point), 0)

            def dot(coefficients):
                return sum(Q(a) * x for a, x in zip(coefficients, point, strict=True))

            self.assertEqual(list(map(dot, model["constraints"])), list(map(Q, model["rhs"])))
            self.assertEqual(dot(model["objective"]), Q(case["value"]))

    def test_all_rows_including_tail(self):
        self.assertEqual([i for i, x in enumerate(self.rows) if x == self.rows[0]],
                         [0, 2047])
        self.assertEqual(self.rows[0], max(self.rows))
        self.assertTrue(Q("22.351105") < max(self.rows) <= Q("22.351106"))
        lengths = [len(c["point"]) for key, c in self.cases.items() if key.startswith("schur/")]
        self.assertEqual(lengths, [24] * 85 + [8])

    def test_missing_or_excessive_rows_fail(self):
        for rows in (self.rows[:-1], [study.CAP + Q(1, 10**12)] + self.rows[1:]):
            with self.assertRaisesRegex(ValueError, "Schur rows"):
                list(study.blocks(rows))

    def test_only_the_expected_value_changes(self):
        for case in self.cases.values():
            altered = study.changed(case)
            self.assertEqual({key for key in case if case[key] != altered[key]}, {"value"})
            self.assertEqual(Q(case["value"]) - Q(altered["value"]), Q(1, 10**9))

    def test_wrong_rejection_or_process_crash_fails(self):
        original = study.run

        def bad_admission(*args, expected_exit=0):
            if expected_exit:
                return subprocess.CompletedProcess(args, 1, study.encode(
                    {"status": "rejected", "phase": "replay", "code": "RESOURCE_LIMIT"}))
            return original(*args)

        with tempfile.TemporaryDirectory() as temp, patch.object(study, "run", bad_admission):
            with self.assertRaisesRegex(ValueError, "wrong Node rejection"):
                study.replay(Path(temp) / "wide", self.cases["wide"], None, None)
        with self.assertRaises(RuntimeError):
            original(sys.executable, "-c", "raise SystemExit(2)", expected_exit=1)

    def test_existing_results_are_preserved(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)
            (path / "summary.json").write_bytes(b"prior")
            with self.assertRaisesRegex(ValueError, "empty output"):
                study.exercise(path, None)
            self.assertEqual((path / "summary.json").read_bytes(), b"prior")


if __name__ == "__main__":
    unittest.main()
