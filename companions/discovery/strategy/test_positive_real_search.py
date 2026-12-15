"""Independent strategy replay and public CLI checks for filter optimization."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from . import engine
from .check import admit
from .common import Budget, BudgetStop, read

HERE = Path(__file__).resolve().parents[1]
FIXTURES = HERE.parents[1] / "qa/integration/filter"


class SearchTests(unittest.TestCase):
    def test_unseen_inputs_and_heldout_signs(self):
        for r, s, t in [(13, 17, 4), (19, 9, 3), (7, 7, 2)]:
            p = {"kind": "positiveRealHingeV1", "dimension": 2, "columns": 2, "rows": 2,
                 "rowMajor": list(map(str, (r,t,-s,t))), "signs": ["-1", "1"]}
            before = deepcopy(p)
            a = engine.solve(p, "auto", 500, 60)
            self.assertEqual(p, before)
            self.assertEqual(a["result"]["value"], str(min(r,s)-t))
            self.assertEqual(a["result"]["type"], "positiveRealFilterOptimum")
            cost = a["metrics"]["fresh_admission_work"]
            self.assertEqual(admit(p, a["evidence"], Budget(cost))["result"], a["result"])
            with self.assertRaises(BudgetStop):
                admit(p, a["evidence"], Budget(cost-1))

    def test_active_constraint(self):
        # The optimum occurs at a1 = -1/2. Neither endpoint certifies it.
        p = dict(read(FIXTURES/"tie.json"), rowMajor=["1","2","2","-1"], signs=["1"])
        self.assertEqual(engine.solve(p,"direct",2000,60)["status"], "open")
        a = engine.solve(p, "auto", 2000, 60)
        self.assertEqual(a["result"]["value"], "5/2")
        self.assertEqual(a["trace"][-1]["route"], "filter_active")
        self.assertEqual(a["evidence"]["proof"]["certificate"]["a"], ["1", "-1/2"])
        self.assertGreater(a["metrics"]["verified_work"], a["metrics"]["fresh_admission_work"])
        bad = deepcopy(a["evidence"])
        bad["proof"]["certificate"]["lower"] = []
        with self.assertRaises(ValueError):
            admit(p, bad)

    def test_one_sign_zero_and_unknown(self):
        p = dict(read(FIXTURES/"tie.json"), rowMajor=["-1","0","-2","0"], signs=["1"])
        a = engine.solve(p, "auto", 500, 60)
        self.assertEqual(a["result"]["value"], "0")
        for bad in [dict(p, dimension=1), dict(p, rows=4097), dict(p, signs=[1]), dict(p, signs=[])]:
            self.assertEqual(engine.solve(bad, "auto", 500, 60)["status"], "unsupported")
        a = engine.solve(p,"auto",1,60)
        self.assertEqual(a["status"], "open")
        self.assertNotIn("evidence", a)

    def test_cli_retained_goal(self):
        def run(*cmd, expect=0):
            r = subprocess.run([sys.executable, "-B", *cmd], cwd=HERE, capture_output=True, timeout=30)
            self.assertEqual(r.returncode, expect, (r.stderr, r.stdout))
            return json.loads(r.stdout)
        with tempfile.TemporaryDirectory() as td:
            e, k = Path(td)/"proof.json", Path(td)/"knowledge.json"
            p = FIXTURES/"positive.json"
            a = run("strategy_cli.py", p, "--max-total-work", "1000",
                    "--write-evidence", e, "--write-knowledge", k)
            self.assertEqual(a["status"], "verified")
            self.assertEqual(run("strategy_check.py", p, e)["status"], "accepted")
            packet = Path(td)/"out.json"
            rejected = run("strategy_check.py", FIXTURES/"negative.json", e, "--export-filter", packet, expect=2)
            self.assertEqual(rejected["status"], "rejected")
            self.assertFalse(packet.exists())
            exported = run("strategy_check.py", p, e, "--export-filter", packet)
            self.assertEqual(exported["status"], "accepted")
            original = packet.read_bytes()
            self.assertEqual(json.loads(original)["statement"], a["result"])
            self.assertEqual(run("strategy_check.py", p, e, "--export-filter", packet, expect=2)["status"],
                             "rejected")
            self.assertEqual(packet.read_bytes(), original)
            b = run("strategy_cli.py", p, "--knowledge", k)
            self.assertEqual(b["trace"][-1]["route"], "research_replay")
            self.assertEqual(a["result"], b["result"])
            self.assertEqual(run("strategy_check.py", FIXTURES/"negative.json", e, expect=2)["status"],
                             "rejected")
            self.assertEqual(run("strategy_cli.py", p, "--max-work", "0")["status"], "open")


if __name__ == "__main__":
    unittest.main()
