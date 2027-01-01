"""Regression controls for research manifests and the finite core package."""
import json
import subprocess
import unittest
from unittest.mock import patch

import check_policy as policy
from release_identity import MANIFEST


class SourceInventory(unittest.TestCase):
    def check(self, files, package=("Cargo.toml",)):
        policy.check_source_inventory(policy.ROOT, set(files), set(package))

    def test_tracked_manifests_and_release_inventory(self):
        files = policy.inventory()
        self.check(files)
        release = policy.ROOT / MANIFEST
        packages = json.loads(release.read_bytes())["packages"]
        self.assertEqual(len(packages), 12)
        self.assertFalse(any(row["manifest"].startswith("research/") for row in packages))

    def test_mcp_generator_stays_private_and_pinned(self):
        manifest = "companions/mcp/native/Cargo.toml"
        generator = "companions/mcp/native/build.rs"
        files = ["Cargo.toml", manifest, generator]
        self.check(files)
        with self.assertRaisesRegex(ValueError, "in the core package"):
            self.check(files, files)
        with self.assertRaisesRegex(ValueError, "unexpected build.rs"):
            self.check(["Cargo.toml", generator])
        for extra in ("build.rs", "companions/mcp/build.rs", "companions/mcp/native/sub/build.rs"):
            with self.assertRaisesRegex(ValueError, "unexpected build.rs"):
                self.check(files + [extra])
        with patch.object(policy.Path, "read_bytes", return_value=b"changed generator"):
            with self.assertRaisesRegex(ValueError, "unreviewed MCP"):
                self.check(files)

    def test_solver_is_private_and_never_part_of_the_core(self):
        manifest = "companions/solver/Cargo.toml"
        files = ["Cargo.toml",manifest]
        self.check(files)
        with self.assertRaisesRegex(ValueError, "in the core package"):
            self.check(files, files)
        with self.assertRaisesRegex(ValueError, "unexpected build.rs"):
            self.check(files + ["companions/solver/build.rs"])
        public = (policy.ROOT / manifest).read_text().replace("publish = false", "publish = true")
        with patch.object(policy.Path, "read_text", return_value=public):
            with self.assertRaisesRegex(ValueError, "unpublished solver"):
                self.check(files)

    def test_accumulation_manifests_are_standalone(self):
        for crate in ("engine", "native/profiles/arbitrary-precision", "rep/core"):
            prefix = f"research/accumulation/{crate}/"
            manifest = prefix + "Cargo.toml"
            files = ["Cargo.toml", manifest]
            with self.subTest(crate=crate):
                self.assertIn(manifest, policy.inventory())
                self.check(files)
                with self.assertRaisesRegex(ValueError, "in the core package"):
                    self.check(files, files)
                with self.assertRaisesRegex(ValueError, "unexpected companion"):
                    self.check(files + [prefix + "nested/Cargo.toml"])
                with self.assertRaisesRegex(ValueError, "unexpected build.rs"):
                    self.check(files + [prefix + "build.rs"])

    def test_unreviewed_manifests_are_named(self):
        for path in ("research/extra/Cargo.toml", "research/autonomous/core/nested/Cargo.toml",
                     "companions/extra/Cargo.toml", "unknown/Cargo.toml"):
            with self.subTest(path=path), self.assertRaisesRegex(ValueError, "unexpected companion") as failure:
                self.check(["Cargo.toml", path])
            self.assertIn(path, str(failure.exception))

    def test_non_core_files_cannot_enter_reviewed_package(self):
        for path in ("research/autonomous/core/Cargo.toml", "research/example.rs",
                     "companions/proof-verifier/src/lib.rs", "profiles/example.rs"):
            files = ["Cargo.toml", path]
            with self.subTest(path=path), self.assertRaisesRegex(ValueError, "in the core package"):
                self.check(files, files)

    def test_root_tracking_and_build_script_guards(self):
        with self.assertRaisesRegex(ValueError, "missing root"):
            self.check(["README.md"], ["README.md"])
        with self.assertRaisesRegex(ValueError, "untracked"):
            self.check(["Cargo.toml"], ["Cargo.toml", "missing.rs"])
        with self.assertRaisesRegex(ValueError, "unexpected build.rs"):
            self.check(["Cargo.toml", "research/autonomous/core/build.rs"])

    def test_legacy_inventory_still_requires_a_single_manifest(self):
        files = {"Cargo.toml", "research/autonomous/core/Cargo.toml"}
        with patch.object(policy.documentation, "package_paths"), self.assertRaisesRegex(ValueError, "single manifest"):
            policy.check_source_inventory(policy.ROOT, files, None)

    def test_standalone_cargo_must_match_the_pin(self):
        def direct(tool, **kwargs):
            return None if tool == "rustup" else "/tools/" + tool

        with patch.object(policy.shutil, "which", side_effect=direct), \
                patch.object(policy.subprocess, "run", return_value=subprocess.CompletedProcess(
                    [], 0, stdout="cargo 1.85.0 (incorrect)")) as run:
            with self.assertRaisesRegex(ValueError, "expected cargo 1.100.1"):
                policy.command("cargo", "+1.100.1", "metadata")
            self.assertEqual(run.call_args.args[0], ("/tools/cargo", "--version"))
            self.assertEqual(run.call_count, 1)

    def test_rustup_build_error_does_not_retry_unpinned(self):
        with patch.object(policy.shutil, "which", return_value="/tools/rustup"), \
                patch.object(policy.subprocess, "run", return_value=subprocess.CompletedProcess(
                    [], 1, stderr="pinned build failed")) as run:
            with self.assertRaisesRegex(ValueError, "pinned build failed"):
                policy.command("cargo", "+1.100.1", "package")
            self.assertEqual(run.call_args.args[0], ("cargo", "+1.100.1", "package"))
            self.assertEqual(run.call_count, 1)


if __name__ == "__main__":
    unittest.main()
