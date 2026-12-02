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
