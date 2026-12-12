"""Exact controls for finite power windows and their intentionally open tail."""

from copy import deepcopy
from fractions import Fraction as Q
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

import analysis_cli as api
import power_windows as audit
from test_ramp import reference_integral


class PowerWindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.goal = audit.goal()
        cls.proof = api.construct(cls.goal)

    def test_exact_finite_scope_and_independent_enclosures(self):
        report = audit.verify(self.proof)
        self.assertEqual(report["status"], "finite-only")
        self.assertEqual(report["target"], api.digest(self.goal))
        self.assertEqual(report["endpoint_limit"], 125)
        self.assertEqual(report["obligations"]["uniform_tail"], "open")
        self.assertEqual(report["obligations"]["analytic_transfer"], "unchecked")
        self.assertEqual(report["first_unsupported"], {"j": 3, "window": [64, 512]})
        self.assertEqual([(r["j"], r["window"]) for r in report["windows"]],
                         [(1, [4, 8]), (2, [16, 64])])
        self.assertEqual([(r["window"], r["contained_in"]) for r in report["dyadic_coverage"]],
                         [([4, 8], [1]), ([8, 16], []), ([16, 32], [2]), ([32, 64], [2])])
        for row in report["windows"]:
            j = row["j"]
            for name, scale in (("moment", 2**j), ("energy", Q(1, j))):
                lower, upper = map(Q, row[name])
                ref = reference_integral(*row["window"], first_moment=name == "moment")
                self.assertLess(lower, ref)
                self.assertLess(ref, upper)
                self.assertEqual(list(map(Q, row["scaled_" + name])), [scale * lower, scale * upper])
                self.assertLess(scale * upper, Q(1, 2))

    def test_foreign_and_altered_evidence(self):
        # The alternative window is canonical but outside the prescribed binary family.
        items = self.goal["goals"]
        other = dict(items[0], lower=9, upper=27)
        for goals in (items[:-1], items[::-1], [other, *items[1:]], items + [items[0]]):
            receipt = api.construct({"kind": "all", "goals": goals})
            with self.assertRaises(ValueError):
                audit.verify(receipt)
        with self.assertRaises(ValueError):
            api.construct(dict(items[0], lower=64, upper=512))
        forged = deepcopy(self.proof)
        first, second = map(api.digest, items[:2])
        forged["proofs"][first] = forged["proofs"][second]
        with self.assertRaises(ValueError):
            audit.verify(forged)
        for key in self.proof["proofs"]:
            for edit in ("remove", "pin", "mass"):
                with self.subTest(key=key, edit=edit), self.assertRaises(ValueError):
                    forged = deepcopy(self.proof)
                    proofs = forged["proofs"]
                    if edit == "remove":
                        del proofs[key]
                    elif edit == "pin":
                        proofs[key]["pin"] = "0" * 40
                    else:
                        proofs[key]["cells"][0]["mass"] = ["0", "0"]
                    audit.verify(forged)
        with self.assertRaises(ValueError):
            audit.verify(dict(self.proof, uniform_tail="established"))

    def test_cli_and_standard_batch_interoperate(self):
        script = Path(audit.__file__).resolve()

        def run(*args, expected=0):
            proc = subprocess.run([sys.executable, "-B", str(script), *args],
                                  timeout=30, capture_output=True)
            self.assertEqual(proc.returncode, expected, proc.stderr)
            return json.loads(proc.stdout)

        with TemporaryDirectory() as work:
            output = Path(work) / "power.proof.json"
            goal = run("goal")
            self.assertEqual(goal, self.goal)
            report = run("prove", output)
            self.assertEqual(run("verify", output), report)
            self.assertEqual(api.replay(goal, api.read(output, api.EVIDENCE_BYTES))["unique_goals"], 4)
            self.assertEqual(run("prove", output, expected=2)["status"], "open")
            self.assertEqual(output.read_bytes(), api.wire(self.proof))
            for bad in (api.wire(report), b'{"proofs":{},"proofs":{}}',
                        b'{"x":1.0}', b' ' * (api.EVIDENCE_BYTES + 1)):
                output.write_bytes(bad)
                result = run("verify", output, expected=2)
                self.assertIn(result["status"], ("open", "rejected"))


if __name__ == "__main__":
    unittest.main()
