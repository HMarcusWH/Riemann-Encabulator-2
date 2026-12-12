"""Exercise the strict inherited selection and registry generation controls."""

import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest import mock

import generate_scope as scope


ROOT = Path(__file__).resolve().parents[1]


class GitBatchTests(unittest.TestCase):
    def test_binary_frames_retain_only_requested_bytes_under_the_cap(self):
        raw = b"\x00\xff\n" + b"a" * 131_072
        oid = subprocess.check_output(["git", "hash-object", "--stdin", "-w"],
                                      cwd=self.repo, input=raw).decode().strip()
        with mock.patch.object(scope, "git", side_effect=AssertionError("unbatched read")):
            verified = scope.batch_blobs(self.repo, [oid, oid], retain=[oid], retention_limit=len(raw) - 1)
            self.assertEqual(verified, {oid: (None, scope.sha256(raw))})
            self.assertEqual(scope.batch_blobs(self.repo, [oid], retain=[oid])[oid][0], raw)

    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.repo = Path(work.name)
        scope.git(self.repo, "init", "-q")

    def test_missing_truncated_wrong_and_trailing_frames(self):
        oid = "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391"
        header = oid.encode("ascii")
        for frame, error in (
            (header + b" missing\n", "unexpected Git blob header"),
            (header + b" tree 0\n\n", "unexpected Git blob header"),
            (header + b" blob 10\nabc", "truncated Git blob frame"),
            (header + b" blob 1\na\n", "invalid Git blob frame"),
            (header + b" blob 0\n\nextra", "trailing Git object data"),
        ):
            def fake_git(*_, stdout, **kwargs):
                stdout.write(frame)
                return mock.Mock(returncode=0)

            with self.subTest(frame=frame), mock.patch.object(scope.subprocess, "run", fake_git):
                with self.assertRaisesRegex(ValueError, error):
                    scope.batch_blobs(self.repo, [oid])


class ScopeGenerationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory(prefix="encabulator-generated-scope-")
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name) / "candidate"
        scope.git(ROOT, "clone", "--quiet", "--shared", "--no-checkout", str(ROOT), str(cls.root))
        scope.git(cls.root, "checkout", "--quiet", "--detach", scope.BASE_COMMIT)
        for path in (scope.SELECTION_PATH, scope.FRAGMENT_PATH, scope.TRANSITION_PATH):
            target = cls.root / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes((ROOT / path).read_bytes())

    def replace(self, path, raw):
        target = self.root / path
        self.addCleanup(target.write_bytes, target.read_bytes())
        target.write_bytes(raw)

    def rewrite_json(self, path, change):
        obj = json.loads((self.root / path).read_bytes())
        change(obj)
        self.replace(path, scope.canonical(obj))
        return (self.root / path).read_bytes()

    def test_exact_pinned_registries_and_membership(self):
        raw = (self.root / scope.SELECTION_PATH).read_bytes()
        self.assertEqual(scope.validate(self.root), scope.sha256(raw))
        counts = {kind: item["count"] for kind, item in json.loads(raw)["membership"].items()}
        self.assertEqual(counts, {"api": 161, "bindings": 63, "cases": 279,
                                  "compiler_shapes": 92, "contracts": 63, "controls": 65,
                                  "recipes": 18, "sources": 31})
        self.assertEqual(set(scope.materialize(self.root)), set(scope.REGISTRY_PATHS))

    def test_reject_duplicate_keys(self):
        raw = (self.root / scope.SELECTION_PATH).read_bytes()
        self.replace(scope.SELECTION_PATH, b'{"approval":null,' + raw[1:])
        with self.assertRaisesRegex(ValueError, "duplicate JSON key 'approval'"):
            scope.validate(self.root)

    def test_reject_nonfinite_and_noncanonical_selection(self):
        path = self.root / scope.SELECTION_PATH
        raw = path.read_bytes()
        self.replace(scope.SELECTION_PATH, raw.replace(b'"approval":null', b'"approval":NaN'))
        with self.assertRaisesRegex(ValueError, "Out of range float"):
            scope.validate(self.root)
        path.write_bytes(b" " + raw)
        with self.assertRaisesRegex(ValueError, "noncanonical scope input"):
            scope.validate(self.root)

    def test_reject_forged_approval_and_reissued_fragment_digest(self):
        def add_case(obj):
            obj["delta"]["cases"].append("REF-CANDIDATE-AUTHORED")

        raw = self.rewrite_json(scope.FRAGMENT_PATH, add_case)

        def approve(obj):
            obj["approval"] = {"authority": "candidate"}
            obj["fragments"][0]["sha256"] = scope.sha256(raw)

        self.rewrite_json(scope.SELECTION_PATH, approve)
        with self.assertRaisesRegex(ValueError, "pinned inheritance proposal"):
            scope.validate(self.root)

    def test_reject_stale_base_scope_digest(self):
        self.rewrite_json(scope.FRAGMENT_PATH, lambda obj: obj.update(base_scope_digest="0" * 64))
        with self.assertRaisesRegex(ValueError, "pinned inheritance proposal"):
            scope.validate(self.root)

    def test_reject_unbound_transition(self):
        path = self.root / scope.TRANSITION_PATH
        self.replace(scope.TRANSITION_PATH, path.read_bytes() + b"\n")
        with self.assertRaisesRegex(ValueError, "pinned inheritance proposal"):
            scope.validate(self.root)

    def test_reject_case_substitution_with_same_count(self):
        def replace_case(obj):
            first = next(row for row in obj["contracts"] if row["reference_cases"])
            first["reference_cases"][0]["id"] = "REF-NEW-CASE-SAME-COUNT"

        self.rewrite_json("verification/module_contracts.json", replace_case)
        with self.assertRaisesRegex(ValueError, "generated scope bytes differ: verification/module_contracts.json"):
            scope.validate(self.root)

    def test_reject_duplicate_case_ownership(self):
        expected = scope.materialize(self.root)
        path = "verification/module_contracts.json"
        changed = json.loads(expected[path])
        first = next(row for row in changed["contracts"] if row["reference_cases"])
        first["reference_cases"].append(first["reference_cases"][0])
        expected[path] = scope.canonical(changed)
        with self.assertRaisesRegex(ValueError, "duplicate case"):
            scope.members(expected, scope.recipe_inputs(self.root))

    def test_reject_source_authority_change(self):
        def change_binding(obj):
            direct = next(row for row in obj["bindings"] if row["relation"] == "DIRECT")
            direct["relation"] = "SUPPORT"

        self.rewrite_json("verification/theorem_map.json", change_binding)
        with self.assertRaisesRegex(ValueError, "generated scope bytes differ: verification/theorem_map.json"):
            scope.validate(self.root)

    def test_reject_compiler_shape_change(self):
        def change_shape(obj):
            first = next(iter(obj["functions"].values()))
            first["output"] = "u32"

        self.rewrite_json("verification/compiler_api_contract.json", change_shape)
        with self.assertRaisesRegex(ValueError, "generated scope bytes differ: verification/compiler_api_contract.json"):
            scope.validate(self.root)

    def test_reject_recipe_owner_or_content_change(self):
        raw = (self.root / "README.md").read_bytes()
        self.replace("README.md", raw.replace(b"recipe: first-calculation", b"recipe: new-calculation"))
        with self.assertRaisesRegex(ValueError, "generated scope bytes differ: README.md"):
            scope.validate(self.root)


if __name__ == "__main__":
    unittest.main()
