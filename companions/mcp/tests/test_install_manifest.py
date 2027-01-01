"""Install manifests and the read-only doctor --diff (issue #52, U7 upgrade comparison).

Each kind of installation (source, bundle, wheel) is built synthetically with the same
layout install.py produces. An equivalent reinstall elsewhere compares equal, and a
changed dependency, executable, rule file or probe result is reported.
"""
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

INSTALL = Path(__file__).resolve().parents[1] / "install.py"
spec = importlib.util.spec_from_file_location("installer_manifest", INSTALL)
installer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(installer)


def make(dest, kind, *, sympy="1.14.0", native=b"native-1", rule=b"rules-1", passed=("a", "b")):
    site = dest / "venv" / "lib" / "python3.12" / "site-packages"
    package = site / "encabulator_mcp"
    (package / "_engine" / "verification").mkdir(parents=True)
    (package / "__init__.py").write_text("__version__ = '0.13.0'\n")
    (package / "__pycache__").mkdir()
    (package / "__pycache__" / "x.cpython-312.pyc").write_bytes(str(dest).encode())  # caches are not content
    (package / "_engine" / "verification" / "check_proof_v1.py").write_bytes(rule)
    for name, version in (("riemann_encabulator_mcp", "0.13.0"), ("sympy", sympy), ("mpmath", "1.3.0")):
        info = site / f"{name}-{version}.dist-info"
        info.mkdir()
        (info / "METADATA").write_text(f"Metadata-Version: 2.1\nName: {name}\nVersion: {version}\n\nbody\n")
        (info / "direct_url.json").write_text(json.dumps({"url": f"file://{dest}"}))  # relocation only
    (dest / "venv" / "pyvenv.cfg").write_text(f"home = {dest}/python/bin\nversion = 3.12.8\n")
    if kind in ("bundle", "full-source"):
        (dest / "bin").mkdir()
        (dest / "bin" / "encabulator-mcp-native").write_bytes(native)
    (dest / "self-test.json").write_text(json.dumps({"tools": 2, "passed": list(passed), "ready": True,
                                                     "unavailable": {}}))
    installer.write_install_manifest(dest, kind, "a" * 40 if kind != "wheel" else None)
    return dest


class Doctor(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def pair(self, kind, **changes):
        return make(self.root / f"{kind}-a" / "install", kind), make(self.root / f"{kind}-b" / "moved here", kind, **changes)

    def test_equivalent_reinstall_for_each_kind(self):
        for kind in ("source", "bundle", "wheel"):
            with self.subTest(kind=kind):
                a, b = self.pair(kind)
                result = installer.doctor_diff(a, b)
                self.assertTrue(result["equivalent"], result)
                self.assertEqual(result["differences"], {})

    def test_changed_dependency_for_each_kind(self):
        for kind in ("source", "bundle", "wheel"):
            with self.subTest(kind=kind):
                a, b = self.pair(kind, sympy="1.13.3")
                result = installer.doctor_diff(a, b)
                self.assertFalse(result["equivalent"])
                self.assertEqual(result["differences"], {"dependencies": {"sympy": {"a": "1.14.0", "b": "1.13.3"}}})

    def test_executable_rule_and_probe_changes(self):
        a = make(self.root / "a", "bundle")
        b = make(self.root / "b", "bundle", native=b"native-2", rule=b"rules-2", passed=("a",))
        diff = installer.doctor_diff(a, b)["differences"]
        self.assertEqual(sorted(diff), ["content_sha256", "executables", "probes", "rules"])

    def test_drift_after_the_manifest(self):
        a, b = self.pair("source")
        (b / "venv/lib/python3.12/site-packages/encabulator_mcp/__init__.py").write_text("__version__ = 'x'\n")
        result = installer.doctor_diff(a, b)
        self.assertEqual(result["drift"], {"b": ["content_sha256"]})
        self.assertFalse(result["equivalent"])

    def test_kind_difference_is_reported(self):
        a = make(self.root / "a", "source")
        b = make(self.root / "b", "wheel")
        self.assertIn("kind", installer.doctor_diff(a, b)["differences"])

    def test_read_only_cli(self):
        a, b = self.pair("wheel")
        before = {p: p.read_bytes() for d in (a, b) for p in d.rglob("*") if p.is_file()}
        run = subprocess.run([sys.executable, "-I", str(INSTALL), "doctor", "--diff", str(a), str(b)],
                             capture_output=True, text=True, timeout=60)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertTrue(json.loads(run.stdout)["equivalent"])
        self.assertEqual(before, {p: p.read_bytes() for d in (a, b) for p in d.rglob("*") if p.is_file()})
        shutil.rmtree(b / "venv")
        bad = subprocess.run([sys.executable, "-I", str(INSTALL), "doctor", "--diff", str(a), str(b)],
                             capture_output=True, text=True, timeout=60)
        self.assertNotEqual(bad.returncode, 0)
        self.assertIn("not an installation", bad.stderr)


if __name__ == "__main__":
    unittest.main()
