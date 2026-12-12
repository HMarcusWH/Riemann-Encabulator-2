"""Reproduce the two documented qualification launches without a path override."""
import csv
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

import qualify


HERE = Path(__file__).resolve().parent


def rows(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


class QualificationTests(unittest.TestCase):
    def test_documented_launches_refuse_existing_output(self):
        env = os.environ.copy()
        env.pop("PYTHONPATH", None)
        with TemporaryDirectory() as folder:
            for cwd in (HERE, HERE.parents[2]):
                script = (HERE / "qualify.py").relative_to(cwd)
                command = [sys.executable, "-B", str(script)]
                with self.subTest(cwd=cwd):
                    subprocess.run([*command, "--help"], cwd=cwd, env=env, capture_output=True,
                                   check=True, timeout=30)
                    result = subprocess.run([*command, folder], cwd=cwd, env=env,
                                            capture_output=True, timeout=30)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn(b"FileExistsError", result.stderr)
                    self.assertEqual(list(Path(folder).iterdir()), [])

    def test_sample_count_rank_controls_and_policy_panel(self):
        self.assertEqual(len(qualify.api.samples()), 34)
        with TemporaryDirectory() as folder:
            out = Path(folder)
            qualify.rank_controls(out)
            self.assertEqual(len(rows(out / "rank.csv")), 216)
            self.assertEqual(len(qualify.policy_controls(out)), 6)
            panel = rows(out / "policy-panel.csv")
            self.assertEqual([(r["coefficient"], r["policy"]) for r in panel], [
                (weight, policy) for weight in ("1", "-2", "7/3")
                for policy in ("qualified", "cheap-first", "refine", "adaptive", "comparison")])
            legacy = rows(out / "policies.csv")
            self.assertEqual(legacy, [{k: row[k] for k in legacy[0]} for row in panel
                                      if row["policy"] in ("qualified", "refine")])
            for row in panel:
                if row["policy"] in ("refine", "adaptive"):
                    self.assertEqual(row["status"], "verified")
                    self.assertGreater(int(row["proof_bytes"]), 0)
                    self.assertGreater(int(row["fresh_admission"]), 0)
                else:
                    self.assertEqual(row["status"], "open")
                    self.assertTrue(row["reason"])
                    self.assertFalse(row["proof_bytes"] or row["fresh_admission"])


if __name__ == "__main__":
    unittest.main()
