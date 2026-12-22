"""Controls for source pins, raw receipts, and technical review authority."""

from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest import mock

import check_api
import check_compiler_api as compiler
import production_qualification as runner
import production_review as review
import qualification_support as qualification


class ReviewControls(unittest.TestCase):
    def test_external_source_object_binds_exact_commit_path_and_blob(self):
        with tempfile.TemporaryDirectory() as name:
            repo = Path(name)
            env = runner.launch_env()

            def git(*args):
                return subprocess.check_output(["git", *args], cwd=repo, env=env, stderr=subprocess.PIPE)

            git("init", "-q")
            raw = b"A mathematical source fixture.\n"
            (repo / "source.md").write_bytes(raw)
            git("add", "source.md")
            git("-c", "user.name=Review Fixture", "-c", "user.email=fixture@example.invalid", "commit", "-qm", "source")
            commit = git("rev-parse", "HEAD").decode().strip()
            row = {"id": "fixture", "commit": commit, "path": "source.md", "blob_sha1": check_api.blob_sha(raw)}
            self.assertEqual(review.external_source(repo, row, env), qualification.sha256(raw))
            with mock.patch.object(review, "git_bytes", wraps=review.git_bytes) as git_queries:
                sources = review.external_sources(repo, [row, {**row, "id": "another-declaration"}], env)
                self.assertEqual(sources, {(commit, "source.md"): qualification.sha256(raw)})
                self.assertEqual(git_queries.call_count, 2)
            tree = git("rev-parse", "HEAD^{tree}").decode().strip()
            with self.assertRaisesRegex(ValueError, "source pin is not a commit"):
                review.external_source(repo, {**row, "commit": tree}, env)
            (repo / "source.md").write_bytes(b"a different working-copy file")
            self.assertEqual(review.external_source(repo, row, env), qualification.sha256(raw))
            with self.assertRaisesRegex(ValueError, "source blob mismatch"):
                review.external_source(repo, {**row, "blob_sha1": "0" * 40}, env)
            with self.assertRaisesRegex(ValueError, "source path missing"):
                review.external_source(repo, {**row, "path": "not-found.md"}, env)

    def test_source_rows_never_attest_a_missing_clone(self):
        row = {"id": "fixture", "kind": "paper", "path": "example.md", "repo": "example/source", "commit": "1" * 40,
               "blob_sha1": "2" * 40, "declaration": None, "locator": "fixture"}
        membership = {"sources": [row], "source_authority": {"fixture": "PAPER_DERIVATION"}}
        result = review.inspect_sources(None, {"membership": membership}, {}, {})
        self.assertEqual(result[0]["status"], "SOURCE_CLONE_REQUIRED")
        self.assertIsNone(result[0]["sha256"])

    def test_raw_test_receipt_is_reparsed(self):
        raw = "\nrunning 1 test\ntest owner ... RUST_REFERENCE_CASE REF-X: PASS\nok\n" + (
            "\ntest result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.00s\n"
        )
        path = "tests/fixture.rs"
        row = {"path": path, "tests": ["owner"], "stdout": raw, "stdout_sha256": qualification.sha256(raw.encode())}
        plan = {path: {"owner": {"REF-X"}}}
        review.replay_targets([row], [path], plan)
        changed = raw.replace("owner", "other_test")
        with self.assertRaisesRegex(ValueError, "raw stdout digest"):
            review.replay_targets([{**row, "stdout": changed}], [path], plan)
        with self.assertRaisesRegex(ValueError, "missing mapped test"):
            review.replay_targets([{**row, "stdout": changed, "stdout_sha256": qualification.sha256(changed.encode())}],
                                  [path], plan)
        with self.assertRaisesRegex(ValueError, "test target membership"):
            review.replay_targets([row, row], [path], plan)

    def test_missing_host_and_wrong_stable_pin(self):
        with self.assertRaisesRegex(ValueError, "exact Linux, macOS and Windows"):
            review.reconcile(None, None, None, None, None, {"linux": None})
        commit, date = runner.RUST_RELEASES["1.100.1"]
        observed = f"rustc 1.100.1 ({commit[:9]} {date})\nbinary: rustc\ncommit-hash: {commit}\n" + (
            f"commit-date: {date}\nhost: x86_64-unknown-linux-gnu\nrelease: 1.100.1\n"
        )
        runner.validate_rustc(observed, "linux")
        with self.assertRaisesRegex(ValueError, "wrong stable rustc host"):
            runner.validate_rustc(observed, "windows")
        with self.assertRaisesRegex(ValueError, "wrong pinned stable rustc identity"):
            runner.validate_rustc(observed.replace(commit, "1" * 40), "linux")

    def test_command_and_archive_inventory_require_exact_entries(self):
        record = {"argv": runner.cargo("test", ["--doc"]), "stdout_sha256": "1" * 64, "stderr_sha256": "2" * 64}
        review.command_steps([record], [record["argv"]])
        with self.assertRaisesRegex(ValueError, "wrong ordered command receipt"):
            review.command_steps([], [record["argv"]])
        paths = ["Cargo.toml"]
        package = {"paths": paths, "archive_paths": [".cargo_vcs_info.json", "Cargo.toml", "Cargo.toml.orig"],
                   "sha256": "3" * 64, "size_bytes": 23}
        self.assertEqual(review.report_package({"package": package}, paths), ("3" * 64, 23))
        with self.assertRaisesRegex(ValueError, "wrong package receipt"):
            review.report_package({"package": {**package, "size_bytes": 16 * 1024 * 1024 + 1}}, paths)
        with self.assertRaisesRegex(ValueError, "package inventory mismatch"):
            review.report_package({"package": {**package, "archive_paths": [*package["archive_paths"], "surprise.rs"]}}, paths)

    def test_production_compiler_size_limit_leaves_legacy_unchanged(self):
        doc = b'{"format_version":42,"includes_private":false}'
        with mock.patch.object(compiler, "MAX_RUSTDOC_BYTES", len(doc) - 1):
            with self.assertRaisesRegex(ValueError, "oversized"):
                compiler.parse_rustdoc(doc)
            self.assertEqual(compiler.parse_rustdoc(doc, production=True)["format_version"], 42)

    def test_rustdoc_reader_uses_a_bounded_read(self):
        stream = mock.mock_open(read_data=b"0123456789")
        path = mock.Mock(open=stream)
        with mock.patch.object(compiler, "MAX_RUSTDOC_BYTES", 4):
            with self.assertRaisesRegex(ValueError, "oversized"):
                compiler.read_rustdoc(path)
            stream().read.assert_called_once_with(5)


if __name__ == "__main__":
    unittest.main(verbosity=2)
