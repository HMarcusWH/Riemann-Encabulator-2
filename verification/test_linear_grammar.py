"""The shared residue and certificate grammar (issue #52, U4).

    python3 -IB -m unittest discover -s verification -p test_linear_grammar.py
    ENCABULATOR_LINEAR=/path/to/encabulator-linear python3 -IB -m unittest discover -s verification -p test_linear_grammar.py

Every case in qa/integration/linear-grammar/cases.json names the verdict both
checkers must give. The Python checker runs in-process; with ENCABULATOR_LINEAR
set, `encabulator-linear check` runs on the same files.
"""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / "qa/integration/linear-grammar"
_SPEC = importlib.util.spec_from_file_location("check_linear", ROOT / "verification/check_linear.py")
linear = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(linear)
NAMES = {"rank": ("matrix",), "kernel": ("matrix",), "solve": ("matrix", "rhs")}


def load():
    return json.loads((CASES / "cases.json").read_bytes())["cases"]


class Grammar(unittest.TestCase):
    def test_inputs_survive_case_insensitive_checkout(self):
        names = {name for case in load() for name in case["inputs"]}
        self.assertEqual(len(names), len({name.casefold() for name in names}))
        self.assertEqual(names, {path.name for path in (CASES / "inputs").glob("*.json")})

    def test_python_checker(self):
        cases = load()
        self.assertEqual((len(cases), sum(c["expect"] == "accept" for c in cases)), (42, 10))
        for case in cases:
            inputs = [json.loads((CASES / "inputs" / name).read_bytes()) for name in case["inputs"]]
            with self.subTest(case["name"]):
                try:
                    linear.check(case["certificate"], **dict(zip(NAMES[case["certificate"]["kind"]], inputs)))
                    verdict = "accept"
                except (linear.Rejected, KeyError, TypeError, AttributeError):
                    verdict = "reject"
                self.assertEqual(verdict, case["expect"])

    @unittest.skipUnless(os.environ.get("ENCABULATOR_LINEAR"), "ENCABULATOR_LINEAR names encabulator-linear")
    def test_native_checker(self):
        binary = os.environ["ENCABULATOR_LINEAR"]
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "certificate.json"
            for case in load():
                path.write_text(json.dumps(case["certificate"]))
                done = subprocess.run([binary, "check", path, *[CASES / "inputs" / n for n in case["inputs"]]],
                                      capture_output=True, timeout=60)
                with self.subTest(case["name"]):
                    self.assertEqual("accept" if done.returncode == 0 else "reject", case["expect"],
                                     done.stdout[-300:])

    def test_regeneration_is_identical(self):
        with tempfile.TemporaryDirectory() as work:
            subprocess.run([os.sys.executable, "-IB", CASES / "make.py", "--out", work], check=True,
                           capture_output=True, timeout=60)
            self.assertEqual(Path(work, "cases.json").read_bytes(), (CASES / "cases.json").read_bytes())


if __name__ == "__main__":
    unittest.main()
