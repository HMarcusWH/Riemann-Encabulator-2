import csv
import json
from pathlib import Path
import tempfile
import unittest

from key_recovery import report


CRITERIA = {
    "correctness_not_worse": True,
    "certificates_valid": True,
    "cost_interval_below_one": True,
    "full_cost_included": True,
    "independent_rerun_same_direction": True,
    "ablation_supports_mathematics": True,
    "leakage_excluded": True,
}


def row(solver, success, wall, operations, certificate=True):
    return {
        "case_id": "hill-easy-1",
        "family": "hill",
        "difficulty": "easy",
        "solver": solver,
        "literal_recovery": success,
        "functional_recovery": success,
        "certificate_verified": certificate,
        "total_cpu_ns": wall - 100,
        "total_wall_ns": wall,
        "total_operations": operations,
        "peak_rss_bytes": 4096,
    }


class AssessmentTests(unittest.TestCase):
    def test_complete_rule_permits_finite_advantage(self):
        value, reason, criteria = report.assess({"decision": {"criteria": CRITERIA}})
        self.assertEqual(value, "demonstrated finite advantage")
        self.assertTrue(all(criteria.values()))
        self.assertIn("All seven", reason)

    def test_positive_label_without_evidence_is_inconclusive(self):
        value, reason, _ = report.assess({"final_assessment": "demonstrated finite advantage"})
        self.assertEqual(value, "inconclusive")
        self.assertIn("evidence is missing", reason)

    def test_failed_complete_rule_is_null_result(self):
        criteria = {**CRITERIA, "ablation_supports_mathematics": False}
        value, reason, _ = report.assess({"decision_rule": criteria})
        self.assertEqual(value, "no demonstrated advantage")
        self.assertIn("ablation_supports_mathematics", reason)

    def test_worse_recovery_is_disadvantage(self):
        criteria = {**CRITERIA, "correctness_not_worse": False}
        value, _, _ = report.assess({"criteria": criteria})
        self.assertEqual(value, "demonstrated disadvantage")


class RenderingTests(unittest.TestCase):
    def setUp(self):
        self.summary = {
            "run_id": "run-001",
            "encabulator_revision": "a" * 40,
            "encabulator_tree": "b" * 40,
            "public_sha256": "c" * 64,
            "answer_commitment": "d" * 64,
            "output_sha256": "e" * 64,
            "raw_sha256": "f" * 64,
            "repetitions": 5,
            "host_runtime": "test-host / Python",
            "decision": {"criteria": CRITERIA},
            "certificates": {"positive_replays": "2/2", "changed_key_rejections": "2/2"},
            "reproducibility": ["deterministic artifacts matched", "timing direction reproduced"],
            "controls": {"leakage_sentinel": "detected", "network": "disabled"},
            "negative_results": ["S-DES search was slower after certificate costs."],
            "limitations": ["Educational keyspaces only."],
        }
        self.rows = [row("exhaustive", True, 9_000, 100), row("encabulator", True, 5_000, 55)]
        self.kats = {
            "results": [
                {
                    "primitive": "AES",
                    "variant": "AES-128",
                    "source": "NIST FIPS 197",
                    "passed": True,
                }
            ]
        }

    def test_report_is_complete_and_keeps_kat_boundary(self):
        text = report.build_report(self.summary, self.rows, self.kats)
        self.assertIn("**Assessment under the predeclared rule: demonstrated finite advantage.**", text)
        self.assertIn("hill", text)
        self.assertIn("encabulator", text)
        self.assertIn("AES-128", text)
        self.assertIn("computation only", text)
        self.assertIn(report.KAT_BOUNDARY, text)
        self.assertNotIn("PENDING", text)
        self.assertNotIn("{{", text)
        self.assertNotIn("}}", text)

    def test_empty_artifacts_render_explicit_missing_measurements(self):
        text = report.build_report({}, [], [])
        self.assertIn("**Assessment under the predeclared rule: inconclusive.**", text)
        self.assertIn("not measured", text)
        self.assertIn("NOT RECORDED", text)

    def test_json_and_csv_rows_load(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            json_path = folder / "raw.json"
            json_path.write_text(json.dumps({"rows": self.rows}), encoding="utf-8")
            self.assertEqual(report.read_rows(json_path), self.rows)
            csv_path = folder / "raw.csv"
            with csv_path.open("w", encoding="utf-8", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=self.rows[0])
                writer.writeheader()
                writer.writerows(self.rows)
            loaded = report.read_rows(csv_path)
            self.assertEqual(loaded[0]["total_wall_ns"], 9000)
            self.assertIs(loaded[0]["literal_recovery"], True)
            jsonl_path = folder / "raw.jsonl"
            jsonl_path.write_text(
                "\n".join(json.dumps({**item, "metrics": {"wall_ns": item["total_wall_ns"]}})
                          for item in self.rows),
                encoding="utf-8",
            )
            self.assertEqual(len(report.read_rows(jsonl_path)), 2)

    def test_nested_jsonl_metrics_are_rendered(self):
        nested = [{
            "case": {"family": "sdes", "difficulty": "easy"},
            "solver": "encabulator",
            "total_wall_ns": 700,
            "total_operations": 2,
            "correctness": {"literal_recovery": True},
            "metrics": {
                "total_cpu_ns": 1000,
                "wall_ns": 500,
                "full_wall_ns": 2000,
                "operations": 1,
                "full_operations": 3,
            },
            "resources": {"peak_rss_bytes": 1024},
            "certificate": {"certificate_verified": True},
        }]
        text = report.build_report(self.summary, nested, self.kats)
        self.assertIn(
            "| sdes | easy | encabulator | 1.00 us | 2.00 us | 3.0 | 1.0 KiB |",
            text,
        )

    def test_jsonl_prefers_full_peak_memory_over_solver_peak(self):
        nested = [{
            "family": "hill",
            "difficulty": "easy",
            "solver": "encabulator",
            "exact_success": True,
            "equivalent_success": False,
            "recovery_success": True,
            "certificate_valid": True,
            "metrics": {
                "full_cpu_ns": 1000,
                "full_wall_ns": 2000,
                "full_operations": 3,
                "peak_tracemalloc_bytes": 1024,
                "full_peak_tracemalloc_bytes": 8192,
            },
        }]
        text = report.build_report(self.summary, nested, self.kats)
        self.assertIn("8.0 KiB", text)
        self.assertNotIn(
            "| hill | easy | encabulator | 1.00 us | 2.00 us | 3.0 | 1.0 KiB |",
            text,
        )

    def test_benchmark_runner_flattened_aliases(self):
        flattened = [{
            "family": "toy_rsa",
            "difficulty": "medium",
            "solver": "conventional",
            "exact_success": True,
            "equivalent_success": False,
            "recovery_success": True,
            "operations": 7,
            "wall_ns": 800,
            "cpu_ns": 700,
            "peak_tracemalloc_bytes": 2048,
            "certificate_valid": True,
        }]
        text = report.build_report(self.summary, flattened, self.kats)
        self.assertIn("100.0% (1/1)", text)
        self.assertIn("2.0 KiB", text)

    def test_generate_report_records_input_hashes(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            summary_path = folder / "summary.json"
            rows_path = folder / "raw.json"
            kats_path = folder / "kats.json"
            out = folder / "report.md"
            summary_path.write_text(json.dumps(self.summary), encoding="utf-8")
            rows_path.write_text(json.dumps({"rows": self.rows}), encoding="utf-8")
            kats_path.write_text(json.dumps(self.kats), encoding="utf-8")
            result = report.generate_report(summary_path, rows_path, kats_path, out)
            self.assertEqual(result, out)
            text = out.read_text(encoding="utf-8")
            self.assertIn("Renderer input: raw results", text)
            self.assertEqual(text.count("`" + report._sha256(rows_path) + "`"), 1)


if __name__ == "__main__":
    unittest.main()
