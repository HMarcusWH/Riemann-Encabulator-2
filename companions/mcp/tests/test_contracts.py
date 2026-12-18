"""Check the inventory against the engine, including missing-runtime behavior."""
from pathlib import Path
from tempfile import TemporaryDirectory
import os
import sys
from unittest import TestCase, skipUnless
from unittest.mock import patch

from encabulator_mcp import backends, contracts
from encabulator_mcp.__main__ import PROBES, check_result
from encabulator_mcp.registry import catalogue, example
from encabulator_mcp.service import runtime


class Contracts(TestCase):
    def test_full_check_rejects_semantic_failures(self):
        self.assertEqual(set(PROBES), set(catalogue()))
        self.assertTrue(all(PROBES.values()))
        for name, result in (("finite_mobius", {"cells": [0, 0, 0, True, -1, 1, 1, 1]}),
                             ("verify_native", {"status": "rejected"}),
                             ("lean_recurrence", {"status": "verified", "kernel_checked": False}),
                             ("core_replay", {"status": "passed", "contracts": 202, "tests_passed": 0}),
                             ("native_analytic_batch", {"results": []})):
            with self.subTest(name=name), self.assertRaises(ValueError):
                check_result(name, result)

    def test_inventory(self):
        report = runtime()
        self.assertEqual(set(catalogue()), set(report["available_tools"]) | set(report["unavailable"]))
        self.assertEqual(report["ready"], not report["unavailable"])
        for name in catalogue():
            self.assertIsInstance(example(name), dict)

    def test_missing(self):
        with patch.dict(os.environ, {k: "" for k in backends.KEYS}):
            report = runtime()
            self.assertFalse(report["ready"])
            self.assertEqual(report["unavailable"]["core_replay"], "reference")
            with self.assertRaisesRegex(ValueError, "installer"):
                contracts.core_replay("all")
            with self.assertRaisesRegex(ValueError, "Unknown"):
                contracts.core_replay("../../private")

    def test_incomplete_engine_sources(self):
        with TemporaryDirectory() as work, patch.dict(os.environ, {
            "ENCABULATOR_SOURCE": work, "ENCABULATOR_LEAN": sys.executable
        }):
            sentinel = Path(work) / "research/kits/archive/replay.py"
            sentinel.parent.mkdir(parents=True)
            sentinel.touch()
            available = backends.available()
            for group in ("research", "source", "lean"):
                self.assertFalse(available[group], group)

    def test_index(self):
        self.assertEqual(contracts.core_contracts()["total"], 202)
        matches = contracts.core_contracts("ctr:ERROR-TYPE")
        self.assertEqual(matches["total"], 1)
        self.assertEqual(matches["contracts"][0]["binding"]["relation"], "SUPPORT")
        for entry in contracts._contracts().values():
            self.assertTrue(entry["tests"])

    @skipUnless(os.environ.get("ENCABULATOR_REFERENCE"), "reference suite not installed")
    def test_all_references(self):
        results = contracts.core_replay("all")
        self.assertEqual((results["contracts"], results["tests_passed"]), (202, 105))
        self.assertEqual(contracts.core_replay("ctr:ERROR-TYPE")["tests_passed"], 1)
