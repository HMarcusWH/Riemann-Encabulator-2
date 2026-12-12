"""Regression controls for the qualification harness itself."""

import copy
import csv
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import synthetic_width_benchmark as study


class StudyTests(unittest.TestCase):
    def test_refusals_are_specific_and_never_carry_evidence(self):
        stop = {"status": "open", "reason": study.WORK_STOP,
                "metrics": {"operations": 37, "peak_bits": 16}}
        self.assertEqual(study.stopped(stop, study.WORK_STOP), stop["metrics"])
        for change in ({"reason": study.WIDTH_STOP}, {"status": "unsupported"},
                       {"evidence": None}, {"route_evidence": {}}):
            with self.subTest(change=change), self.assertRaises(RuntimeError):
                study.stopped({**stop, **change}, study.WORK_STOP)

    def test_unrelated_rejection_cannot_satisfy_a_tamper_probe(self):
        reason = "incorrect certified value"
        with tempfile.TemporaryDirectory() as temp:
            for category, message in (("capacity", reason), ("malformed/invalid", "invalid input")):
                result = {"status": "rejected", "category": category, "reason": message}
                with patch.object(study, "local_cli", return_value=result), self.assertRaises(RuntimeError):
                    study.replay(Path(temp), {}, {}, reason=reason)

    def test_exact_budget_must_preserve_both_certificates(self):
        case = next(study.cases(32))
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "problem.json"
            study.write(path, case["problem"])
            result = study.discover(path, "quotient")
            for key in ("evidence", "route_evidence"):
                changed = copy.deepcopy(result)
                del changed[key]
                with patch.object(study, "discover", return_value=changed), self.assertRaises(RuntimeError):
                    study.boundaries(path, "quotient", result, case["input_bits"])

    def test_reference_projection_and_clock_independent_receipts(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            row = study.run_case(folder, 16, study.reference(16))
            legacy = study.legacy(row)
            self.assertEqual([r["operations"] for r in legacy["routes"]], [370, 283])
            self.assertEqual(legacy["controls"]["width_refusal"], study.WIDTH_STOP)
            self.assertEqual(legacy["controls"]["work_refusal"], study.WORK_STOP)
            self.assertNotIn("problem", legacy)
            for i in (0, 1):
                data = copy.deepcopy(row)
                for r in data["routes"]:
                    r["constructor_wall_ns"] = i
                    r["replay_wall_ns"] = i
                    if r["quotient_rank"]:
                        r["quotient_replay_wall_ns"] = i
                study.publish_study(folder / str(i), {"cases": [data]}, False)
            for key in ("evidence.json", "results.csv"):
                self.assertEqual((folder / "0" / key).read_bytes(), (folder / "1" / key).read_bytes())
            self.assertNotEqual((folder / "0/timings.json").read_bytes(),
                                (folder / "1/timings.json").read_bytes())
            rows = json.loads((folder / "0/evidence.json").read_bytes())["cases"]
            self.assertNotIn("wall_ns", json.dumps(rows))
            self.assertEqual(study.table(rows), b"".join(study.BASELINE.read_bytes().splitlines(True)[:3]))
            rows[0]["routes"][1]["route_evidence"]["evidence"]["certificate"]["actions"][0][0][0] = "99"
            changed = list(csv.DictReader(study.table(rows).decode("ascii").splitlines()))
            with study.BASELINE.open(encoding="ascii") as stream:
                expected = list(csv.DictReader(stream))
            self.assertEqual(changed[0], expected[0])
            self.assertNotEqual(changed[1]["result_sha256"], expected[1]["result_sha256"])


if __name__ == "__main__":
    unittest.main()
