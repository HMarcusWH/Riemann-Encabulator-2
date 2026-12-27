"""Cross-check the dated summaries against study records. No timing gates."""

from collections import Counter
import json
from pathlib import Path
from statistics import median
import unittest

HERE = Path(__file__).resolve().parent
STUDIES = HERE.parents[3] / "research"
BENCH = STUDIES / "recurrence-benchmarks"


def read(path):
    return json.loads(path.read_bytes())


class StudyResults(unittest.TestCase):
    def test_planner(self):
        record = read(HERE / "mcp.json")
        self.assertEqual(record["new_models"], read(HERE.parent / "oracle.json"))
        self.assertEqual(record["planner"]["comparison"]["both"], 50)
        samples = record["tool_calls"]
        times = [t for row in samples["samples_ms"].values() for t in row]
        self.assertEqual(len(times), 40)
        self.assertEqual(median(times), samples["median_ms"])
        pairs = record["planner_module_control"]
        earlier, current = (pairs["batch_ns"][key] for key in ("earlier", "current"))
        self.assertEqual(len(earlier), 6)
        ratio = median(x / y for x, y in zip(earlier, current, strict=True))
        self.assertAlmostEqual(ratio, pairs["median_paired_earlier_over_current"])

    def test_recurrences(self):
        record = read(HERE / "recurrence.json")
        dense = read(BENCH / "dense/results/summary.json")["all"]["timing"]
        for name, run in record["dense"]["methods"].items():
            self.assertEqual(run["verified"], dense[name]["verified"])
            for phase in ("search", "proof", "total"):
                self.assertEqual(len(run[phase]["batch_ms"]), record["dense"]["trials"])
                self.assertAlmostEqual(median(run[phase]["batch_ms"]), run[phase]["median_batch_ms"], places=4)
        learning = read(BENCH / "learning/results/summary.json")
        self.assertEqual(record["learning"]["certificates"], learning["certificate_digest"])
        self.assertEqual(record["learning"]["controls"], learning["audit"])
        ratio = read(BENCH / "poly/results/summary.json")
        self.assertEqual(record["polynomial"]["fit"], ratio["fit_sha256"])
        short = read(BENCH / "short/summary.json")
        self.assertEqual(record["short"]["inputs_sha256"], short["inputs_sha256"])
        universal = read(BENCH / "universal/results/summary.json")
        self.assertEqual(record["universal"]["input"], universal["input_sha256"])

    def test_replayed_studies(self):
        record = read(HERE / "theorems.json")
        registry = read(STUDIES / "theorems/data/registry.json")
        self.assertEqual(record["checked_registry"], len(registry))
        for arm, row in record["automated"].items():
            self.assertEqual(row["status"], Counter(r["status"] for r in registry.values() if r["arm"] == arm))
        scores = read(STUDIES / "accumulation/run/original/scores.json")
        for arm, run in read(HERE / "accumulation.json")["held_out"].items():
            self.assertEqual(run["verified"], sum(scores[arm].values()))
        study = read(HERE / "structure-alpha2.json")
        fields = read(STUDIES / "autonomous/ode/evidence/summary.json")["cases"]
        self.assertEqual({k: r["rank"] for k, r in study["clue"]["cases"].items()},
                         {k: r["rank"] for k, r in fields.items()})


if __name__ == "__main__":
    unittest.main()
