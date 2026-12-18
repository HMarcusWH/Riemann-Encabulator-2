"""Offline checks for the public archive and prebuilt installation paths."""
from hashlib import sha256
import importlib.util
from io import BytesIO
import json
from pathlib import Path
import platform
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile


spec = importlib.util.spec_from_file_location("installer", Path(__file__).resolve().parents[1] / "install.py")
installer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(installer)
build_spec = importlib.util.spec_from_file_location("provision", Path(__file__).resolve().parents[1] / "full_setup.py")
setup = importlib.util.module_from_spec(build_spec)
build_spec.loader.exec_module(setup)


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

    def test_bundle_integrity(self):
        root = self.dest / "source"
        hashes = {}
        for name in ("bin/encabulator-mcp-native", "bin/encabulator-proof-verifier",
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
