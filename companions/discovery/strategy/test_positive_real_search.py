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

    @staticmethod
    def problem(rows, signs=("1",)):
        d = len(rows[0])
        return dict(kind="positiveRealHingeV1", columns=d, dimension=d, rows=len(rows),
                    signs=list(signs), rowMajor=[str(x) for row in rows for x in row])

    def test_multitie_breakpoints_both_signs(self):
        # Held-out panel 20261215. Case 299 needs the extra row on the
        # losing sign, and 566 needs separate weights on duplicate rows.
        cases = [
            (204, [(24,-4), (-9,-22), (7,-21), (-7,18), (8,-24), (12,-6), (21,11),
                   (-10,16), (-13,15), (-22,12), (18,0), (23,-6), (-22,-2), (-4,19)],
             "1/3", "212/3", 0, {2: "1", 4: "2/3"}),
            (299, [(25,16), (-13,-20), (-3,-12), (-5,7), (-2,-8), (-4,-2)],
             "-13/20", "49/4", 1, {2: "1", 4: "1/2"}),
            (566, [(17,-12), (13,-18), (-17,-5), (-12,-21), (13,17), (-13,22), (12,24),
                   (25,13), (12,-6), (-6,3), (12,-3), (21,15), (-14,21), (-14,21), (-7,15)],
             "2/3", "151/3", 0, {12: "1", 13: "2/21"}),
        ]
        for index, rows, x, q, sign, weights in cases:
            with self.subTest(case=index):
                p = self.problem(rows, ("-1", "1"))
                self.assertEqual(engine.solve(p, "direct", 10000, 60)["status"], "open")
                answer = engine.solve(p, "auto", 10000, 60, policy="research")
                self.assertEqual(answer["status"], "verified")
                self.assertEqual(answer["trace"][-1]["route"], "filter_active")
                self.assertEqual(answer["result"]["value"], q)
                proof = answer["evidence"]
                self.assertEqual(admit(p, proof)["result"], answer["result"])
                cert = proof["proof"]["certificate"]
                self.assertEqual(cert["a"], ["1", x])
                self.assertEqual(cert["sign"], "-1")
                box = cert["lower"][sign]["box"]
                self.assertEqual({i: dict(box)[i] for i in weights}, weights)
                box.remove([min(weights), "1"])
                with self.assertRaises(ValueError):
                    admit(p, proof)

    def test_scalar_capacity_and_old_slack_witness(self):
        # An opposite slope must not consume any capacity. Both tied rows
        # of the needed sign are required to reach the exact endpoint.
        p = self.problem([(10, 7), (0, 3), (0, -4), (0, -3), (0, 0)])
        answer = engine.solve(p, "auto", 10000, 60)
        box = answer["evidence"]["proof"]["certificate"]["lower"][0]["box"]
        self.assertEqual(box, [[0, "1"], [2, "1"], [3, "1"]])
        # Preserve a previously sufficient box for the nonwinning sign.
        p = self.problem([(10, -3), (0, 2), (0, 2), (-1, 0)], ("-1", "1"))
        answer = engine.solve(p, "structured", 10000, 60)
        self.assertEqual(answer["result"]["value"], "1")
        self.assertEqual(answer["evidence"]["proof"]["certificate"]["lower"][1]["box"],
                         [[0, "1"]])

    def test_shared_breakpoint_at_the_row_limit(self):
        # Without scoring a common breakpoint once, 4,095 identical
        # active rows exhaust the work allowance before recovery starts.
        p = self.problem([(5000, -4095)] + [(-1, 2)]*4095)
        a = engine.solve(p, "auto", 250000, 60, policy="research")
        self.assertEqual(a["result"]["value"], "5905/2")
        cert = a["evidence"]["proof"]["certificate"]
        self.assertEqual(cert["a"], ["1", "1/2"])
        self.assertEqual(cert["lower"][0]["box"][-2:], [[2047, "1"], [2048, "1/2"]])
        self.assertEqual(admit(p, a["evidence"])["result"], a["result"])

    def test_multiple_moments_and_resource_caps(self):
        p = self.problem([(10, -3, 5), (0, 2, 0), (0, 2, 0), (0, 0, -3), (0, 0, -3)])
        answer = engine.solve(p, "auto", 10000, 60)
        self.assertEqual(answer["result"]["value"], "10")
        self.assertEqual(admit(p, answer["evidence"])["result"], answer["result"])
        self.assertEqual(answer["evidence"]["proof"]["certificate"]["lower"][0]["box"],
                         [[0, "1"], [1, "1"], [2, "1/2"], [3, "1"], [4, "2/3"]])
        metrics = answer["metrics"]
        search, total = metrics["search_work"], metrics["aggregate_work"]
        exact = engine.solve(p, "auto", search, 60, max_total_work=total)
        self.assertEqual(exact["evidence"], answer["evidence"])
        for limit, aggregate, bits in [(search-1, total, 60), (search, total-1, 60),
                                       (search, total, metrics["peak_bits"]-1)]:
            limited = engine.solve(p, "auto", limit, bits, max_total_work=aggregate)
            self.assertEqual(limited["status"], "open")
            self.assertNotIn("evidence", limited)
            self.assertLessEqual(limited["metrics"]["search_work"], limit)
            self.assertLessEqual(limited["metrics"]["aggregate_work"], aggregate)

    def test_dependent_ties_and_insufficient_capacity(self):
        p = self.problem([[5] + [-1]*23, [0] + [2]*23])
        a = engine.solve(p, "auto", 10000, 60)
        self.assertEqual(a["result"]["value"], "5")
        self.assertEqual(a["evidence"]["proof"]["certificate"]["lower"][0]["box"],
                         [[0, "1"], [1, "1/2"]])
        # No admissible cancellation, and the proposed endpoint does
        # not provide a valid Toeplitz lower bound.
        p = self.problem([(10, -3, -5), (0, 1, 0), (0, 0, 1)])
        a = engine.solve(p, "auto", 10000, 60)
        self.assertEqual(a["status"], "open")
        self.assertNotIn("evidence", a)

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
