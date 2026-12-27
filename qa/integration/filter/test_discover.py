"""Opt-in discovery tests. Run with NumPy and SciPy installed.

    python3 -B qa/integration/filter/test_discover.py
"""
from copy import deepcopy
from fractions import Fraction as Q
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

if __package__:
    from . import discover, regenerate
else:
    import discover
    import regenerate

import positive_real_lp
import positive_real_refinement as refinement

HERE = Path(__file__).resolve().parent


def mobius(x):
    sign, p = 1, 2
    while p*p <= x:
        if x % (p*p) == 0:
            return 0
        if x % p == 0:
            x //= p
            sign = -sign
        p += 1
    return sign if x == 1 else -sign


def direct(height, u, v):
    """Use literal strict inequalities and distinct level cutoffs, no sieve."""
    exponent = height.bit_length() - 1
    cells = [sum(mobius(x) for x in range(i*i+1, 2*i*i+1) if v*x < u*i*i)
             for i in range(height)]
    return [[4**j*sum(cells[1 << ((exponent-j)//2):(h >> j)+1]) for j in range(exponent-1)]
            for h in range(height)]


class DiscoveryTests(unittest.TestCase):
    def test_denominator_audit_against_known_irrational_optimum(self):
        with patch.object(sys, "path", [str(HERE.parents[2]), *sys.path]):
            from verification.research import filter_resolution as audit

        # With positive sign the objective is 4+a1. The constraint at
        # x=1/sqrt(2) forces a1 >= -sqrt(2). Equality is attained by
        # P=(x-1/sqrt(2))^2. The opposite sign has cost 6.
        matrix = [[4, 1, 0], [-6, 0, 0]]
        problem = regenerate.problem(matrix)
        result = discover.recover(matrix, allow_bounds=True)
        witness = result["witness"]
        row = audit.diagnose(problem, witness)
        lo, hi = audit.enclosure(matrix, witness, [], matrix[0], row["dyadics"])
        self.assertLess(hi, 4)
        self.assertLess((4-hi)**2, 2)
        self.assertGreater((4-lo)**2, 2)
        left, right = map(Q, row["neighbours"])
        self.assertLess(left, lo)
        self.assertLess(hi, right)
        self.assertGreaterEqual(left.denominator + right.denominator, 10**256)
        self.assertEqual((right-left)*right.denominator*left.denominator, 1)
        with patch.object(audit, "propose", side_effect=AssertionError("unexpected proposal")):
            self.assertEqual(audit.diagnose(problem, witness, row), row)
        for field, value in (("a", "0"), ("nodes", str(2*audit.SCALE)), ("masses", "-1")):
            broken = deepcopy(row)
            broken["dyadics"][field][0] = value
            with self.assertRaises(ValueError):
                audit.diagnose(problem, witness, broken)
        # A narrow interval alone never excludes portable equality.
        for point in (Q(1), Q(7, 11), Q(1, 10**256 - 1)):
            with self.assertRaises(ValueError):
                audit.separation(point, point + Q(1, 10**540))

    def test_refine_requires_bounds_and_preserves_known_exact_answers(self):
        matrix = [[2, 1], [-2, 1]]
        for options in (dict(refine=True), dict(allow_bounds=True, refine=1)):
            with self.assertRaises(ValueError):
                discover.recover(matrix, **options)
        endpoint = discover.interval_matrix(128, 6, 5)
        for goal in (matrix, endpoint):
            ordinary = discover.recover(goal, allow_bounds=True)
            self.assertEqual(discover.recover(goal, allow_bounds=True, refine=True), ordinary)

    def test_clustered_contacts_tighten_both_orientations(self):
        oracle = regenerate.positive_real
        # A nearby contact pair, a pair with a separate minimum and a fixed endpoint.
        for u, v, h in ((33, 32, 64), (13, 12, 64), (13, 12, 128)):
            with self.subTest(ratio=(u, v), height=h):
                matrix = discover.interval_matrix(h, u, v)
                problem = regenerate.problem(matrix)
                baseline = discover.recover(matrix, allow_bounds=True)
                original = deepcopy(baseline)
                result = refinement.tighten(problem, baseline)
                self.assertEqual(original, baseline)
                claim = result["goal"]
                self.assertEqual(result["status"], "bounded")
                self.assertEqual(result["attempts"][-1]["method"], "active-set")
                self.assertEqual(claim, oracle.verify_bounds(problem, result["witness"]))
                self.assertEqual(claim["type"], oracle.BOUNDS)
                lo, hi = Q(claim["lower"]), Q(claim["upper"])
                self.assertLess(Q(original["goal"]["lower"]), lo)
                self.assertLess(lo, hi)
                self.assertLess(hi, Q(original["goal"]["upper"]))
                self.assertLess((hi-lo)*10**13, lo)
                self.assertLessEqual(len(oracle.encode_filter(problem, result["witness"], claim)), 1048576)

    def test_refine_fails_closed_on_foreign_report_or_bad_candidates(self):
        matrix = discover.interval_matrix(64, 33, 32)
        problem = regenerate.problem(matrix)
        baseline = discover.recover(matrix, allow_bounds=True)
        with self.assertRaises(ValueError):
            refinement.tighten(problem, dict(baseline, goal=dict(baseline["goal"], upper="0")))
        with self.assertRaises(ValueError):
            refinement.tighten(regenerate.problem(matrix[::-1]), baseline)
        with patch.object(refinement, "_locations", side_effect=ArithmeticError("singular")):
            self.assertEqual(refinement.tighten(problem, baseline), baseline)
        lower = refinement._lower

        def incorrect_mass(*args):
            result = lower(*args)
            result["contacts"][0][1] = "-1"
            return result

        with patch.object(refinement, "_lower", side_effect=incorrect_mass):
            self.assertEqual(refinement.tighten(problem, baseline), baseline)
        with patch.object(regenerate.positive_real, "encode_filter",
                          side_effect=regenerate.positive_real.Capacity("wire limit")):
            self.assertEqual(refinement.tighten(problem, baseline), baseline)

    def test_refinement_cli_and_rational_brackets(self):
        for x in (Q(-887, 1087), Q(0), Q(5, 6), Q(406, 411)):
            left, right = refinement._bracket(x, 32)
            self.assertLess(left, x)
            self.assertLess(x, right)
        with tempfile.TemporaryDirectory() as output:
            path = Path(output) / "refined.json"
            cmd = [sys.executable, "-B", HERE / "discover.py", path, "--height", "64",
                   "--ratio", "33/32", "--refine"]
            rejected = subprocess.run(cmd, capture_output=True)
            self.assertNotEqual(rejected.returncode, 0)
            self.assertFalse(path.exists())
            subprocess.check_output([*cmd, "--bounds"])
            result = json.loads(path.read_bytes())
            self.assertEqual(result["attempts"][-1]["method"], "active-set")
            matrix = discover.interval_matrix(64, 33, 32)
            claim = regenerate.positive_real.verify_bounds(regenerate.problem(matrix), result["witness"])
            self.assertEqual(claim, result["goal"])

    def test_import_needs_no_solver(self):
        analysis = HERE.parents[2] / "companions/discovery/analysis"
        script = """
import sys
old = sys.path.copy()
import positive_real_lp
if old != sys.path or 'numpy' in sys.modules or 'scipy' in sys.modules or 'regenerate' in sys.modules:
    raise RuntimeError('solver loaded or imports changed at import time')
if positive_real_lp.recover([[1], [-2]])['goal']['value'] != '1':
    raise RuntimeError('constant branch did not verify')
r = positive_real_lp.recover([[1, 0], [-2, 0]])
if r['status'] != 'open' or 'witness' in r or 'goal' in r:
    raise RuntimeError('unavailable solver produced evidence')
"""
        subprocess.run([sys.executable, "-B", "-S", "-c", script], cwd=analysis, check=True)

    def test_signed_sieve_and_shared_cell_endpoints(self):
        mu = regenerate._mobius(8192)
        self.assertEqual(list(mu), [0] + [mobius(i) for i in range(1, 8193)])
        # Equivalent ratios repeat every cut. A ratio very close to one
        # makes every open cell empty, including the final square.
        ratios = [(10, 8), (5, 4), (10**9, 10**9-1)]
        tables = regenerate.cell_tables(64, iter(ratios))
        self.assertEqual(list(tables), ratios)
        self.assertEqual(tables[10, 8], tables[5, 4])
        self.assertEqual(tables[10**9, 10**9-1], [0]*64)
        self.assertEqual(tables[5, 4], [0]+[
            sum(mobius(x) for x in range(i*i+1, 2*i*i+1) if 4*x < 5*i*i)
            for i in range(1, 64)])

    def test_strict_cells(self):
        for height, u, v in ((4, 33, 32), (16, 5, 4), (32, 10, 9), (32, 9, 8), (32, 17, 16)):
            self.assertEqual(discover.interval_matrix(height, u, v), direct(height, u, v))
        tables = regenerate.cell_tables(32, [(9, 8), (14, 12), (5, 4), (33, 32)])
        for (u, v), table in tables.items():
            self.assertEqual(regenerate.coefficients(table, 5), direct(32, u, v))
        with self.assertRaises(ValueError):
            regenerate.cell_tables(32, [])
        for args in ((True,), (2,), (31,), (8192,), (4, 1, 1), (16, 1, 0),
                     (16, 3, 2), (64, 10**9+1, 10**9), (16, 9.0, 8)):
            with self.assertRaises(ValueError):
                discover.interval_matrix(*args)

    def check_recovery(self, matrix, sign, value):
        original = deepcopy(matrix)
        problem = regenerate.problem(original)
        digest = hashlib.sha256(regenerate.wire(problem)).hexdigest()
        report = positive_real_lp.recover(matrix)
        self.assertEqual(matrix, original)
        self.assertEqual(report["status"], "verified")
        self.assertEqual(report["problemSha256"], digest)
        w = report["witness"]
        self.assertEqual(w["sign"], sign)
        self.assertEqual([x["sign"] for x in w["lower"]], ["-1", "1"])
        claim = regenerate.positive_real.verify(problem, w)
        self.assertEqual(claim, report["goal"])
        self.assertEqual(claim["problemSha256"], digest)
        self.assertEqual(claim["value"], value)
        for i in (0, 1):
            damaged = deepcopy(w)
            damaged["lower"].pop(i)
            with self.assertRaises(ValueError):
                regenerate.positive_real.verify(problem, damaged)
        return report

    def test_constant_tie_rational_and_orientation(self):
        self.check_recovery([["-3/2"], [Q(1, 3)]], "1", "1/3")
        self.check_recovery([[1, 0], [-1, 0]], "-1", "1")
        self.check_recovery([[2, 0], [-4, 0], [0, 1], [0, -1]], "1", "2")
        self.check_recovery([[-2, 0], [4, 0], [0, -1], [0, 1]], "-1", "2")
        self.check_recovery([["2/7", "0"], ["-4/7", "0"]], "1", "2/7")

    def test_extreme_lp_scales_keep_original_units_and_digest(self):
        oracle = regenerate.positive_real
        for scale in (10**18, Q(1, 10**8), Q(1, 10**10)):
            with self.subTest(scale=scale):
                matrix = [[2*scale, scale], [-2*scale, scale]]
                result = self.check_recovery(matrix, "-1", str(scale))
                for face in result["contacts"]:
                    verified = oracle.check_contacts(matrix, face, face["sign"],
                                                     oracle.Meter(oracle.MAX_WORK, oracle.MAX_BITS))
                    self.assertEqual(verified, scale)
                with self.assertRaises(ValueError):
                    oracle.verify(regenerate.problem([[2, 1], [-2, 1]]), result["witness"])

    def test_arithmetic_switch_and_historical_compatibility(self):
        matrix = discover.interval_matrix(64, 7, 6)
        answer = self.check_recovery(matrix, "1", "313/6")
        self.assertEqual([(x["sign"], x["status"]) for x in answer["attempts"]],
                         [("-1", "open"), ("1", "verified")])
        self.assertEqual(discover.recover(matrix), answer)
        self.assertEqual(discover.propose(matrix), answer["witness"])
        other = regenerate.problem([[-v for v in row] for row in matrix])
        with self.assertRaises(ValueError):
            regenerate.positive_real.verify(other, answer["witness"])
        expected = json.loads((HERE / "expected.json").read_bytes())
        for n in (4, 5, 6, 7, 8):
            b = discover.interval_matrix(1 << n)
            self.assertEqual(discover.recover(b)["goal"], expected[str(n)]["goal"])

    def test_tied_endpoints_use_contacts_and_fail_closed_when_exhausted(self):
        matrix = [[2, 1], [-2, 1]]
        report = self.check_recovery(matrix, "-1", "1")
        self.assertEqual([t["status"] for t in report["attempts"]], ["open", "open", "verified"])
        self.assertEqual([t["contacts"] for t in report["contacts"]], [[["-1", "1"]], [["1", "1"]]])
        with patch.object(positive_real_lp, "_contacts", side_effect=ArithmeticError("no basis")):
            report = positive_real_lp.recover(matrix)
            self.assertEqual([t["sign"] for t in report["attempts"]], ["-1", "1"])
            self.assertEqual(report["status"], "open")
            self.assertNotIn("witness", report)
            self.assertNotIn("goal", report)
            with self.assertRaisesRegex(ValueError, "recovery open"):
                positive_real_lp.propose(matrix)

    def test_opposite_sign_contacts_leave_original_optimum_rule_enabled(self):
        for u, v, h, sign, q in [(33, 32, 1024, "-1", "24"), (6, 5, 512, "1", "16985119367/1233414")]:
            matrix = discover.interval_matrix(h, u, v)
            result = self.check_recovery(matrix, sign, q)
            self.assertEqual(result["goal"]["type"], "positiveRealFilterOptimum")
            oracle = regenerate.positive_real
            bounds = [oracle.check_contacts(matrix, row, s, oracle.Meter(oracle.MAX_WORK, oracle.MAX_BITS))
                      for row, s in zip(result["contacts"], ("-1", "1"), strict=True)]
            self.assertEqual(min(bounds), Q(q))
            self.assertGreater(max(bounds), Q(q))
            self.assertIn("negative shifted pivot", [a.get("reason") for a in result["attempts"]])

    def test_endpoint_and_interval_cli(self):
        cli = HERE.parents[2] / "companions/discovery/analysis/analysis_cli.py"

        def run(*args, expected=0):
            proc = subprocess.run([sys.executable, "-B", *args], capture_output=True)
            self.assertEqual(proc.returncode, expected, (proc.stdout, proc.stderr))
            return json.loads(proc.stdout)

        for u, v, h in ((6, 5, 128), (33, 32, 64)):
            with self.subTest(ratio=(u, v)), tempfile.TemporaryDirectory() as output:
                root = Path(output)
                goal, evidence, proof = root / "request.json", root / "evidence.json", root / "proof.json"
                matrix = discover.interval_matrix(h, u, v)
                problem = regenerate.problem(matrix)
                goal.write_bytes(regenerate.wire(dict(kind="positive-real-filter", problem=problem)))
                self.assertEqual(discover.recover(matrix)["status"], "open")
                report = run(cli, "prove", "--filter-lp", "--filter-bounds", goal, evidence)
                self.assertEqual(report["status"], "established")
                refused = run("-S", cli, "verify", goal, evidence, "--export-filter", proof, expected=2)
                self.assertEqual(refused["status"], "rejected")
                self.assertFalse(proof.exists())
                replay = run("-S", cli, "verify", "--filter-bounds", goal, evidence, "--export-filter", proof)
                self.assertEqual(replay["results"], report["results"])
                packet = json.loads(proof.read_bytes())
                claim = packet["statement"]
                self.assertEqual(claim["type"], "positiveRealFilterBoundsV1")
                witness = packet["steps"][1]["witness"]
                self.assertEqual(regenerate.positive_real.verify_bounds(problem, witness), claim)
                lo, hi = Q(claim["lower"]), Q(claim["upper"])
                if h == 128:
                    self.assertEqual((lo, hi), (Q(1505746, 12959),)*2)
                    self.assertEqual(witness["boundary"]["left"], 1)
                else:
                    self.assertLess(lo, hi)
                    self.assertLess((hi-lo)/lo, Q(1, 10**7))
                proof.unlink()
                bad = json.loads(evidence.read_bytes())
                bad["proofs"][report["target"]]["boundary"]["tree"] = "1"
                evidence.write_bytes(regenerate.wire(bad))
                denied = run("-S", cli, "verify", "--filter-bounds", goal, evidence,
                             "--export-filter", proof, expected=2)
                self.assertEqual(denied["status"], "rejected")
                self.assertFalse(proof.exists())

    def test_failed_or_corrupted_candidates_stay_open(self):
        original = positive_real_lp._candidate

        def corrupt(*args):
            candidate = original(*args)
            candidate["lower"] = candidate["lower"][:1]
            return candidate

        matrix = [[1, 0], [-2, 0]]
        for damaged in (patch.object(positive_real_lp, "_candidate", side_effect=corrupt),
                        patch("scipy.optimize.linprog", side_effect=OverflowError("floating overflow"))):
            with damaged:
                report = positive_real_lp.recover(matrix)
            self.assertEqual(report["status"], "open")
            self.assertNotIn("witness", report)
            self.assertNotIn("goal", report)
        for invalid in ([], [[]], [[True]], [[1.0]], [["1/0"]], [[1], [1, 2]],
                        [[1]*25], [[0]]*4097, [[10**256]]):
            with self.assertRaises(ValueError):
                positive_real_lp.recover(invalid)

    def test_analysis_cli_two_sign_proofs_and_dependency_free_replay(self):
        cli = HERE.parents[2] / "companions/discovery/analysis/analysis_cli.py"

        def run(*args, expected):
            proc = subprocess.run([sys.executable, "-B", *args], capture_output=True)
            self.assertEqual(proc.returncode, expected, (proc.stdout, proc.stderr))
            return json.loads(proc.stdout)

        for u, v, winner, optimum in ((9, 8, "-1", "27"), (7, 6, "1", "313/6")):
            with self.subTest(ratio=(u, v)), tempfile.TemporaryDirectory() as output:
                goal = Path(output) / "goal.json"
                receipt = Path(output) / "proof.json"
                problem = regenerate.problem(discover.interval_matrix(64, u, v))
                request = dict(kind="positive-real-filter", problem=problem)
                goal.write_bytes(regenerate.wire(request))
                result = run(cli, "prove", "--filter-lp", goal, receipt, expected=0)
                self.assertEqual(result["status"], "established")
                target = result["target"]
                attempts = result["route_attempts"][target]
                expected = [("-1", "open")] if winner == "1" else []
                self.assertEqual([(t["sign"], t["status"]) for t in attempts],
                                 expected + [(winner, "verified")])
                evidence = json.loads(receipt.read_bytes())
                witness = evidence["proofs"][target]
                self.assertEqual([item["sign"] for item in witness["lower"]], ["-1", "1"])
                self.assertEqual(witness["sign"], winner)
                packet = Path(output) / "portable.json"
                replay = run("-S", cli, "verify", goal, receipt, "--export-filter", packet, expected=0)
                claim = regenerate.positive_real.verify(problem, witness)
                self.assertEqual(packet.read_bytes(), regenerate.wire(regenerate.envelope(problem, witness, claim)))
                packet.unlink()
                self.assertEqual(replay["results"], result["results"])
                self.assertEqual(replay["results"][0]["value"], optimum)
                for i in range(2):
                    damaged = deepcopy(evidence)
                    damaged["proofs"][target]["lower"].pop(i)
                    receipt.write_bytes(regenerate.wire(damaged))
                    rejected = run("-S", cli, "verify", goal, receipt, "--export-filter", packet, expected=2)
                    self.assertEqual(rejected["status"], "rejected")
                    self.assertFalse(packet.exists())
                receipt.unlink()
                problem["signs"] = [winner]
                goal.write_bytes(regenerate.wire(request))
                refused = run("-S", cli, "prove", "--filter-lp", goal, receipt, expected=2)
                self.assertIn("requires both signs", refused["reason"])
                self.assertFalse(receipt.exists())

    def test_cli_ratio_and_exclusive_output(self):
        with tempfile.TemporaryDirectory() as output:
            result = Path(output) / "new.json"
            args = [sys.executable, "-B", str(HERE / "discover.py"), str(result),
                    "--height", "64", "--ratio", "14/12"]
            subprocess.run(args, check=True, capture_output=True)
            data = result.read_bytes()
            report = json.loads(data)
            self.assertEqual((report["status"], report["ratio"], report["height"]), ("verified", "7/6", 64))
            self.assertEqual(report["goal"]["value"], "313/6")
            self.assertNotEqual(subprocess.run(args, capture_output=True).returncode, 0)
            self.assertEqual(result.read_bytes(), data)


if __name__ == "__main__":
    unittest.main()
