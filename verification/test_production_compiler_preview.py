"""Controls for source/compiler independence and inherited shape preservation."""

import copy
import unittest
from unittest import mock

import run_production_compiler_preview as preview


class CompilerPreviewControls(unittest.TestCase):
    def setUp(self):
        inherited = {"kind": "function", "symbol": "riemann_encabulator::old"}
        added = {"kind": "function", "symbol": "riemann_encabulator::new"}
        self.source = [{"path": "src/lib.rs", **row} for row in (inherited, added)]
        self.legacy = {"items": [inherited]}
        self.spec = {"functions": {inherited["symbol"]: {"inputs": ["i128"], "output": "i128", "is_const": False}},
                     "fields": {}, "constants": {}, "variants": {}}
        self.observed = {"entries": [inherited, added], "function_shapes": {**copy.deepcopy(self.spec["functions"]),
                         added["symbol"]: {"inputs": [], "output": "bool", "is_const": True}},
                         "field_types": {}, "constant_types": {}, "variant_shapes": {}}

    def compare(self):
        return preview.compare(self.observed, self.source, self.legacy, self.spec)

    def test_complete_source_and_historical_shape_agreement(self):
        self.assertEqual(self.compare(), {"current_source_declarations": 2, "current_compiler_declarations": 2,
                                          "inherited_declarations": 1, "additional_observations": 1,
                                          "inherited_shapes": {"functions": 1, "fields": 0, "constants": 0, "variants": 0}})

    def test_added_compiler_item_requires_source_census(self):
        self.observed["entries"].append({"kind": "function", "symbol": "riemann_encabulator::extra"})
        with self.assertRaisesRegex(ValueError, "compiler and source declarations differ"):
            self.compare()

    def test_matching_removed_source_and_compiler_cannot_remove_legacy_item(self):
        self.observed["entries"].pop(0)
        self.source.pop(0)
        with self.assertRaisesRegex(ValueError, "missing inherited compiled API"):
            self.compare()

    def test_changed_inherited_shape_and_duplicate_source_entry_fail(self):
        self.observed["function_shapes"]["riemann_encabulator::old"]["output"] = "i64"
        with self.assertRaisesRegex(ValueError, "inherited compiled functions differ"):
            self.compare()
        self.source.append(self.source[0])
        with self.assertRaisesRegex(ValueError, "duplicate compiler or source declaration"):
            self.compare()

    def provider_inputs(self, event, ref):
        repo = "HMarcusWH/Riemann-Encabulator-2"
        commit = "1" * 40
        source = {"repository": repo, "commit": commit}
        env = {"GITHUB_ACTIONS": "true", "GITHUB_REPOSITORY": repo, "GITHUB_REPOSITORY_ID": "7",
               "GITHUB_RUN_ID": "8", "GITHUB_RUN_ATTEMPT": "2", "GITHUB_SHA": commit,
               "GITHUB_WORKFLOW_REF": f"{repo}/{preview.WORKFLOW}@{ref}",
               "GITHUB_WORKFLOW_SHA": commit, "GITHUB_JOB": preview.JOB, "GITHUB_EVENT_NAME": event}
        return env, source

    def test_provider_accepts_each_preview_trigger(self):
        for event, ref in (
            ("push", "refs/heads/main"),
            ("push", "refs/heads/production/finite-core"),
            ("push", "refs/heads/codex/2.0-qualification-and-math"),
            ("pull_request", "refs/pull/9/merge"),
        ):
            with self.subTest(event=event, ref=ref):
                env, source = self.provider_inputs(event, ref)
                receipt = preview.provider_context(env, source)
                self.assertEqual(receipt["run_attempt"], 2)
                self.assertEqual(receipt["event"], event)
                self.assertEqual(receipt["head_sha"], source["commit"])

    def test_provider_rejects_mismatched_event_and_ref(self):
        for event, ref in (
            ("push", "refs/heads/other"),
            ("push", "refs/pull/9/merge"),
            ("pull_request", "refs/heads/main"),
            ("pull_request", "refs/pull/9/head"),
            ("pull_request", "refs/pull/abc/merge"),
            ("pull_request_target", "refs/pull/9/merge"),
        ):
            with self.subTest(event=event, ref=ref):
                env, source = self.provider_inputs(event, ref)
                with self.assertRaisesRegex(ValueError, "stale or different"):
                    preview.provider_context(env, source)

    def test_stale_provider_context_is_rejected(self):
        env, source = self.provider_inputs("pull_request", "refs/pull/9/merge")
        for key, value in (
            ("GITHUB_REPOSITORY", "HMarcusWH/Riemann-Encabulator"),
            ("GITHUB_SHA", "2" * 40),
            ("GITHUB_WORKFLOW_SHA", "2" * 40),
            ("GITHUB_WORKFLOW_REF", f"{source['repository']}/.github/workflows/ci.yml@refs/pull/9/merge"),
            ("GITHUB_JOB", "other-job"),
        ):
            with self.subTest(key=key):
                with self.assertRaisesRegex(ValueError, "stale or different"):
                    preview.provider_context({**env, key: value}, source)
        self.assertIsNone(preview.provider_context({}, source))

    def test_report_cannot_assert_admission(self):
        row = {"schema_version": 1, "kind": "finite-core-compiler-preview", "source": {}, "historical_compiler_baseline": {},
               "provider_context": None, "command": None, "source_declarations": [], "compiler": {}, "observed_counts": {},
               "new_shapes_status": "OBSERVED_PENDING_INDEPENDENT_REVIEW", **preview.AUTHORITY}
        with mock.patch.object(preview.review, "source_declarations") as read:
            with self.assertRaisesRegex(ValueError, "asserts approval"):
                preview.verify({**row, "publication_authorized": True}, {}, None, {}, {}, {})
            read.assert_not_called()


if __name__ == "__main__":
    unittest.main(verbosity=2)
