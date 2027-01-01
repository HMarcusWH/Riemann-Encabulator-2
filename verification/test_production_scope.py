"""Exercise additive scope admission using a temporary Git object store."""

import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

import production_scope as scope


CONTRACT = "ctr:SCOPE-PROBE"
MODULE = "mod:SCOPE-PROBE"
SOURCE = "src:SCOPE-PROBE"
SYMBOL = "riemann_encabulator::scope_probe::double"
FRAGMENT = "verification/scope_fragments/scope-probe.json"


class ProductionScopeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source = Path(__file__).resolve().parents[1]
        cls.temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.temp.cleanup)
        cls.repo = Path(cls.temp.name) / "repo"
        subprocess.run(["git", "clone", "--quiet", "--shared", "--no-checkout", str(source), str(cls.repo)],
                       check=True, capture_output=True)
        cls.index = Path(cls.temp.name) / "git-index"
        cls.env = {**os.environ, "GIT_INDEX_FILE": str(cls.index)}
        cls.base = cls.git("rev-parse", f"{scope.INITIAL}^{{tree}}").decode().strip()
        cls.floor = scope.Tree(cls.repo, cls.base)

    @classmethod
    def git(cls, *args, data=None):
        return subprocess.run(["git", *args], cwd=cls.repo, env=cls.env, input=data,
                              check=True, capture_output=True).stdout

    def setUp(self):
        self.git("read-tree", "--reset", self.base)
        self.selection, self.fragment = self.build_candidate()

    def stage(self, file, raw, mode="100644"):
        blob = self.git("hash-object", "-w", "--stdin", data=raw).decode().strip()
        self.git("update-index", "--add", "--cacheinfo", f"{mode},{blob},{file}")
        return blob

    def tree(self):
        return self.git("write-tree").decode().strip()

    def build_candidate(self):
        source_file = "src/scope_probe.rs"
        spec_file = "verification/soundness/scope-probe.md"
        fixture_file = "tests/fixtures/scope-probe.tsv"
        test_file = "tests/scope_probe.rs"
        oracle_file = "verification/scope_probe_reference.py"
        files = {
            "Cargo.toml": self.floor.read("Cargo.toml")
                .replace(b'"riemann-encabulator"', b'"riemann-encabulator-2"')
                .replace(b"1.0.0-rc.1", b"2.0.0-rc.1")
                .replace(b"publish = false", b'publish = ["crates-io"]')
                + b'\n[lib]\nname = "riemann_encabulator"\n',
            "src/lib.rs": self.floor.read("src/lib.rs") + b"\npub mod scope_probe;\n",
            source_file: b"pub fn double(n: u8) -> Option<u8> { n.checked_mul(2) }\n",
            spec_file: b"# Checked doubling\n\nFor a `u8`, return twice the input when it fits.\n",
            fixture_file: b"REF-SCOPE-PROBE\t12\t24\n",
            test_file: b"#[test]\nfn probe() {}\n#[test]\nfn overflow() {}\n",
            oracle_file: b"def double(n):\n    return 2 * n if n <= 127 else None\n",
        }
        blobs = {name: self.stage(name, raw) for name, raw in files.items()}
        module = {
            "id": MODULE, "path": source_file, "state": "implemented", "depends_on": [],
            "description": "Test-only scope qualification example.",
        }
        contract = dict(json.loads(self.floor.read(scope.registry("module_contracts")))["contracts"][0])
        contract.update({
            "id": CONTRACT, "module_id": MODULE, "rust_symbol": SYMBOL, "spec_path": spec_file,
            "spec_locator": "Checked doubling", "domain": "A u8 integer", "claim": "Checked doubling",
            "representation": "A u8 integer", "errors": "Overflow returns None",
            "reference_cases": [{
                "id": "REF-SCOPE-PROBE", "state": "implemented", "fixture_paths": [fixture_file],
                "reference_path": oracle_file, "reference_case": "REF-SCOPE-PROBE",
                "rust_test_path": test_file, "rust_test_name": "probe", "expected": "24",
            }],
        })
        source = {
            "id": SOURCE, "kind": "research_record", "repo": scope.REPOSITORY, "commit": scope.INITIAL,
            "path": spec_file, "blob_sha1": blobs[spec_file], "locator": "Checked doubling", "declaration": None,
        }
        binding = {
            "contract_id": CONTRACT, "relation": "SUPPORT", "anchors": [{"source_id": SOURCE, "role": "context"}],
            "rationale": "Explicit bounded arithmetic argument.", "bridge_obligations": [],
        }
        scope_digest = scope.SHA256(self.floor.read(scope.RELEASE_SCOPE))
        selection = {
            "schema_version": 1, "scope_epoch": "production-1", "status": "PROPOSED",
            "candidate_version": "2.0.0-rc.1",
            "base": {"commit": scope.INITIAL, "tree": self.base, "scope_sha256": scope_digest},
        }
        fragment = {
            "schema_version": 1, "scope_epoch": "production-1", "package_id": "scope-probe",
            "base_scope_digest": scope_digest, "prerequisites": [],
            "registries": {
                "module_contracts": {"modules": [module], "contracts": [contract]},
                "theorem_map": {"sources": [source], "bindings": [binding]},
                "api_inventory": {"files": {
                    "src/lib.rs": {"blob_sha1": blobs["src/lib.rs"], "module_id": "mod:LIB"},
                    source_file: {"blob_sha1": blobs[source_file], "module_id": MODULE},
                }, "items": [{"path": source_file, "kind": "function", "symbol": SYMBOL,
                              "module_id": MODULE, "contract_id": CONTRACT}]},
                "compiler_api_contract": {"functions": {SYMBOL: {
                    "inputs": ["u8"], "output": "Option<u8>", "is_const": False,
                }}},
                "counterexamples": {"controls": [{
                    "id": "ev:SCOPE-PROBE-OVERFLOW", "contract_id": CONTRACT, "gate_id": "gate:NEGATIVE-CONTROLS",
                    "state": "implemented", "description": "Reject an overflowing multiplication.", "expected": "None",
                    "test_path": test_file, "test_name": "overflow", "fixture_paths": [fixture_file],
                }]},
            },
            "recipes": [], "package_additions": [source_file, test_file, fixture_file],
            "protected_paths": [{
                "path": file, "old_blob": self.floor.files.get(file, (None, None))[1],
                "new_blob": blobs[file], "contracts": [CONTRACT], "rationale": "Scope proof or integration.",
            } for file in sorted(files) if file.startswith(scope.PROTECTED_ROOTS)],
            "source_authority": {SOURCE: "NEW_LOCAL_JUSTIFICATION"},
            "profile_ids": ["fixed-width"], "algorithm_ids": ["checked-double"], "exclusion_removals": [],
        }
        return selection, fragment

    def select(self):
        raw = scope.CANONICAL(self.fragment)
        self.stage(FRAGMENT, raw)
        self.selection["fragments"] = [{"id": "scope-probe", "path": FRAGMENT, "sha256": scope.SHA256(raw)}]
        self.stage(scope.SELECTION, scope.CANONICAL(self.selection))

    def generate(self):
        self.select()
        return scope.materialize(self.repo, self.tree(), scope.INITIAL)[0]

    def complete(self):
        expected = self.generate()
        for file, raw in expected.items():
            self.stage(file, raw)
        tree = self.tree()
        proposal = scope.proposal(self.repo, tree, scope.INITIAL)
        return tree, proposal

    def approval(self, candidate):
        return scope.CANONICAL({
            "schema_version": 1, "review_ref": "test only", "trusted_verifier_sha256": scope.verifier_digests(),
            "expected": candidate,
        })

    def test_exact_generation_and_external_expectation(self):
        tree, candidate = self.complete()
        self.assertEqual(candidate, scope.proposal(self.repo, tree, scope.INITIAL))
        data = candidate["membership"]
        self.assertEqual([len(data[key]) for key in ("contracts", "api", "cases", "controls", "recipes")],
                         [64, 162, 280, 66, 18])
        self.assertEqual(data["source_authority"], {SOURCE: "NEW_LOCAL_JUSTIFICATION"})
        self.assertEqual(candidate["candidate_tree"], tree)
        self.assertEqual(candidate["graph_sha256"], scope.SHA256(scope.CANONICAL(candidate["graph"])))
        self.assertIn([CONTRACT, "REF-SCOPE-PROBE"], candidate["graph"]["edges"]["contract_case"])
        raw = self.approval(candidate)
        admitted = scope.validate(self.repo, tree, scope.INITIAL, raw, scope.SHA256(raw))
        self.assertFalse(admitted["release_authorized"])

    def test_candidate_cannot_self_approve(self):
        self.selection["status"] = "APPROVED"
        with self.assertRaisesRegex(ValueError, "cannot establish its own approval"):
            self.generate()

    def test_prepare_binds_only_authored_fragment_objects(self):
        self.select()
        result = scope.prepare(self.repo, self.tree(), scope.INITIAL, ["scope-probe"])
        self.assertEqual(result, self.selection)
        with self.assertRaisesRegex(ValueError, "missing tree path"):
            scope.prepare(self.repo, self.tree(), scope.INITIAL, ["untracked"])

    def test_simultaneous_candidate_and_expectation_mutation(self):
        _, candidate = self.complete()
        trusted = self.approval(candidate)
        self.stage("verification/production_scope.py", b"# altered generator\n")
        self.stage("verification/candidate-receipt.json", b'{"approval":"forged"}\n')
        changed_tree = self.tree()
        changed = scope.proposal(self.repo, changed_tree, scope.INITIAL)
        forged = self.approval(changed)
        with self.assertRaisesRegex(ValueError, "approval digest mismatch"):
            scope.validate(self.repo, changed_tree, scope.INITIAL, forged, scope.SHA256(trusted))
        with self.assertRaisesRegex(ValueError, "independently pinned expected scope"):
            scope.validate(self.repo, changed_tree, scope.INITIAL, trusted, scope.SHA256(trusted))

    def test_an_inherited_contract_cannot_be_redefined(self):
        inherited = json.loads(self.floor.read(scope.registry("module_contracts")))["contracts"][0]
        self.fragment["registries"]["module_contracts"]["contracts"].append(inherited)
        with self.assertRaisesRegex(ValueError, "redefine existing module_contracts.contracts"):
            self.generate()

    def test_summary_errata_only_update_the_five_pinned_fields(self):
        root = Path(__file__).resolve().parents[1]
        selection = json.loads((root / scope.SELECTION).read_bytes())
        fragment = json.loads((root / scope.PREFIX / "math-review-corrections.json").read_bytes())
        changes = fragment["registries"]["module_contracts"]["summary_errata"]
        original = json.loads(self.git("show", selection["base"]["commit"] + ":" +
                                       scope.registry("module_contracts")))["contracts"]
        candidate = original.copy()
        scope.apply_summary_errata(candidate, changes)
        actual = {(before["id"], key) for before, after in zip(original, candidate, strict=True)
                  for key in before if before[key] != after[key]}
        self.assertEqual(actual, {
            ("ctr:P23B-SIGNED-GAP-BUDGET", "domain"),
            ("ctr:P23B-SIGNED-GAP-BUDGET", "errors"),
            ("ctr:X05-CAUCHY-COEFFICIENT", "domain"),
            ("ctr:X08-COMPLETE-BLIND-KERNEL", "domain"),
            ("ctr:X08-COMPLETE-BLIND-KERNEL", "claim"),
        })
        rows = {r["id"]: r for r in candidate}
        self.assertIn("holomorphic on a neighborhood", rows["ctr:X05-CAUCHY-COEFFICIENT"]["domain"])
        self.assertIn("cannot be detected", rows["ctr:P23B-SIGNED-GAP-BUDGET"]["errors"])
        self.assertIn("undecided", rows["ctr:X08-COMPLETE-BLIND-KERNEL"]["domain"])
        with self.assertRaisesRegex(ValueError, "stale contract summary"):
            scope.apply_summary_errata(candidate, changes)
        for change in (dict(field="required_gates"), dict(id=original[0]["id"]),
                       dict(replacement="unreviewed rewrite")):
            with self.assertRaisesRegex(ValueError, "unexpected contract summary"):
                scope.apply_summary_errata(original.copy(), [dict(changes[0], **change), *changes[1:]])

    def test_production_procedures_require_the_exact_transition_and_real_targets(self):
        from copy import deepcopy
        root = Path(__file__).resolve().parents[1]
        base = json.loads((root / scope.SELECTION).read_bytes())["base"]["commit"]
        name = scope.registry("acceptance_gates")
        original = json.loads(self.git("show", base+":"+name))
        frozen = deepcopy(original)
        revision = json.loads((root / scope.PREFIX / "production-procedures.json").read_bytes()
                              )["registries"]["acceptance_gates"]["production_procedures"]

        class Files:
            def read(self, path):
                return (root / path).read_bytes()

        updated = scope.production_procedures(original, revision, Files())
        self.assertEqual(updated, json.loads((root / name).read_bytes()))
        self.assertEqual(original, frozen)
        self.assertEqual(updated["release_gates"], original["release_gates"])
        for category in ("checks", "gates"):
            review = lambda g: [x for x in g[category] if x["kind"] == "review"]
            self.assertEqual(review(updated), review(original))
        self.assertEqual(len(revision["checks"]), 23)
        self.assertIn("HOST-RECONCILIATION", revision["current_ci"]["check_ids"])
        self.assertNotIn("MACOS-TEST", revision["current_ci"]["check_ids"])
        with self.assertRaisesRegex(ValueError, "predecessor"):
            scope.production_procedures(updated, revision, Files())
        for field in ("procedure_path", "procedure_locator", "description", "id"):
            changed = deepcopy(revision)
            changed["checks"][0][field] = "unreviewed"
            with self.assertRaisesRegex(ValueError, "procedure revision"):
                scope.production_procedures(original, changed, Files())
        changed = deepcopy(revision)
        changed["current_ci"]["check_ids"].remove("WINDOWS-TEST")
        with self.assertRaisesRegex(ValueError, "procedure revision"):
            scope.production_procedures(original, changed, Files())
        with self.assertRaisesRegex(ValueError, "missing production procedure"):
            scope.production_procedures(original, revision, type("Missing", (), {"read": lambda *args: b""})())

    def test_generated_registries_cannot_be_hand_edited(self):
        self.complete()
        self.stage(scope.registry("api_inventory"), b"{}\n")
        with self.assertRaisesRegex(ValueError, "registry differs from generated expectation"):
            scope.proposal(self.repo, self.tree(), scope.INITIAL)

    def test_unreviewed_protected_file_edit(self):
        self.stage("tests/regression.rs", b"// unexpected edit\n")
        with self.assertRaisesRegex(ValueError, "protected path ledger is incomplete"):
            self.generate()

    def test_added_package_payload_must_be_named(self):
        self.stage("tests/fixtures/undeclared.tsv", b"extra file\n")
        with self.assertRaisesRegex(ValueError, "package path additions"):
            self.generate()

    def test_candidate_cannot_publish_under_the_historical_name_or_another_registry(self):
        manifest = scope.Tree(self.repo, self.tree()).read("Cargo.toml")
        for old, new in ((b'"riemann-encabulator-2"', b'"riemann-encabulator"'),
                         (b'["crates-io"]', b'["other"]'),
                         (b'"riemann_encabulator"', b'"changed_lib"')):
            with self.subTest(change=new):
                self.stage("Cargo.toml", manifest.replace(old, new))
                with self.assertRaisesRegex(ValueError, "successor package"):
                    scope.prepare(self.repo, self.tree(), scope.INITIAL, ["scope-probe"])

    def test_stale_base_digest(self):
        self.selection["base"]["scope_sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "different or stale base"):
            self.generate()

    def test_base_cannot_hide_changes_to_inherited_protected_files(self):
        self.git("read-tree", "--reset", self.base)
        self.stage("tests/regression.rs", b"// changed before the production proposal\n")
        base_tree = self.tree()
        stale = self.git("-c", "user.name=Scope test", "-c", "user.email=scope@example.test",
                         "commit-tree", base_tree, "-p", scope.INITIAL,
                         data=b"Changed predecessor\n").decode().strip()
        self.selection, self.fragment = self.build_candidate()
        self.selection["base"].update(commit=stale, tree=base_tree)
        self.select()
        with self.assertRaisesRegex(ValueError, "base changes protected files before"):
            scope.materialize(self.repo, self.tree(), stale)

    def test_cyclic_fragments(self):
        self.fragment["prerequisites"] = ["scope-probe"]
        with self.assertRaisesRegex(ValueError, "cyclic fragment prerequisites"):
            self.generate()

    def test_wrong_formal_authority(self):
        self.fragment["source_authority"][SOURCE] = "FORMAL_SOURCE"
        with self.assertRaisesRegex(ValueError, "wrong authority"):
            self.generate()

    def test_local_justification_must_match_exact_candidate_blob(self):
        self.fragment["registries"]["theorem_map"]["sources"][0]["blob_sha1"] = "0" * 40
        with self.assertRaisesRegex(ValueError, "local justification differs"):
            self.generate()

    def test_pinned_verifier_identity(self):
        tree, candidate = self.complete()
        raw = self.approval(candidate)
        data = json.loads(raw)
        data["trusted_verifier_sha256"]["verification/production_scope.py"] = "0" * 64
        altered = scope.CANONICAL(data)
        with self.assertRaisesRegex(ValueError, "trusted verifier digest mismatch"):
            scope.validate(self.repo, tree, scope.INITIAL, altered, scope.SHA256(altered))


if __name__ == "__main__":
    unittest.main()
