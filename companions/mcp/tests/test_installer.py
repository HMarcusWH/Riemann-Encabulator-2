"""Offline checks for the public archive and prebuilt installation paths."""
from hashlib import sha256
import importlib.util
from io import BytesIO
import json
from pathlib import Path
import platform
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile


spec = importlib.util.spec_from_file_location("installer", Path(__file__).resolve().parents[1] / "install.py")
installer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(installer)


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
