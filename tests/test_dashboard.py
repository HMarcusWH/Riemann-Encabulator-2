import json
from pathlib import Path
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from key_recovery import dashboard


class DashboardTests(unittest.TestCase):
    def fixtures(self, folder: Path):
        summary = {
            "research_question": "Does the architecture help?",
            "verdict": "No advantage demonstrated in this sample.",
            "limitations": ["educational keyspaces only"],
        }
        kats = {
            "tests": [
                {"algorithm": "AES-128", "vector_id": "FIPS-197", "passed": True},
                {"algorithm": "SHA3-256", "vector_id": "FIPS-202", "passed": True},
            ]
        }
        (folder / "summary.json").write_text(json.dumps(summary), encoding="utf-8")
        (folder / "kats.json").write_text(json.dumps(kats), encoding="utf-8")
        (folder / "results.csv").write_text(
            "case_id,cipher,difficulty,solver,control_type,exact_recovery,keyspace_size,"
            "total_operations,execution_time_ns,peak_memory_bytes,certificate_correct\n"
            "hill-1,Hill,easy,encabulator,structured,true,676,120,4000,2048,true\n"
            "hill-1,Hill,easy,exhaustive,structured,true,676,800,9000,4096,false\n"
            "spn-1,Toy SPN,hard,encabulator,random,false,4096,4096,18000,8192,true\n",
            encoding="utf-8",
        )

    def test_reads_typed_measurements(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            self.fixtures(folder)
            rows = dashboard.read_results(folder / "results.csv")
            self.assertIs(rows[0]["exact_recovery"], True)
            self.assertEqual(rows[0]["keyspace_size"], 676)
            self.assertEqual(rows[0]["case_id"], "hill-1")

    def test_builds_self_contained_accessible_dashboard(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            self.fixtures(folder)
            out = dashboard.generate_dashboard(
                folder / "summary.json", folder / "results.csv", folder / "kats.json", folder / "dashboard.html"
            )
            page = out.read_text(encoding="utf-8")
            self.assertTrue(page.startswith("<!doctype html>"))
            self.assertIn('lang="en"', page)
            self.assertIn('aria-live="polite"', page)
            self.assertIn('id="cipherFilter"', page)
            self.assertIn('id="difficultyFilter"', page)
            self.assertIn('id="solverFilter"', page)
            self.assertIn('id="controlFilter"', page)
            self.assertIn("Exact keys recovered", page)
            self.assertIn("Scaling behaviour", page)
            self.assertIn("Correct certificates", page)
            self.assertGreaterEqual(page.count(dashboard.KAT_BOUNDARY), 2)
            self.assertNotIn('<script src="http', page)
            self.assertNotIn('<link rel="stylesheet"', page)
            self.assertIn('"cipher":"Hill"', page)
            self.assertIn('"algorithm":"AES-128"', page)

    def test_script_payload_cannot_close_script_element(self):
        attack = "</script><img src=x onerror=alert(1)>"
        page = dashboard.build_dashboard(
            {"assessment": attack}, [{"cipher": attack, "success": True}], [{"algorithm": attack}]
        )
        self.assertNotIn(attack, page)
        self.assertIn("\\u003c/script\\u003e", page)
        self.assertEqual(page.count('<script id="researchPayload"'), 1)

    def test_unsubstantiated_positive_label_remains_inconclusive(self):
        page = dashboard.build_dashboard(
            {"final_assessment": "demonstrated finite advantage"}, [], []
        )
        self.assertNotIn('"final_assessment"', page)
        self.assertNotIn('"demonstrated finite advantage"', page)
        self.assertIn('"classification":"inconclusive"', page)
        self.assertIn("SEVEN-CRITERIA GATE", page)

    def test_output_is_deterministic(self):
        summary = {"verdict": "negative"}
        rows = [{"cipher": "Hill", "solver": "exact", "success": True}]
        kats = [{"algorithm": "SHA-256", "passed": True}]
        self.assertEqual(
            dashboard.build_dashboard(summary, rows, kats),
            dashboard.build_dashboard(summary, rows, kats),
        )

    def test_numeric_conversion_preserves_missing_measurements(self):
        page = dashboard.build_dashboard(
            {},
            [{
                "cipher": "Hill",
                "solver": "exact",
                "wall_ns": "",
                "operations": "",
                "peak_memory_bytes": "",
            }],
            [],
        )
        self.assertIn(
            'const finite=v=>{if(v===null||v===undefined)return null;'
            'if(typeof v==="string"&&v.trim()==="")return null;',
            page,
        )
        self.assertNotIn(
            'const finite=v=>Number.isFinite(Number(v))?Number(v):null;',
            page,
        )

    def test_numeric_conversion_keeps_measured_zero_distinct_from_missing(self):
        page = dashboard.build_dashboard(
            {},
            [{
                "cipher": "Hill",
                "solver": "exact",
                "wall_ns": "0",
                "operations": "0",
                "peak_memory_bytes": "0",
            }],
            [],
        )
        self.assertIn('const n=Number(v);return Number.isFinite(n)?n:null', page)

    def test_accepts_algorithm_keyed_kat_map(self):
        page = dashboard.build_dashboard(
            {}, [], {"AES-256": {"status": "passed", "vector_id": "C.3"}}
        )
        self.assertIn('"algorithm":"AES-256"', page)

    def test_rejects_headerless_results(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "empty.csv"
            path.write_text("", encoding="utf-8")
            with self.assertRaises(ValueError):
                dashboard.read_results(path)


if __name__ == "__main__":
    unittest.main()
