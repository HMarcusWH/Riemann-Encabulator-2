"""Recompute the alpha.9 comparison and verify its version and evidence boundaries."""
import json
from pathlib import Path
import subprocess
import sys
import unittest

PANEL = Path(__file__).resolve().parent / "measurements" / "alpha9"


def read(name):
    return json.loads((PANEL / "samples" / (name + ".json")).read_bytes())


class Alpha9Replay(unittest.TestCase):
    def test_tables_recompute(self):
        generated = subprocess.check_output(
            [sys.executable, "-IB", "-X", "utf8", PANEL / "report.py"], encoding="utf-8"
        )
        self.assertEqual(generated, (PANEL / "RESULTS.md").read_text(encoding="utf-8"))

    def test_versions_and_controls(self):
        identity, archive = read("identity"), read("archive")
        self.assertEqual(archive["version"], identity["rust"])
        self.assertEqual(archive["commit"], identity["revision"])
        self.assertEqual(archive["tree"], identity["tree"])
        self.assertEqual(len(archive["order"]), 12)
        self.assertIs(archive["publicationAuthorized"], False)
        self.assertEqual(identity["mcp"], "0.7.0")
        for study in ("banks", "dense", "wide", "implicit"):
            self.assertEqual(identity[study]["commit"], identity["revision"])
        self.assertEqual(len(read("studies")["implicit"]), 40)
        self.assertFalse(any(int(r["both"]) for r in read("studies")["implicit"]))
        stages = read("integration")
        self.assertEqual([len(x["cases"]) for x in stages], [11, 24, 1, 5])
        for stage in stages:
            self.assertEqual(stage["candidate"], identity["revision"])
            self.assertTrue(all(c["status"] == "passed" for c in stage["cases"]))

    def test_discovery_and_filter_denominators(self):
        for split, goals in (("sentinel", 12), ("development", 1152), ("heldout", 3456)):
            campaign = read("campaign-" + split)
            first, replay = campaign[split], campaign[split + "-replay"]
            for record in (first, replay):
                self.assertTrue(record["complete"])
                self.assertEqual(record["failed"], 0)
                self.assertEqual(record["checked"], goals * 12)
            self.assertEqual(first["goals"], replay["goals"])
            self.assertEqual(first["receipts"], replay["receipts"])
            self.assertEqual(first["totals"], replay["totals"])
            for cap in (600, 100000):
                auto = read("discovery")["span"][f"{split}/{cap}"]["totals"]["quotient-auto"]
                self.assertEqual(auto["verified"], first["totals"][f"quotient-auto/{cap}"])
        arms = read("strategy")["ablation"]["heldout"]["counts"]
        self.assertEqual([arms[k]["ordered"] for k in ("base", "free", "auto")], [1233, 1284, 1554])
        self.assertEqual(len(read("filter-consumers")), 63)
        self.assertEqual(read("discovery")["separation"]["excludedPortableEquality"], 23)
        delivery = read("delivery")
        self.assertEqual((delivery["cases"], delivery["established"], delivery["corruptionsRejected"]),
                         (9, 27, 54))


if __name__ == "__main__":
    unittest.main()
