"""Contracts and opt-in full-checkout integration for the research tools."""
import asyncio
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

from encabulator_mcp import studies
from encabulator_mcp.registry import model
from encabulator_mcp.worker import execute


class Boundaries(unittest.TestCase):
    def test_limit_stop_rejection_and_miss_are_distinct(self):
        samples = {"samples": [1] * 32}
        model = studies.EXAMPLES["screened_recurrence"]
        for error, taps, args, expected in (
            ("width", [], samples, "open"),
            ("work", [], model, "open"),
            ("zero-sequence", [], samples, "miss"),
            (None, [-1, 1], samples, "proposal"),
            (None, [-1, 1], model, "rejected"),
        ):
            reply = {"verified": False, "prediction": {"error": error, "v": taps}}
            with self.subTest(error=error, status=expected), patch.object(studies, "_installed"), \
                    patch.object(studies, "_python", return_value=json.dumps(reply).encode()):
                self.assertEqual(studies.screened_recurrence(**args)["status"], expected)

    @unittest.skipUnless(os.name == "posix", "POSIX executable bit")
    def test_refuse_nonexecutable_worker(self):
        with tempfile.NamedTemporaryFile() as temp, patch.dict(os.environ, {"ENCABULATOR_ACCUMULATE": temp.name}):
            with self.assertRaisesRegex(ValueError, "ENCABULATOR_ACCUMULATE unavailable"):
                studies.screened_recurrence(samples=[1] * 32)

    def test_output_truncation_counts_characters(self):
        with patch.object(studies, "_file", return_value=Path(__file__)):
            for count in (16384, 16385):
                with patch.object(studies, "_python", return_value=("λ" * count).encode()):
                    result = studies.replay_study("archive")
                    self.assertEqual(result["truncated"], count > 16384)
                    self.assertEqual(len(result["output"]), 16384)

    def test_examples_are_strict_and_do_not_need_a_checkout_to_list(self):
        with patch.dict(os.environ, {"ENCABULATOR_SOURCE": ""}):
            for name, args in studies.EXAMPLES.items():
                with self.subTest(name=name):
                    # U3: table reads need only the source tree; every replay needs the research runtime.
                    self.assertEqual(studies.OPTIONAL[name], "study tables" if name == "study_records" else "research")
                    model(name).model_validate(args)
                    with self.assertRaises(ValueError):
                        model(name).model_validate(dict(args, path="/tmp"))
            with self.assertRaisesRegex(ValueError, "ENCABULATOR_SOURCE"):
                studies.study_records("cases")

    def test_no_external_file_or_program_arguments(self):
        for bad in ("", "archive --out /tmp/other", "../private", "/bin/sh", "theorems;echo x"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                studies.replay_study(bad)
            with self.assertRaises(ValueError):
                studies.study_records(bad)
        for args in ({"offset": -1}, {"limit": 26}, {"offset": True}, {"query": "x"*129}):
            with self.assertRaises(ValueError):
                studies.study_records("cases", **args)

    def test_reject_out_of_bounds_before_launch(self):
        for args in ({"samples": [1]*31}, {"samples": [True]*32}, {"samples": [2**53]*32},
                     {"samples": ["01"]*32}, {"samples": ["1"*129]*32},
                     {"matrix": [[10001]]}, {"initial": [1]*17},
                     {"generation": 11}, {"bounded_only": 1}):
            with self.subTest(args=args), self.assertRaises(ValueError):
                model("screened_recurrence").model_validate(args)

    @unittest.skipUnless(os.name == "posix" and shutil.which("shasum"), "POSIX shasum")
    def test_sha_fallback_checks_corruption(self):
        with tempfile.TemporaryDirectory(prefix="with space ") as temp:
            path = Path(temp)
            # Exercise the portable fallback on Linux as well.
            find = shutil.which
            with patch.object(shutil, "which", lambda n: None if n == "sha256sum" else find(n)):
                env = studies._sha_environment(path)
            (path / "file").write_bytes(b"abc")
            (path / "manifest").write_text(sha256(b"abc").hexdigest() + "  file\n")
            command = ["sha256sum", "-c", "--quiet", "manifest"]
            studies._run(command, path, env=env)
            (path / "file").write_bytes(b"xyz")
            with self.assertRaisesRegex(ValueError, "Study failed"):
                studies._run(command, path, env=env)


@unittest.skipUnless(os.environ.get("ENCABULATOR_SOURCE"), "requires installed research source")
class FullCheckout(unittest.TestCase):
    def test_all_record_formats_and_page_boundaries(self):
        for name in studies._TABLES:
            with self.subTest(name=name):
                result = studies.study_records(name, limit=25)
                self.assertEqual(result["status"], "lookup_only")
                self.assertGreater(result["matched"], 0)
                self.assertEqual(len(result["rows"]), min(result["matched"], 25))
                self.assertLess(len(json.dumps(result, allow_nan=False)), 512*1024)
        first = studies.study_records("judgments", limit=1)
        second = studies.study_records("judgments", offset=first["next_offset"], limit=1)
        self.assertEqual(first["matched"], 384)
        self.assertNotEqual(first["rows"], second["rows"])
        self.assertEqual(studies.study_records("obstructions", query="f01")["rows"][0]["id"], "F01")
        self.assertEqual(studies.study_records("dependencies")["matched"], 1048)
        self.assertEqual(studies.study_records("theorem-graph")["matched"], 1207)
        self.assertEqual(studies.study_records("cases", offset=144)["rows"], [])

    def test_independent_judgments(self):
        for key, verdict in (("00b18897df340644c02f8a94/assisted", "falsified"),
                             ("07e8af577db7cf7c14098994/assisted", "proved"),
                             ("adabf0c8cbb946d124fad98c/single", "supported"),
                             ("03bcd55aef7e2a9281c391af/assisted", "unresolved")):
            result = studies.recheck_theorem(key)
            self.assertEqual(result["verdict"], verdict)
            self.assertEqual(result["task"]["id"], result["model"]["id"])
            self.assertEqual(bool(result["submission"]["proof"]), verdict == "proved")
        with self.assertRaisesRegex(ValueError, "Unknown submission"):
            studies.recheck_theorem("../../missing")

    def test_evidence_and_review_scopes(self):
        result = studies.replay_study("archive")
        self.assertIn("270 proof mutations rejected", result["output"])
        self.assertEqual(result["output_sha256"], sha256(result["output"].encode()).hexdigest())
        rows = studies.replay_study("obstructions")["records"]
        self.assertEqual(len(rows), 22)
        self.assertEqual(rows[0]["replay"], "review")

    @unittest.skipUnless(os.environ.get("ENCABULATOR_ACCUMULATE"), "requires native worker")
    def test_screened_prediction_and_rejection_are_not_certificates(self):
        for args in ({"matrix": [[1]], "initial": [1]}, {"matrix": [[1]], "initial": [1, 2],
                      "observation": [1]}, {"initial": [1], "samples": [1]*32}):
            with self.assertRaises(ValueError):
                studies.screened_recurrence(**args)
        proposal = studies.screened_recurrence(samples=["9007199254740993"]*32, generation=0)
        self.assertEqual(proposal["status"], "proposal")
        self.assertEqual(proposal["prediction"]["v"], [-1, 1])
        self.assertEqual(proposal["samples"][0], "9007199254740993")
        self.assertFalse(proposal["verified"])
        self.assertIsNone(proposal["certificate"])
        miss = studies.screened_recurrence(matrix=[[0]], initial=[0], observation=[0], bounded_only=True)
        self.assertEqual(miss["status"], "miss")
        self.assertEqual(miss["reason"], "zero-sequence")
        checked = studies.screened_recurrence(**studies.EXAMPLES["screened_recurrence"])
        self.assertTrue(checked["verified"])
        self.assertEqual(checked["certificate"]["law"], [-1, -1, 1])
        self.assertEqual(checked["certificate"]["residuals"], [0, 0])


@unittest.skipUnless(os.environ.get("ENCABULATOR_STUDIES_ALL") == "1", "opt-in full replay")
class AllReplays(unittest.TestCase):
    def test_every_suite_in_isolated_workers(self):
        suites = model("replay_study").model_json_schema()["properties"]["suite"]["enum"]
        for suite in suites:
            with self.subTest(suite=suite):
                result = asyncio.run(execute("replay_study", {"suite": suite}))
                self.assertEqual(result["status"], "replayed")
                self.assertEqual(result["suite"], suite)
                self.assertEqual(len(result["output_sha256"]), 64)
                self.assertNotIn(os.environ["ENCABULATOR_SOURCE"], json.dumps(result))
                if suite == "kits":
                    self.assertEqual(len(result["receipt"]["checks"]), 6)
                if suite == "benchmarks":
                    self.assertIn("sparse and corruption controls match", result["output"])
                if suite == "theorems":
                    self.assertIn("graph and proposal bindings agree", result["output"])
                if suite == "autonomous":
                    self.assertIn("three archived score files byte for byte", result["output"])


if __name__ == "__main__":
    unittest.main()
