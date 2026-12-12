"""Small diagnostic controls. Never run the full v3 sweep in ordinary tests."""
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from campaign_cases import ORDERS, WIDTHS, digest, generate
import study_ablation as study


DIRECT = (9, 3, False, 12, 32, "reversed")
QUOTIENT = (9, 2, False, 24, 32, "original")


class AblationTests(unittest.TestCase):
    def test_two_different_sources_of_new_completions(self):
        for key, scores, work, route in [
                (DIRECT, (0, 1, 1), (615, 597), "direct"),
                (QUOTIENT, (0, 0, 1), (725, 717), "quotient")]:
            row, commitment, timings = study.compare_case("heldout", key)
            goal, oracle = generate(key)
            self.assertEqual(row["goal"], digest(goal))
            self.assertEqual(commitment, digest((goal, oracle)))
            self.assertEqual(tuple(row[a] for a in study.ARMS), scores)
            self.assertEqual((row["base_work"], row["free_work"]), work)
            self.assertEqual(row["auto_route"], route)
            self.assertEqual(len(timings), 5)
            self.assertTrue(timings["base_control"].verified and timings["free_control"].verified)

    def test_aggregate_requires_the_complete_grid_and_separates_orders(self):
        rows = [dict(partition="test", block=0, rank=3, lift="sparse", length=12,
                     width=w, order=o, base=int(o == "original"), free=1, auto=1,
                     auto_route="direct", base_work=615, free_work=597, auto_work_at_600=597)
                for w in WIDTHS for o in ORDERS]
        report = study.summarize(rows)
        self.assertEqual((report["ordered_goals"], report["before_order"],
                          report["before_order_and_width"]), (9, 3, 1))
        self.assertEqual(report["paired"]["base_to_free"]["net"], 6)
        self.assertIsNone(report["paired"]["base_to_free"]["paired_bootstrap_95_points"])
        for arm in study.ARMS:
            self.assertEqual(report["counts"][arm]["some_order"], 3)
        self.assertEqual(report["counts"]["base"]["all_orders"], 0)
        self.assertEqual(report["counts"]["free"]["all_orders"], 3)
        self.assertEqual(report["width_triplets_with_unchanged_work_and_outcomes"], 3)
        for malformed in (rows[:-1], [*rows[:-1], rows[0]], [*rows, dict(rows[0], partition="other")]):
            with self.assertRaises(ValueError):
                study.summarize(malformed)

    def test_stop_with_evidence_and_unchecked_auxiliary_are_rejected(self):
        for key, arm, tamper, message in [
                (DIRECT, "base", {"evidence": {}}, "unexpected stop"),
                (QUOTIENT, "auto", {"auxiliary": None}, "malformed quotient")]:
            problem, expected = generate(key)
            mode, policy = study.ARMS[arm]
            report = study.engine.solve(problem, mode, study.LOW, study.BITS, policy=policy)
            with patch.object(study.engine, "solve", return_value={**report, **tamper}):
                with self.assertRaisesRegex(ValueError, message):
                    study.measure(problem, expected, arm, study.LOW)

    def test_replay_does_not_trust_a_solver_result(self):
        problem, expected = generate(QUOTIENT)
        with self.assertRaisesRegex(ValueError, "oracle"):
            study.measure(problem, str(int(expected) + 1), "auto", study.LOW)

    def test_smoke_is_separate_and_never_overwrites(self):
        with TemporaryDirectory() as temp:
            path = Path(temp) / "trial"
            report = study.run(path, smoke=True)
            data = (path / "ablation.csv").read_bytes()
            self.assertEqual(report["csv_sha256"], sha256(data).hexdigest())
            self.assertTrue(report["smoke_only"])
            self.assertNotIn("heldout", report)
            self.assertEqual(report["smoke"]["ordered_goals"], 9)
            self.assertEqual(json.loads((path / "timings.json").read_bytes())["smoke"]["base"]["attempts"], 9)
            self.assertEqual(json.loads((path / "results.json").read_bytes())["csv_sha256"], report["csv_sha256"])
            with self.assertRaises(FileExistsError):
                study.run(path, smoke=True)
            self.assertEqual((path / "ablation.csv").read_bytes(), data)

    def test_commitment_drift_prevents_a_report(self):
        with TemporaryDirectory() as temp, patch.object(study, "groups", return_value=[DIRECT]):
            path = Path(temp) / "trial"
            with self.assertRaisesRegex(ValueError, "generator or oracle drift"):
                study.run(path)
            self.assertFalse((path / "results.json").exists())


if __name__ == "__main__":
    unittest.main()
