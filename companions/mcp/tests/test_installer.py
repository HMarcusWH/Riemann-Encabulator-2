"""Offline checks for the public archive and prebuilt installation paths."""
from hashlib import sha256
import importlib.util
from io import BytesIO
import json
import os
from pathlib import Path
import platform
import subprocess
import tempfile
import tomllib
import unittest
from unittest.mock import patch
from zipfile import ZipFile


spec = importlib.util.spec_from_file_location("installer", Path(__file__).resolve().parents[1] / "install.py")
installer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(installer)
build_spec = importlib.util.spec_from_file_location("provision", Path(__file__).resolve().parents[1] / "full_setup.py")
setup = importlib.util.module_from_spec(build_spec)
build_spec.loader.exec_module(setup)
lean_spec = importlib.util.spec_from_file_location("lean", Path(__file__).resolve().parents[1] / "formal_setup.py")
lean = importlib.util.module_from_spec(lean_spec)
lean_spec.loader.exec_module(lean)


def archive(name):
    stream = BytesIO()
    with ZipFile(stream, "w") as z:
        z.writestr("source/" + name, b"example")
    stream.seek(0)
    return stream


class InstallTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.dest = Path(temporary.name)

    def test_build_controls_are_opt_in_and_fail_closed(self):
        env = {"RUSTFLAGS": "-Copt-level=1"}
        self.assertEqual(setup.build_flags(env, self.dest, self.dest), ([], []))
        self.assertEqual(env, {"RUSTFLAGS": "-Copt-level=1"})
        env["ENCABULATOR_REPRODUCIBLE"] = "sometimes"
        with self.assertRaisesRegex(SystemExit, "must be 0 or 1"):
            setup.build_flags(env, self.dest, self.dest)
        env["ENCABULATOR_REPRODUCIBLE"] = "1"
        with patch.object(setup.platform, "machine", return_value="aarch64"):
            with self.assertRaisesRegex(SystemExit, "x86_64"):
                setup.build_flags(env, self.dest, self.dest)
        with patch.object(setup.platform, "machine", return_value="x86_64"):
            target, flags = setup.build_flags(env, self.dest / "space here", self.dest)
        self.assertEqual(target, ["--target", "x86_64-unknown-linux-musl"])
        self.assertEqual(flags, env["CARGO_ENCODED_RUSTFLAGS"].split("\x1f"))
        self.assertIn("-Clinker=rust-lld", flags)
        source = (self.dest / "space here").resolve()
        self.assertIn(f"--remap-path-prefix={source}=/re2", flags)

    def test_private_workspaces_use_original_locks_and_profiles(self):
        import tomllib
        root = Path(__file__).resolve().parents[3]
        for module in ("companions/mcp/native", "research/accumulation/engine", "companions/proof-verifier"):
            # Exercise path handling even on hosts without symlink privileges.
            with patch.object(Path, "symlink_to", autospec=True) as link:
                path = setup.build_manifest(root, self.dest, module)
            original = tomllib.loads((root / module / "Cargo.toml").read_text(encoding="utf-8"))
            private = tomllib.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(private.get("profile"), original.get("profile"))
            self.assertEqual(private["workspace"]["default-members"], ["source/" + module])
            link.assert_called_once_with(path.parent / "source", root, target_is_directory=True)
            self.assertEqual((path.parent / "Cargo.lock").read_bytes(), (root / module / "Cargo.lock").read_bytes())

    def test_independent_comparison_rejects_changed_or_missing_programs(self):
        import sys
        spec = importlib.util.spec_from_file_location("rebuild", Path(__file__).with_name("reproducible.py"))
        rebuild = importlib.util.module_from_spec(spec)
        with patch.object(sys, "path", sys.path.copy()):
            spec.loader.exec_module(rebuild)
        a, b = self.dest / "first", self.dest / "other directory"
        for root in (a, b):
            root.mkdir()
            for name in (*setup.PROGRAMS.values(), *setup.COMMANDS):
                (root / name).write_bytes(name.encode())
        self.assertEqual(len(rebuild.compare(a, b)), 7)
        target = b / "encabulator-linear"
        target.write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "encabulator-linear"):
            rebuild.compare(a, b)
        target.unlink()
        with self.assertRaises(FileNotFoundError):
            rebuild.compare(a, b)

    def test_snapshot_preserves_top_level_engine_modules(self):
        checkout = Path(__file__).resolve().parents[3]
        root = self.dest / "source"
        # Only the root mapping matters here. Avoid copying build trees.
        with patch.object(installer.shutil, "copytree"):
            installer.snapshot(checkout, root, None)
        config = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
        self.assertEqual(config["tool"]["setuptools"]["package-dir"]["encabulator_mcp._engine"], ".")
        # Use the shipped module names, so untracked local scripts cannot
        # silently become snapshot inputs.
        self.assertEqual((root / "check_build.py").read_bytes(), (checkout / "check_build.py").read_bytes())

    def test_build_resource_and_interruption(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertEqual(setup.build_jobs(), "2")
            for bad in ("", "0", "257", "-1", "3.5", "2 ", "١"):
                os.environ["CARGO_BUILD_JOBS"] = bad
                with self.assertRaisesRegex(SystemExit, "CARGO_BUILD_JOBS"):
                    setup.build_jobs()

        for error, label in ((KeyboardInterrupt(), "interrupted"),
                             (subprocess.CalledProcessError(-9, "cargo"), "failed \\(-9\\)")):
            with patch.dict(os.environ, CARGO_BUILD_JOBS="1"), \
                    patch.object(setup.shutil, "which", return_value="cc"), \
                    patch.object(setup, "rust_tools", return_value={}), \
                    patch.object(setup.subprocess, "run", side_effect=error) as launch:
                try:
                    with self.assertRaisesRegex(SystemExit, label+".*companions/mcp/native/Cargo.toml"):
                        setup.build(self.dest, self.dest / "bin")
                except KeyboardInterrupt:
                    self.fail("build interruption omitted the command")
                command = launch.call_args.args[0]
                self.assertEqual(command[command.index("--jobs")+1], "1")
                self.assertEqual(list(self.dest.iterdir()), [])

        with patch.object(installer, "_kind_and_revision", return_value=("base", None)), \
                patch.object(installer.venv, "create", side_effect=KeyboardInterrupt):
            try:
                with self.assertRaisesRegex(SystemExit, "interrupted.*Python environment"):
                    installer.prepare(self.dest, self.dest, False, None, None)
            except KeyboardInterrupt:
                self.fail("installation interruption omitted the step")

    def test_rust_probes_never_auto_install(self):
        def probe(command, **kwargs):
            self.assertEqual(kwargs["env"]["RUSTUP_AUTO_INSTALL"], "0")
            self.assertEqual(kwargs["env"]["RUSTUP_TOOLCHAIN"], setup.RUST)
            return subprocess.CompletedProcess(command, 0, f"{command[0]} {setup.RUST} (toolchain)")
        with patch.object(setup.shutil, "which", return_value="tool"), \
                patch.object(setup.subprocess, "run", side_effect=probe), \
                patch.object(setup, "urlopen") as download:
            env = setup.rust_tools(self.dest)
            self.assertEqual(env["CARGO_TARGET_DIR"], str(self.dest / "target"))
            download.assert_not_called()

    def test_private_rust_fallback_after_probe_timeout(self):
        data = b"fixture"
        timeout = subprocess.TimeoutExpired("rustc", 30)
        with patch.object(setup.platform, "machine", return_value="x86_64"), \
                patch.object(setup.shutil, "which", return_value="tool"), \
                patch.object(setup.subprocess, "run", side_effect=[timeout, None]) as run, \
                patch.object(setup, "urlopen", side_effect=[BytesIO(sha256(data).hexdigest().encode()),
                                                         BytesIO(data)]):
            env = setup.rust_tools(self.dest)
            self.assertEqual(env["RUSTUP_HOME"], str(self.dest / "rustup"))
            self.assertEqual(env["CARGO_HOME"], str(self.dest / "cargo"))
            self.assertIn("--no-modify-path", run.call_args.args[0])

    def test_public_archive(self):
        root = self.dest / "source"
        with patch.object(installer, "urlopen", return_value=archive("research/example")) as fetch:
            installer.snapshot(None, root, None)
        fetch.assert_called_once_with(installer.MAIN, timeout=120)
        self.assertEqual((root / "research/example").read_bytes(), b"example")

    def test_reject_traversal(self):
        for i, bad in enumerate(("../outside", "/absolute", "drive:C", "nested/../../outside", "..\\out")):
            with self.subTest(path=bad), self.assertRaisesRegex(SystemExit, "Unsafe"):
                installer.extract(archive(bad), self.dest / str(i))
        self.assertFalse((self.dest / "outside").exists())

    def test_bad_manifest(self):
        for records in (None, {}, {"machine": platform.machine(), "sha256": []}, {"sha256": {}}):
            (self.dest / "bundle.json").write_text(json.dumps(records), encoding="utf-8")
            with self.subTest(records=records), self.assertRaisesRegex(SystemExit, "Invalid bundle"):
                installer.snapshot(None, self.dest / "source", self.dest.resolve())

    def test_bundle_integrity(self):
        root = self.dest / "source"
        hashes = {}
        for name in ("bin/encabulator-mcp-native", "bin/encabulator-linear", "bin/encabulator-solver", "bin/encabulator-proof-verifier",
                     "bin/sparse", "bin/accumulate", "bin/reference", "install.py", "source.zip"):
            file = self.dest / name
            file.parent.mkdir(exist_ok=True)
            data = archive("example").getvalue() if name == "source.zip" else b"file"
            file.write_bytes(data)
            hashes[name] = sha256(data).hexdigest()

        def write_manifest():
            (self.dest / "bundle.json").write_text(json.dumps(
                {"machine": platform.machine(), "sha256": hashes}), encoding="utf-8")
        write_manifest()
        installer.snapshot(None, root, self.dest.resolve())
        self.assertEqual((root / "example").read_bytes(), b"example")
        (self.dest / "bin/reference").write_bytes(b"modified")
        with self.assertRaisesRegex(SystemExit, "mismatch"):
            installer.snapshot(None, root, self.dest.resolve())
        del hashes["bin/reference"]
        write_manifest()
        with self.assertRaisesRegex(SystemExit, "missing"):
            installer.snapshot(None, root, self.dest.resolve())

    def test_revision_and_single_archive_root(self):
        with patch.object(installer, "urlopen", return_value=archive("README.md")) as fetch:
            with self.assertRaises(SystemExit):
                installer.snapshot(None, self.dest / "source", None, "../other")
            fetch.assert_not_called()
            revision = "f"*40
            installer.snapshot(None, self.dest / "source", None, revision)
            self.assertTrue(fetch.call_args.args[0].endswith("/zip/" + revision))
        stream = BytesIO()
        with ZipFile(stream, "w") as z:
            z.writestr("a/README.md", "one")
            z.writestr("b/install.py", "two")
        with self.assertRaisesRegex(SystemExit, "single"):
            installer.extract(stream, self.dest / "mixed")

    def test_failed_install_keeps_prior_and_replacement_directories(self):
        path = self.dest / "installation"
        path.mkdir()
        (path / "venv").mkdir()
        with self.assertRaisesRegex(SystemExit, "already exists"):
            installer.install(None, path)
        self.assertTrue((path / "venv").is_dir())

        def replace_install(_, dest, *args):
            dest.rename(self.dest / "partial")
            path.rename(dest)
            raise RuntimeError("cancelled")

        fresh = self.dest / "new"
        with patch.object(installer, "prepare", side_effect=replace_install), \
                self.assertRaisesRegex(RuntimeError, "cancelled"):
            installer.install(None, fresh)
        self.assertTrue((fresh / "venv").is_dir())

    @unittest.skipUnless(installer.shutil.rmtree.avoids_symlink_attacks and hasattr(os, "O_NOFOLLOW"),
                         "descriptor-relative cleanup")
    def test_failed_install_can_retry_and_cleanup_does_not_follow_links(self):
        keep = self.dest / "keep"
        keep.mkdir()
        (keep / "settings").write_bytes(b"untouched")

        def fail(_, dest, *args):
            (dest / "venv").mkdir()
            (dest / "venv" / "link").symlink_to(keep, target_is_directory=True)
            raise RuntimeError("cancelled")

        target = self.dest / "new"
        with patch.object(installer, "prepare", side_effect=fail):
            for _ in range(2):
                with self.assertRaisesRegex(RuntimeError, "cancelled"):
                    installer.install(None, target)
                self.assertFalse(target.exists())
                self.assertEqual((keep / "settings").read_bytes(), b"untouched")

    def test_codex_rechecks_before_add_and_keeps_tested_installation(self):
        path = self.dest / "new"
        with patch.object(installer.shutil, "which", return_value="codex"), \
                patch.object(installer.subprocess, "check_output",
                             side_effect=[b"[]", b'[{"name":"encabulator"}]']), \
                patch.object(installer, "prepare", return_value=["python"]), \
                patch.object(installer.subprocess, "run") as run:
            with self.assertRaisesRegex(SystemExit, "Installation succeeded"):
                installer.install(None, path, codex=True)
            run.assert_not_called()
        self.assertTrue(path.is_dir())

    def test_full_snippets_keep_arguments_separate_and_set_codex_timeout(self):
        path = self.dest / "full engine"
        library = path / "venv"
        with patch.object(installer, "snapshot"), \
                patch.object(installer.importlib.util, "spec_from_file_location") as spec, \
                patch.object(installer.importlib.util, "module_from_spec") as module, \
                patch.object(installer.venv, "create", side_effect=lambda *a, **k: library.mkdir()), \
                patch.object(installer.subprocess, "run") as run, \
                patch.object(installer.subprocess, "check_output",
                             return_value=b'{"tools":1,"passed":["example"],"ready":true,"unavailable":{}}'), \
                patch.dict(os.environ, {"PIP_TARGET": "/must/not/write"}):
            module.return_value.provision.return_value = {}
            installer.install(None, path, full=True)
            self.assertNotIn("PIP_TARGET", run.call_args_list[0].kwargs["env"])
            spec.return_value.loader.exec_module.assert_called_once()
            self.assertTrue(all(call.args[0][0] != "codex" for call in run.call_args_list))
        entry = json.loads((path / "mcp.json").read_bytes())["mcpServers"]["encabulator"]
        config = tomllib.loads((path / "codex.toml").read_text(encoding="utf-8"))
        self.assertEqual(config["mcp_servers"]["encabulator"], dict(entry, tool_timeout_sec=480))
        self.assertEqual(entry["args"], ["-IB", "-m", "encabulator_mcp"])
        self.assertIn("full engine", entry["command"])

    def test_rust_bootstrap_rejects_mismatched_download_before_running(self):
        with patch.object(setup.platform, "machine", return_value="x86_64"), \
                patch.object(setup.shutil, "which", return_value=None), \
                patch.object(setup.subprocess, "run") as run, \
                patch.object(setup, "urlopen", side_effect=[BytesIO(b"0"*64), BytesIO(b"corrupt")]):
            with self.assertRaisesRegex(SystemExit, "checksum"):
                setup.rust_tools(self.dest)
            run.assert_not_called()
        self.assertFalse((self.dest / "rustup-init").exists())

    @unittest.skipUnless(os.name == "posix", "Linux runtime")
    def test_node_probe_skips_home_dependent_shim(self):
        shim = self.dest / "shim/node"
        binary = self.dest / "bin/node"
        for path, body in ((shim, 'test -n "$HOME" || exit 1'),
                           (binary, 'test -z "$HOME$NODE_OPTIONS" || exit 2')):
            path.parent.mkdir()
            path.write_text(f"#!/bin/sh\n{body}\necho v24.19.0\n")
            path.chmod(0o755)
        with patch.dict(os.environ, {"HOME": str(self.dest), "NODE_OPTIONS": "--inspect"}), \
                patch.object(setup.os, "get_exec_path", return_value=[str(shim.parent), str(binary.parent)]):
            self.assertEqual(setup.node([], self.dest), binary)

    @unittest.skipUnless(os.name == "posix", "Linux runtime")
    def test_node_fallback_is_hash_pinned_and_rechecked(self):
        broken = self.dest / "node"
        broken.write_bytes(b"invalid")
        broken.chmod(0o755)
        venv = self.dest / "venv"
        private = venv / "bin/node"

        def run(cmd, **kwargs):
            if cmd[0] == broken:
                raise subprocess.TimeoutExpired(cmd, 10)
            if cmd[0] == private:
                return subprocess.CompletedProcess(cmd, 0, "v24.19.0")
            self.assertIn("--require-hashes", cmd)
            self.assertIn("--only-binary=:all:", cmd)
            self.assertEqual(Path(cmd[-1]).read_text().count("--hash=sha256:"), 2)
            private.parent.mkdir(parents=True)
            private.write_bytes(b"fixture")
            private.chmod(0o755)

        with patch.object(setup.os, "get_exec_path", return_value=[str(self.dest)]), \
                patch.object(setup.subprocess, "run", side_effect=run):
            self.assertEqual(setup.node(["pip"], venv), private)

    @unittest.skipUnless(os.name == "posix", "Linux runtime")
    def test_skip_external_elan_proxy(self):
        manager = self.dest / "elan"
        manager.write_bytes(b"proxy")
        proxy = self.dest / "bin/lean"
        proxy.parent.mkdir()
        proxy.symlink_to(manager)
        with patch.object(lean.subprocess, "check_output") as run:
            self.assertIsNone(lean._installed(proxy))
            run.assert_not_called()

    def test_missing_lean_uses_private_verified_release(self):
        root = self.dest / "private lean"
        name = f"lean-{lean.VERSION}-linux"
        binary = root / name / "bin" / lean.EXE
        stream = BytesIO()
        with ZipFile(stream, "w") as z:
            z.writestr(f"{name}/bin/{lean.EXE}", b"compiler")
        stream.seek(0)
        digest = sha256(stream.getvalue()).hexdigest()
        version = f"Lean (version {lean.VERSION}, linux, commit {lean.COMMIT}, Release)"
        with patch.dict(os.environ, {"ENCABULATOR_LEAN": "", "ELAN_HOME": str(self.dest)}), \
                patch.object(lean.os, "get_exec_path", return_value=[]), \
                patch.object(lean, "target", return_value="linux"), \
                patch.dict(lean.DIGESTS, {"linux": digest}), \
                patch.object(lean, "urlopen", return_value=stream) as fetch, \
                patch.object(lean.subprocess, "check_output", side_effect=[str(root / name), version]):
            self.assertEqual(lean.provision(root), binary.resolve())
            expected = f"https://github.com/leanprover/lean4/releases/download/v{lean.VERSION}/{name}.zip"
            fetch.assert_called_once_with(expected, timeout=120)
        self.assertEqual(binary.read_bytes(), b"compiler")
