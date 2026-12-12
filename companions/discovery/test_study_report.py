"""Accounting, pairing and adverse controls for the v3 reviewer report."""
import csv
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from campaign_archive import read, store
from campaign_cases import groups, wire
import campaign_v3
from study_report import Sample, compare, paired_interval, study, throughput


class StudyReport(unittest.TestCase):
    def test_paired_blocks_include_opens_and_keep_the_same_matched_subset(self):
        keys = [(block, rank, False, 4, 32, "original")
                for block in (1, 2) for rank in (2, 3)]
        left = [Sample(ok, 100, 100, 100) for ok in (True, False, True, True)]
        right = [Sample(ok, 106, 50, 105) for ok in (True, True, False, True)]
        result = compare(keys, left, right, 600)
        self.assertEqual((result["gained"], result["lost"], result["gain_pp"]), (1, 1, 0))
        self.assertEqual(result["ci95_pp"], [-50, 50])
        self.assertEqual(result["families"]["rank 2, sparse, length 4"]["lost"], 1)
        self.assertEqual(result["families"]["rank 3, sparse, length 4"]["gained"], 1)
        self.assertEqual(result["matched"]["before"]["verified"], 2)
        self.assertEqual(result["matched"]["throughput_ratio"], 2)
        self.assertAlmostEqual(result["all_attempts"]["throughput_ratio"], 2)
        self.assertTrue(result["all_attempts"]["review_p95"])
        self.assertFalse(result["all_attempts"]["review_rss"])
        self.assertIsNone(paired_interval({2: (1, 3)}))
        self.assertEqual(paired_interval({1: (1, 2), 2: (1, 2)}), [50, 50])
        self.assertIsNone(compare(keys, left, right, 100000)["ci95_pp"])

    def test_unavailable_measurements_are_not_reported_as_improvements(self):
        a = Sample(False, 100, 100, 0)
        b = Sample(True, 80, 80, 100)
        result = compare([(1, 2, True, 4, 32, "original")], [a], [b], 600)
        self.assertIsNone(result["all_attempts"]["review_rss"])
        self.assertIsNone(result["all_attempts"]["throughput_ratio"])
        self.assertIsNone(result["matched"]["throughput_ratio"])
        self.assertIsNone(throughput([])["p95_wall_ns"])

    @patch("study_report.revision", return_value={"sha": "test", "tree": "test"})
    @patch("campaign_v3.revision", return_value={"sha": "test", "tree": "test"})
    @patch("study_report.groups", return_value=groups("sentinel")[:2])
    @patch("campaign_v3.groups", return_value=groups("sentinel")[:2])
    def test_verified_inventory_and_digests(self, *_):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            base = root / "sentinel"
            campaign_v3.run(root, "sentinel", "run", quiet=True)
            with self.assertRaises(ValueError):
                study(root, "sentinel")
            verified = campaign_v3.run(root, "sentinel", "replay", quiet=True)
            receipt = base / "verified.json"
            for change in ({"complete": False}, {"mode": "run"}, {"receipts": "bad"},
                           {"verified": 1}, {"goals": "bad"}, {"totals": {}}):
                receipt.write_bytes(wire(dict(verified, **change)))
                with self.assertRaises(ValueError, msg=change):
                    study(root, "sentinel")
            receipt.write_bytes(wire(verified))
            manifest = base / "manifest.json"
            plan = read(manifest)
            manifest.write_bytes(wire(dict(plan, split="heldout")))
            with self.assertRaisesRegex(ValueError, "foreign plan"):
                study(root, "sentinel")
            manifest.write_bytes(wire(plan))
            path = next((base / "groups").iterdir())
            backup = path.read_bytes()
            path.unlink()
            with self.assertRaisesRegex(ValueError, "group inventory"):
                study(root, "sentinel")
            path.write_bytes(backup)
            payload = read(path, True)["payload"]
            payload["samples"][0]["intervals"][0]["wall_ns"] = -1
            store(path, payload["body"], payload["samples"], payload["origin"])
            with self.assertRaisesRegex(ValueError, "stage timing"):
                study(root, "sentinel")
            self.assertFalse((base / "attempts.csv").exists())
            path.write_bytes(backup)
            report = study(root, "sentinel")
            self.assertEqual(read(base / "study.json"), report)
            self.assertEqual(report["overall"]["verified"], verified["verified"])
            self.assertEqual(report["overall"]["open"], sum(verified["open"].values()))
            self.assertIn(verified["receipts"], (base / "study.md").read_text(encoding="utf-8"))
            with (base / "attempts.csv").open(newline="", encoding="utf-8") as source:
                rows = list(csv.DictReader(source))
            self.assertEqual(len({r["attempt"] for r in rows}), 24)
            self.assertEqual(sum(int(r["cpu_ns"]) for r in rows), report["overall"]["cpu_ns"])
            for totals in report["lanes"].values():
                charged = sum(v["operations"] for k, v in totals["stages"].items() if k.startswith("search/"))
                self.assertEqual(charged, totals["search_work"])


if __name__ == "__main__":
    unittest.main()
