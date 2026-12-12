"""Recompute the recorded summaries and independently check the README example."""

from fractions import Fraction
import json
from pathlib import Path
from statistics import median
import subprocess
import sys
import tempfile
import unittest

from benchmark_reference import expected
from compare_core import GRAM_COUNTS, summarize
from compare_optional_profiles import ALTERNATIVES, COMMON, EXTRA
from run_p24_capacity import OPERATIONS

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "verification/measurements/alpha2"


class MeasurementTests(unittest.TestCase):
    def test_paired_estimator(self):
        # The median ratio is 2. A ratio of medians would incorrectly give 1.
        pairs = [{"base": {"x": [x]}, "candidate": {"x": [y]}}
                 for x, y in ((1, 2), (10, 20), (100, 10))]
        self.assertEqual(summarize(pairs, {"x": 2})["x"], {
            "base_ns": 5, "candidate_ns": 5,
            "paired_change_pct": 100, "candidate_faster_pairs": 1,
        })

    def test_rust_samples(self):
        ordinary = expected()
        core = {**dict.fromkeys(ordinary, 1000), **dict.fromkeys(OPERATIONS, 1), **GRAM_COUNTS}
        for filename, counts, extras in (("core", core, {}), ("profiles", COMMON, EXTRA)):
            with self.subTest(filename=filename):
                data = json.loads((DATA / (filename + ".json")).read_bytes())
                self.assertEqual(data["commits"], {
                    "base": "488b503371d1d573824d6c4b9493afd468dec7fa",
                    "candidate": "e4eb516643ceeae2cd2cce9cced053bfd22baafe",
                })
                self.assertEqual(data["calls_per_sample"], {**counts, **extras})
                self.assertEqual(data["first_in_pair"], ["base", "candidate"] * 8)
                pairs = data["rounds_ns"]
                self.assertEqual(len(pairs), 16)
                for pair in pairs:
                    self.assertEqual(set(pair), {"base", "candidate"})
                    for label, rows in pair.items():
                        self.assertEqual(set(rows), set(counts) | (set(extras) if label == "candidate" else set()))
                        for name, times in rows.items():
                            batches = 5 if name in OPERATIONS else 3 if name in ordinary else 1
                            self.assertEqual(len(times), batches)
                            self.assertTrue(all(type(t) is int and t > 0 for t in times))
                self.assertEqual(summarize(pairs, counts), data["summary"])
                if extras:
                    self.assertEqual(data["candidate_only_controls"], ALTERNATIVES)
                    controls = [{"base": {alt: pair["candidate"][control] for alt, control in ALTERNATIVES.items()},
                                 "candidate": pair["candidate"]} for pair in pairs]
                    self.assertEqual(summarize(controls, extras), data["candidate_only_summary"])

    def test_node_samples(self):
        rows = json.loads((DATA / "node.json").read_bytes())["results"]
        self.assertEqual(len(rows), 12)
        sizes = {}
        for row in rows:
            key = row["fixture"]
            self.assertEqual(sizes.setdefault(key, row["bytes"]), row["bytes"])
            versions = {"current"} if key == "spectral-complement-budget" else {"baseline", "current"}
            self.assertEqual(set(row["samplesMs"]), versions)
            self.assertEqual(set(row["medianMs"]), versions)
            for label, times in row["samplesMs"].items():
                self.assertEqual(len(times), 9)
                self.assertTrue(all(t > 0 for t in times))
                self.assertEqual(median(times), row["medianMs"][label])
        self.assertEqual(len(sizes), 6)
        self.assertEqual({(r["fixture"], r["stage"]) for r in rows},
                         {(name, stage) for name in sizes for stage in ("plan", "verify")})

    def test_campaign_accounting(self):
        data = json.loads((DATA / "campaign.json").read_bytes())
        total, verified = 0, 0
        for split in ("development", "heldout"):
            part = data[split]
            replay = part["independent_replay"]
            lanes = part["lanes"]
            self.assertEqual(replay["failed"], 0)
            self.assertEqual(replay["checked"], 12 * part["groups"])
            self.assertEqual(replay["verified"], sum(row["verified"] for row in lanes.values()))
            self.assertEqual(replay["checked"], replay["verified"] + sum(replay["open"].values()))
            for name, row in lanes.items():
                self.assertEqual(row["open"] + row["verified"], part["groups"])
                if name.endswith("/100000"):
                    self.assertEqual(row["open"], 0)
                self.assertAlmostEqual(row["verified"] * 3.6e12 / row["cpu_ns"], row["verified_per_cpu_hour"])
            total += replay["checked"]
            verified += replay["verified"]
        self.assertEqual((total, verified), (55296, 38451))
        costs = data["heldout"]["qualified_vs_quotient_auto_at_600"]
        self.assertEqual(sum(r["n"] for r in costs.values()), data["heldout"]["groups"])
        for name, field in (("qualified", "cpu_base_ns"), ("quotient-auto", "cpu_auto_ns")):
            row = data["heldout"]["lanes"][name + "/600"]
            self.assertEqual(sum(r[field] for r in costs.values()), row["cpu_ns"])
        gains = costs["open->verified"]
        arms = data["ablation"]["heldout"]
        self.assertEqual(arms["free"]["ordered"] - arms["base"]["ordered"], gains["direct"])
        self.assertEqual(arms["auto"]["ordered"] - arms["free"]["ordered"], gains["quotient"])
        self.assertEqual(gains["direct"] + gains["quotient"], gains["n"])

    def test_forced_value(self):
        d = ROOT / "companions/discovery"
        goal = d / "examples/observable-word.json"
        data = json.loads(goal.read_bytes())
        row = list(map(int, data["target"]))
        for index in data["word"]:
            matrix = data["operators"][index]
            row = [sum(a * int(b) for a, b in zip(row, col, strict=True))
                   for col in zip(*matrix, strict=True)]
        self.assertEqual(row, [3136, 5440, 832, 2304])
        for vector in ((9, -3, 0, 0), (5, -1, 2, 0)):
            rhs = [sum(int(a) * Fraction(x, 2) for a, x in zip(r, vector, strict=True)) for r in data["rows"]]
            self.assertEqual(rhs, list(map(Fraction, data["rhs"])))
            self.assertEqual(sum(a * x for a, x in zip(row, vector, strict=True)), 2 * 5952)

        def run(script, *args):
            return json.loads(subprocess.check_output([sys.executable, "-B", d / script, goal, *args]))

        budget = ["--max-work", "300", "--max-bits", "4096"]
        self.assertEqual(run("strategy_cli.py", *budget)["status"], "open")
        with tempfile.TemporaryDirectory() as work:
            proof = Path(work) / "proof.json"
            result = run("strategy_cli.py", *budget, "--policy", "quotient-auto", "--write-evidence", proof)
            self.assertEqual((result["status"], result["metrics"]["work"]), ("verified", 274))
            self.assertEqual(result["metrics"]["auxiliary_work"], 240)
            replay = run("strategy_check.py", proof)
            self.assertEqual((replay["status"], replay["metrics"]["work"]), ("accepted", 438))
            self.assertEqual(replay["result"], {"kind": "forced", "value": "5952"})
            self.assertEqual(result["result"], replay["result"])


if __name__ == "__main__":
    unittest.main()
