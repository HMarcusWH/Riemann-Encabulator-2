"""The committed U7 research-case fixtures regenerate byte for byte (needs SciPy for the LP basis)."""
from importlib.util import find_spec
from pathlib import Path
import filecmp
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[3]
CASES = ROOT / "qa" / "integration" / "research-capabilities" / "cases"


@unittest.skipUnless(find_spec("scipy") and (CASES / "make.py").is_file(), "needs SciPy and a source checkout")
class Regenerate(unittest.TestCase):
    def test_fixtures_regenerate_identically(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "cases"
            subprocess.run([sys.executable, "-B", str(CASES / "make.py"), "--out", str(out)], check=True,
                           cwd=ROOT, capture_output=True, timeout=600)
            fresh = sorted(p.relative_to(out).as_posix() for p in out.rglob("*") if p.is_file())
            kept = sorted(p.relative_to(CASES).as_posix() for p in CASES.rglob("*.json"))
            self.assertEqual(fresh, kept)
            for name in fresh:
                self.assertTrue(filecmp.cmp(out / name, CASES / name, shallow=False), name)


if __name__ == "__main__":
    unittest.main()
