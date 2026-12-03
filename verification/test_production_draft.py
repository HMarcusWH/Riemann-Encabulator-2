"""Editing and isolation controls for the unapproved scope worklist."""

import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch

import prepare_production_draft as draft
import production_scope as scope


LOG = """
   Compiling library
     Running tests/fixture.rs (target/debug/deps/fixture-a)

running 2 tests
test fixture_test ... RUST_REFERENCE_CASE REF-DRAFT-1: PASS
RUST_REFERENCE_CASE REF-DRAFT-2: PASS
ok
test unclassified_control ... ok

test result: ok. 2 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s
     Running unittests src/lib.rs (target/debug/deps/library-a)

running 0 tests

test result: ok. 0 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s
"""


class ProductionDraftTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.observation = {
            "format": draft.FORMAT, "authority": draft.AUTHORITY,
            "status": "PROPOSED", "release_authorized": False,
            "base": {"commit": "1" * 40, "tree": "2" * 40, "scope_sha256": "3" * 64},
            "candidate": {"commit": "4" * 40, "tree": "5" * 40, "version": "2.0.0-alpha.1"},
            "scope_epoch": "production-1",
            "members": {category: {"row": {}} for category in draft.CATEGORIES},
            "review_notes": {},
            "evidence_sha256": {name: scope.SHA256(b"test artifact") for name in draft.ARTIFACTS},
        }
        raw = scope.CANONICAL(self.observation)
        (self.root / "observation.json").write_bytes(raw)
        for name in draft.ARTIFACTS:
            (self.root / name).write_bytes(b"test artifact")
        self.worklist = draft.build_worklist(self.observation, scope.SHA256(raw))

    def check(self):
        (self.root / "review-worklist.json").write_bytes(draft.worklist_bytes(self.worklist))
        return draft.check_draft(self.root)

    def test_editable_rows_preserve_exact_inventory(self):
        self.worklist["review"]["api"]["row"].update(expected_shape={"inputs": []}, contract_id="ctr:NEW")
        self.worklist["selection"]["contract_ids"] = ["ctr:NEW"]
        result = self.check()
        self.assertEqual(result["counts"], dict.fromkeys(draft.CATEGORIES, 1))
        self.assertEqual(result["status"], "PROPOSED")
        self.assertFalse(result["release_authorized"])

    def test_missing_and_new_rows_rejected(self):
        del self.worklist["review"]["protected_paths"]["row"]
        with self.assertRaisesRegex(ValueError, "missing or extra review input"):
            self.check()

    def test_wrong_selection_version_rejected(self):
        self.worklist["selection"]["candidate_version"] = "2.0.0"
        with self.assertRaisesRegex(ValueError, "selection skeleton identity"):
            self.check()

    def test_worklist_cannot_claim_approval(self):
        self.worklist["status"] = "APPROVED"
        with self.assertRaisesRegex(ValueError, "proposed status"):
            self.check()

    def test_tampered_artifacts_rejected(self):
        (self.root / "rustdoc.json").write_bytes(b"altered compiler output")
        with self.assertRaisesRegex(ValueError, "draft evidence digest mismatch: rustdoc.json"):
            self.check()

    def test_production_approval_parser_rejects_worklist(self):
        raw = scope.CANONICAL(self.worklist)
        with self.assertRaisesRegex(ValueError, "schema version"):
            scope.validate(self.root, "5" * 40, "1" * 40, raw, scope.SHA256(raw))

    def test_sequential_rust_case_ownership(self):
        tests, cases, targets = draft.rust_members(LOG, {"src/lib.rs", "tests/fixture.rs"})
        self.assertEqual(targets, ["src/lib.rs", "tests/fixture.rs"])
        self.assertEqual(set(cases), {"REF-DRAFT-1", "REF-DRAFT-2"})
        self.assertEqual(cases["REF-DRAFT-2"], {"path": "tests/fixture.rs", "test": "fixture_test"})
        self.assertEqual(tests["tests/fixture.rs::unclassified_control"]["case_ids"], [])

    def test_duplicate_or_unbound_rust_marker_rejected(self):
        with self.assertRaisesRegex(ValueError, "unbound or repeated Rust case"):
            draft.rust_members(LOG.replace("REF-DRAFT-2", "REF-DRAFT-1"), {"src/lib.rs", "tests/fixture.rs"})
        unbound = LOG.replace("test fixture_test ... RUST", "RUST")
        with self.assertRaisesRegex(ValueError, "unbound or repeated Rust case"):
            draft.rust_members(unbound, {"src/lib.rs", "tests/fixture.rs"})


    def test_inventory_separates_private_scalar_module_from_root_exports(self):
        class Candidate:
            files = {
                "src/wide.rs": b'#[path = "arithmetic/rational128.rs"]\nmod rational128;\n',
                "src/arithmetic/rational128.rs": b"pub type Checked<T> = Result<T, Failure>;\n",
            }

            def identity(self, path):
                return {"blob": draft.check_api.blob_sha(self.files[path])}

            def read(self, path):
                return self.files[path]

        candidate = Candidate()
        report = {"entries": [], "signature_metadata": {}}
        with patch.object(draft.compiler, "parse_rustdoc", return_value={"paths": {}}), \
                patch.object(draft.compiler, "observe_exports", return_value=report):
            modules, api, discrepancies = draft.compiler_inventory(b"", {}, candidate)
            self.assertEqual(set(modules), set(candidate.files))
            self.assertEqual(api, {})
            self.assertEqual(discrepancies, {
                "private_source_modules": ["src/arithmetic/rational128.rs"],
                "unparsed_source_files": {},
                "source_only": [],
                "compiler_only": [],
            })
            candidate.files["src/wide.rs"] = candidate.files["src/wide.rs"].replace(
                b"mod rational128;", b"pub mod rational128;")
            with self.assertRaisesRegex(ValueError, "private arithmetic module binding changed"):
                draft.compiler_inventory(b"", {}, candidate)


if __name__ == "__main__":
    unittest.main()
