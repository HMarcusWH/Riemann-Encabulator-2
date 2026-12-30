"""Fail-closed controls for the production launcher and scoped adapters."""

from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest import mock

import check_api
import check_compiler_api as compiler
import production_qualification as runner


class ProductionQualificationControls(unittest.TestCase):
    def test_macos_release_requires_the_approved_native_compiler(self):
        pin, date = runner.RUST_RELEASES["1.100.1"]
        native = (f"rustc 1.100.1 ({pin[:9]} {date})\nbinary: rustc\ncommit-hash: {pin}\n"
                  f"commit-date: {date}\nrelease: 1.100.1\nhost: aarch64-apple-darwin\n")
        runner.validate_rustc(native, "macos")
        for changed in (native.replace("aarch64", "x86_64"), native + "host: x86_64-apple-darwin\n",
                        native.replace("apple-darwin", "unknown-linux-gnu")):
            with self.assertRaises(ValueError):
                runner.validate_rustc(changed, "macos")

    def test_external_probe_coverage_checks_each_selected_identity_once(self):
        api = {"items": [{"kind": "function", "symbol": "crate::f"},
                         {"kind": "method", "symbol": "crate::T::m"},
                         {"kind": "trait", "symbol": "crate::T [Clone]"}]}
        probes = ("    // API_SIGNATURE crate::f\n"
                  "    // API_SIGNATURE crate::T::m\n"
                  "    // API_TRAIT crate::T [Clone]\n")
        self.assertEqual(runner.probe_inventory(probes, api),
                         {"signature": ["crate::T::m", "crate::f"], "trait": ["crate::T [Clone]"]})
        for changed in (probes.replace("crate::f", "crate::T::m"),
                        probes.replace("API_TRAIT", "API_SIGNATURE"),
                        probes + "    // API_TRAIT crate::T [Clone]\n"):
            with self.subTest(probes=changed), self.assertRaisesRegex(ValueError, "probe coverage differs"):
                runner.probe_inventory(changed, api)

    def test_external_approval_location_and_digest(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name).resolve()
            repo = root / "checkout"
            repo.mkdir()
            raw = b"test approval fixture\n"
            approval = root / "approval.json"
            approval.write_bytes(raw)
            digest = runner.sha256(raw)
            self.assertEqual(runner.load_approval(approval, digest, repo), raw)
            with self.assertRaisesRegex(ValueError, "digest mismatch"):
                runner.load_approval(approval, "0" * 64, repo)
            internal = repo / "approval.json"
            approval.rename(internal)
            with self.assertRaisesRegex(ValueError, "outside"):
                runner.load_approval(internal, digest, repo)

    def test_rejected_scope_never_materializes_candidate(self):
        tree = "a" * 40
        base = "b" * 40
        sha = "c" * 64
        validator = mock.Mock(side_effect=ValueError("rejected test fixture"))
        candidate = "d" * 40
        with mock.patch.object(runner, "verifier_identity"), \
             mock.patch.object(runner, "candidate_identity", return_value=tree), \
             mock.patch.object(runner, "load_approval", return_value=b"approval"), \
             mock.patch.object(runner, "worktree") as checkout, \
             mock.patch.dict(sys.modules, {"production_scope": SimpleNamespace(validate=validator)}):
            with self.assertRaisesRegex(ValueError, "rejected test fixture"):
                runner.qualify(Path.cwd(), candidate, base, Path("external"), sha, "e" * 40, "linux")
        validator.assert_called_once_with(Path.cwd(), tree, base, b"approval", sha)
        checkout.assert_not_called()

    def test_production_public_source_forms(self):
        source = b"""#[derive(Clone)]
pub struct Number(Inner);

#[derive(Clone)]
struct Inner;

pub(crate) fn same_module_only(value: Number) -> Number {
    value
}

impl From<i8> for Number {
    fn from(_: i8) -> Self {
        todo!()
    }
}

impl Number {
    pub fn get<'a>(self, values: &'a [Self]) -> &'a Self {
        &values[0]
    }
}
"""
        path = "src/number.rs"
        prefix = "riemann_encabulator::number::"
        expected = {"struct|" + prefix + "Number", "trait|" + prefix + "Number [Clone]",
                    "trait|" + prefix + "Number [From<i8>]", "method|" + prefix + "Number::get"}
        self.assertEqual(check_api.scan(path, source, production=True), expected)
        with self.assertRaises(ValueError):
            check_api.scan(path, source)
        public = source.replace(b"pub(crate) fn", b"pub fn")
        self.assertEqual(check_api.scan(path, public, production=True) - expected,
                         {"function|" + prefix + "same_module_only"})

    def test_inline_enum_fields_use_the_selected_variant(self):
        source = b"""pub enum Shape<'a> {
    Point { row: usize, column: usize },
    Vector { entries: &'a [Rational128] },
}
"""
        prefix = "riemann_encabulator::grid::Shape"
        self.assertEqual(check_api.scan("src/grid.rs", source, production=True), {
            "enum|" + prefix,
            "variant|" + prefix + "::Point",
            "field|" + prefix + "::Point::row",
            "field|" + prefix + "::Point::column",
            "variant|" + prefix + "::Vector",
            "field|" + prefix + "::Vector::entries",
        })

    def test_private_arithmetic_source_requires_reviewed_blob_and_module_binding(self):
        private = "src/arithmetic/rational128.rs"
        sources = {
            "src/lib.rs": b"pub mod wide;\n",
            "src/wide.rs": b'#[path = "arithmetic/rational128.rs"]\nmod rational128;\n',
            private: b"pub type Checked<T> = Result<T, Error>;\n",
        }
        ids = {"src/lib.rs": "mod:ROOT", "src/wide.rs": "mod:WIDE", private: "mod:WIDE-SCALAR-KERNEL"}
        inventory = {
            "schema_version": 1, "review_basis": "a" * 40, "authority": "fixture",
            "files": {p: {"blob_sha1": check_api.blob_sha(raw), "module_id": ids[p]}
                      for p, raw in sources.items()},
            "items": [{"path": "src/lib.rs", "kind": "module", "symbol": "riemann_encabulator::wide",
                       "module_id": "mod:WIDE", "contract_id": None}],
        }
        registry = {"modules": [{"id": ids[p], "state": "implemented", "path": p} for p in sources],
                    "contracts": []}
        self.assertEqual(check_api.validate(inventory, registry, sources, production=True), (1, 0))
        with self.assertRaisesRegex(ValueError, "stale reviewed bytes"):
            check_api.validate(inventory, registry, {**sources, private: b""}, production=True)
        sources["src/wide.rs"] = sources["src/wide.rs"].replace(b"mod rational128", b"pub mod rational128")
        inventory["files"]["src/wide.rs"]["blob_sha1"] = check_api.blob_sha(sources["src/wide.rs"])
        with self.assertRaisesRegex(ValueError, "private arithmetic module binding changed"):
            check_api.validate(inventory, registry, sources, production=True)

    def test_reviewed_nominal_types_only(self):
        x = "riemann_encabulator::number::Number"
        y = "riemann_encabulator::other::Number"
        inventory = {"items": [{"kind": "struct", "symbol": x}]}
        self.assertEqual(compiler.approved_nominal_paths(inventory)[x], "Number")
        self.assertNotIn(y, compiler.approved_nominal_paths(inventory))
        inventory["items"].append({"kind": "enum", "symbol": y})
        with self.assertRaisesRegex(ValueError, "ambiguous"):
            compiler.approved_nominal_paths(inventory)


if __name__ == "__main__":
    unittest.main(verbosity=2)
