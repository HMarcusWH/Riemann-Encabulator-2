"""Regression controls for same-tree and same-attempt P24 rehearsal inputs."""

from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import rehearse_production as harness


class RehearsalTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name)
        self.selected = {"base": {"commit": "b" * 40}}
        self.ctx = harness.context("a" * 40, "c" * 40, self.selected, 123, 1)
        self.inputs = (({"case"}, {"control"}, {}), {}, {}, ["recipe"])
        for host in harness.review.HOSTS:
            self.write_host(host)
        self.inherited = self.enterContext(patch.object(harness.review, "check_inherited"))
        self.observed = self.enterContext(patch.object(harness.review, "check_report", return_value=("d" * 64, 350)))

    def write_host(self, host, **changes):
        row = {**self.ctx, "kind": "production-rehearsal-host", "host": host,
               "inherited": {}, "observed": {}, **changes}
        (self.directory / (host + ".json")).write_bytes(harness.scope.CANONICAL(row))

    def join(self):
        return harness.join(self.directory, self.selected, self.ctx, self.inputs)

    def test_all_hosts_use_production_report_checks(self):
        row = self.join()
        self.assertEqual(self.observed.call_count, 2)
        self.assertEqual(self.inherited.call_count, 2)
        self.assertEqual(set(row["host_reports_sha256"]), harness.review.HOSTS)
        self.assertEqual((row["reference_cases"], row["negative_controls"], row["recipes"]), (1, 1, 1))
        self.assertEqual((row["scope_status"], row["release_state"], row["publication_authorized"]),
                         ("PROPOSED", "BLOCKED", False))

    def test_apple_cannot_replace_or_supplement_a_required_host(self):
        self.assertEqual(harness.review.HOSTS, {"linux", "windows"})
        self.write_host("macos")
        with self.assertRaises(ValueError):
            self.join()
        (self.directory / "windows.json").unlink()
        with self.assertRaises(ValueError):
            self.join()

    def test_same_size_report_set_must_have_exact_hosts(self):
        (self.directory / "windows.json").rename(self.directory / "other.json")
        with self.assertRaisesRegex(ValueError, "precisely one report"):
            self.join()

    def test_reject_stale_inputs_and_authority_substitution(self):
        changes = [{"run_attempt": 2}, {"candidate_tree": "e" * 40}, {"proposal_sha256": "d" * 64},
                   {"kind": "production-host-technical-evidence"}, {"publication_authorized": 0}]
        for change in changes:
            with self.subTest(change=change):
                self.write_host("linux", **change)
                with self.assertRaisesRegex(ValueError, "differs"):
                    self.join()

    def test_reject_package_disagreement(self):
        self.observed.side_effect = [("a" * 64, 350), ("b" * 64, 350), ("a" * 64, 350)]
        with self.assertRaisesRegex(ValueError, "package identity"):
            self.join()


if __name__ == "__main__":
    unittest.main(verbosity=2)
