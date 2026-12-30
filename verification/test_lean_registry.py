"""Negative controls for the local Lean evidence registry."""

from pathlib import Path
import tempfile
import unittest

import lean_registry as registry


PIN = "1" * 40
OTHER_PIN = "2" * 40
BLOB = "3" * 40
OTHER_BLOB = "4" * 40
THEOREM = "Test.Rows.checked"
CONTEXT = {"repo": "owner/formal", "path": "Test/Rows.lean",
           "commit": PIN, "blob_sha1": BLOB}


class LeanRegistryTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.receipt = "verification/audit/theorem-receipt.txt"
        self.wrapper = "verification/audit/Audit.lean"
        self.docs = "verification/audit/README.md"
        self.log_bytes = f"{THEOREM} : True\n'{THEOREM}' depends on axioms: [propext]\n".encode()
        self.wrapper_bytes = f"#check {THEOREM}\n#print axioms {THEOREM}\n".encode()
        self.write(self.receipt, self.log_bytes)
        self.write(self.wrapper, self.wrapper_bytes)
        self.write(self.docs, b"Pinned replay guide\n")
        self.audit = {
            "id": "test-audit", "receipt_path": self.receipt, "audit_path": self.wrapper,
            "receipt_sha256": registry.inherited.sha256(self.log_bytes),
            "audit_sha256": registry.inherited.sha256(self.wrapper_bytes),
            "documentation_path": self.docs, "lean_version": "v4.33.0-rc2", "lean_commit": PIN,
            "mathlib_commit": OTHER_PIN, "trust_modes": ["default", "trust-zero"],
            "declarations": [
                {"kind": "theorem", "name": THEOREM, "source": CONTEXT, "axioms": ["propext"]},
            ],
        }
        self.write_audit()
        self.base_source = {**CONTEXT, "id": "src:BASE", "kind": "lean_declaration",
                            "locator": THEOREM, "declaration": THEOREM}
        self.base_binding = {
            "contract_id": "ctr:BASE", "relation": "DIRECT",
            "anchors": [{"source_id": self.base_source["id"], "role": "primary"}],
        }
        self.write_map(registry.BASE_MAP, [self.base_source], [self.base_binding])

    def write(self, relative, data):
        file = self.root / relative
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(data)

    def json(self, relative, value):
        self.write(relative, registry.inherited.canonical(value))

    def write_audit(self):
        self.json(registry.AUDIT_MANIFEST, {"schema_version": 1, "receipts": [self.audit]})

    def write_map(self, relative, sources, bindings):
        value = {"sources": sources, "bindings": bindings}
        if relative.startswith(registry.FRAGMENTS):
            value = {"registries": {"theorem_map": value}}
        self.json(relative, value)

    def test_only_exact_blob_matches_are_linked_with_pin_status(self):
        later = {**self.base_source, "id": "src:LATER", "commit": OTHER_PIN}
        stale = {**later, "id": "src:STALE", "blob_sha1": OTHER_BLOB}
        extension = {
            "contract_id": "ctr:EXTENSION", "relation": "ADAPTED",
            "anchors": [{"source_id": "src:BASE", "role": "context"},
                        {"source_id": "src:LATER", "role": "consumer"}],
        }
        self.write_map(f"{registry.FRAGMENTS}/extension.json", [later, stale], [extension])
        result = registry.build_registry(self.root)
        base = result["lean_sources"]["src:BASE"]
        latest = result["lean_sources"]["src:LATER"]
        stale = result["lean_sources"]["src:STALE"]
        self.assertEqual(base["source_audits"], [{"receipt_id": "test-audit", "match": "exact-pin"}])
        self.assertEqual(latest["source_audits"],
                         [{"receipt_id": "test-audit", "match": "same-file-blob"}])
        self.assertEqual(stale["source_audits"], [])
        self.assertEqual(registry.summarize(result)["primary_lean_contracts"], 1)
        self.assertEqual(registry.summarize(result)["lean_anchored_contracts"], 2)

    def test_rejects_modified_receipt_and_wrapper(self):
        for relative, original in ((self.receipt, self.log_bytes), (self.wrapper, self.wrapper_bytes)):
            with self.subTest(relative=relative):
                self.write(relative, original + b"\n")
                with self.assertRaisesRegex(ValueError, "bytes differ"):
                    registry.build_registry(self.root)
                self.write(relative, original)

    def test_manifest_must_match_declared_axioms(self):
        self.audit["declarations"][0]["axioms"] = []
        self.write_audit()
        with self.assertRaisesRegex(ValueError, "axioms differ"):
            registry.build_registry(self.root)

    def test_rejects_unknown_anchor_and_duplicate_contract_binding(self):
        changed = {**self.base_binding, "anchors": [{"source_id": "src:MISSING", "role": "context"}]}
        self.write_map(registry.BASE_MAP, [self.base_source], [changed])
        with self.assertRaisesRegex(ValueError, "unknown source"):
            registry.build_registry(self.root)
        self.write_map(registry.BASE_MAP, [self.base_source], [self.base_binding])
        self.write_map(f"{registry.FRAGMENTS}/other.json", [], [self.base_binding])
        with self.assertRaisesRegex(ValueError, "duplicate Lean registry contract"):
            registry.build_registry(self.root)

    def test_materialized_selection_requires_exact_fragment_binding(self):
        fragment = f"{registry.FRAGMENTS}/extension.json"
        self.write_map(fragment, [self.base_source], [self.base_binding])
        selection = {"schema_version": 1, "fragments": [{
            "id": "extension", "path": fragment,
            "sha256": registry.inherited.sha256((self.root / fragment).read_bytes()),
        }]}
        self.json(registry.SELECTION, selection)
        result = registry.build_registry(self.root)
        self.assertEqual(result["contracts"]["ctr:BASE"]["binding_path"], fragment)
        self.assertEqual(registry.summarize(result)["contract_bindings"], 1)
        changed = {**self.base_binding, "relation": "ADAPTED"}
        self.write_map(registry.BASE_MAP, [self.base_source], [changed])
        with self.assertRaisesRegex(ValueError, "materialized Lean binding differs"):
            registry.build_registry(self.root)
        self.write_map(fragment, [self.base_source], [changed])
        with self.assertRaisesRegex(ValueError, "selected fragment digest changed"):
            registry.build_registry(self.root)


class PrimarySourceCoverage(unittest.TestCase):
    def test_exact_primary_contract_pins(self):
        actual = registry.build_registry(registry.Path(__file__).resolve().parents[1])
        summary = registry.summarize(actual)
        self.assertEqual(summary["primary_lean_contracts"], 23)
        self.assertEqual(summary["contracts_with_all_primary_exact"], 23)
        self.assertEqual(summary["contracts_with_any_primary_exact"], 23)
        for key, row in actual["contracts"].items():
            with self.subTest(contract=key):
                self.assertEqual(row["primary_missing_exact"], [])
                self.assertEqual(row["primary_sources"], sorted({a["source_id"] for a in row["lean_anchors"]
                                                                if a["role"] == "primary"}))


if __name__ == "__main__":
    unittest.main()
