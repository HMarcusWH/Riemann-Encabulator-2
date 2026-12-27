#!/usr/bin/env python3
"""Exercise the exact Python oracle on portable fixtures and independently specified controls."""

import copy
import subprocess
import sys
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path
from unittest.mock import patch

from check_proof_v1 import (LINEAR_LIMITS, LINEAR_POLICY, LINEAR_RULES, PolicyRefusal, ReplayError,
                            check_restricted_hessian, determinant, read_wire, replay, result_scalar)
from check_proof_v1_batch import check_pair


def step(identifier, rule, witness, *parents):
    return {"id": identifier, "rule": rule, "witness": witness, "premises": list(parents)}


def proof(steps, goal):
    return {"format": "riemann-encabulator/proof-v1", "steps": steps,
            "conclusion": steps[-1]["id"], "statement": copy.deepcopy(goal)}


def certificate(fact, source, rule, witness, goal):
    return proof([step("source", fact, source), step("root", rule, witness, "source")], goal)


class ProofV1OracleTests(unittest.TestCase):
    fixtures = None

    @classmethod
    def setUpClass(cls):
        if cls.fixtures is not None:
            # The receipt-replay workflow supplies its already checked bundle.
            return
        work = tempfile.TemporaryDirectory(prefix="encabulator-proof-tests-")
        cls.addClassCleanup(work.cleanup)
        cls.addClassCleanup(setattr, cls, "fixtures", None)
        cls.fixtures = Path(work.name) / "instances"
        root = Path(__file__).resolve().parents[1]
        subprocess.run(
            ["node", str(root / "verification/lean_adapter_fixtures.mjs"), str(cls.fixtures)],
            cwd=root, check=True, capture_output=True,
        )

    def fixture(self, name):
        case = self.fixtures / name
        return read_wire(case / "proof.json"), read_wire(case / "goal.json")

    def test_receipt_fixtures_replay_to_separate_goals(self):
        for name in ("signed-gram", "shifted-factor"):
            with self.subTest(name=name):
                proof, goal = self.fixture(name)
                self.assertEqual(replay(proof, goal), goal)

    def test_sylvester_pivots_agree_with_leading_minors_on_rational_forms(self):
        for n in (0, 1, 4, 8, 16, 24):
            # A positive diagonal plus a rational rank-one form. Duplicating
            # the last row/column makes only the final pivot vanish.
            positive = [[Fraction(1, (i + 2) * (j + 2)) + (i == j)
                         for j in range(n)] for i in range(n)]
            forms = [positive]
            if n:
                negative = copy.deepcopy(positive)
                negative[-1][-1] = -1
                forms.append(negative)
            if n > 1:
                duplicate = [*range(n - 1), 0]
                forms.append([[positive[i][j] for j in duplicate] for i in duplicate])
                zero_first = copy.deepcopy(positive)
                zero_first[0][0] = 0
                forms.append(zero_first)
            for index, form in enumerate(forms):
                with self.subTest(n=n, index=index):
                    expected = all(determinant([row[:k] for row in form[:k]]) > 0
                                   for k in range(1, n + 1))
                    original = copy.deepcopy(form)
                    if expected:
                        check_restricted_hessian(form)
                    else:
                        with self.assertRaisesRegex(ReplayError, "nonpositive restricted Hessian"):
                            check_restricted_hessian(form)
                    self.assertEqual(form, original)

    def test_affine_replay_checks_minor_curvature_and_supplied_ldl_separately(self):
        problem = {"hessian": [["2", "1"], ["1", "3"]], "linear": ["0", "0"],
                   "constraints": [], "rhs": []}
        goal = {"type": "uniqueGlobalMinimum", "problem": problem, "point": ["0", "0"], "value": "0"}
        basis = {"columns": [["1", "1"], ["0", "1"]], "constraintRows": [],
                 "constraintColumns": [], "basisRows": [0, 1]}
        ldl = {"lower": [["1", "0"], ["4/7", "1"]], "diagonal": ["7", "5/7"]}
        steps = [step("q", "quadraticProblem", problem),
                 step("point", "affineFeasibility", {"point": goal["point"]}, "q"),
                 step("basis", "kernelBasis", basis, "q"),
                 step("pd", "positiveOnKernel", ldl, "basis"),
                 step("stationary", "stationaryOnKernel", None, "point", "basis"),
                 step("root", "uniqueGlobalMinimum", None, "point", "pd", "stationary")]
        self.assertEqual(replay(proof(steps, goal), goal), goal)
        for index, change, reason in [
                (2, {"columns": [["1", "1"], ["1", "1"]]}, "singular kernel minor"),
                (2, {"basisRows": [0, 0]}, "repeated minor index"),
                (0, {"hessian": [["1", "1"], ["1", "1"]]}, "nonpositive restricted Hessian"),
                (3, {"diagonal": ["7", "0"]}, "invalid congruence diagonal"),
                (3, {"diagonal": ["7", "1"]}, "wrong congruence")]:
            altered = copy.deepcopy(steps)
            altered[index]["witness"].update(change)
            with self.subTest(reason=reason), self.assertRaisesRegex(ReplayError, reason):
                replay(proof(altered, goal), goal)

    def test_closed_filter_exact_lower_bounds_and_independent_target(self):
        from hashlib import sha256
        from check_proof_v1 import canonical
        for r, s, t, sign, q in ((2, 2, 1, "1", "1"), (5, 9, 2, "1", "3"), (11, 6, 2, "-1", "4")):
            problem = {"kind": "positiveRealHingeV1", "rows": 2, "columns": 2,
                       "rowMajor": list(map(str, (r, t, -s, t))), "signs": ["-1", "1"]}
            target = {"type": "positiveRealFilterOptimum", "value": q,
                      "problemSha256": sha256(canonical(problem)).hexdigest()}
            witness = {"sign": sign, "value": q, "a": ["1", str(-int(sign))], "boundary": "l1",
                       "lower": [{"sign": "-1", "box": [[1, "1"]]}, {"sign": "1", "box": [[0, "1"]]}]}
            doc = certificate("positiveRealFilterProblem", problem, target["type"], witness, target)
            with self.assertRaisesRegex(ReplayError, "opt-in"):
                replay(doc, target)
            self.assertEqual(replay(doc, target, allow_filter=True), target)
            for wrong in ({"problemSha256": "0"*64}, {"value": "0"}):
                with self.assertRaisesRegex(ReplayError, "independently supplied"):
                    replay(doc, {**target, **wrong}, allow_filter=True)
            for changes in ({"sign": 1}, {"lower": witness["lower"][:1]}, {"lower": witness["lower"][::-1]},
                            {"a": ["1", "-2"]}, {"boundary": "samples"}, {"value": "0"}, {"extra": "0"}):
                bad = certificate("positiveRealFilterProblem", problem, target["type"], {**witness, **changes}, target)
                with self.assertRaises(ReplayError):
                    replay(bad, target, allow_filter=True)
            for index in range(2):
                for box in ([], [[index, "1"], [index, "1"]], [[True, "1"]], [[1, "0"]], [[0, "2"]]):
                    bad = copy.deepcopy(doc)
                    bad["steps"][1]["witness"]["lower"][index]["box"] = box
                    with self.assertRaises(ReplayError):
                        replay(bad, target, allow_filter=True)
            for changes in ({"signs": [-1, 1]}, {"rows": 4097}, {"columns": True}, {"rowMajor": ["0"]}):
                bad = certificate("positiveRealFilterProblem", {**problem, **changes}, target["type"], witness, target)
                with self.assertRaises(ReplayError):
                    replay(bad, target, allow_filter=True)
            bad = copy.deepcopy(doc)
            bad["steps"].insert(0, step("unused", "rationalScalar", "0"))
            with self.assertRaisesRegex(ReplayError, "unreachable"):
                replay(bad, target, allow_filter=True)

    def test_filter_boundary_and_zero_pivot(self):
        from hashlib import sha256
        from check_proof_v1 import canonical
        p = {"kind": "positiveRealHingeV1", "rows": 1, "columns": 3,
             "rowMajor": ["0"]*3, "signs": ["1"]}
        target = {"type": "positiveRealFilterOptimum", "value": "0", "problemSha256": sha256(canonical(p)).hexdigest()}
        w = {"sign": "1", "value": "0", "a": ["1", "1", "1/2"], "boundary": "chebyshev",
             "lower": [{"sign": "1", "box": []}]}
        doc = certificate("positiveRealFilterProblem", p, target["type"], w, target)
        self.assertEqual(replay(doc, target, allow_filter=True), target)
        for coeff, reason in ((["1", "0", "2"], "negative real"), (["1", "0", "1"], "depth limit")):
            w["a"] = coeff
            with self.assertRaisesRegex(ReplayError, reason):
                replay(doc, target, allow_filter=True)
        p["rowMajor"] = ["0", "1", "0"]
        w.update(a=["1", "0", "0"], boundary="l1", lower=[{"sign": "1", "box": [[0, "1"]]}])
        with self.assertRaisesRegex(ReplayError, "zero pivot"):
            replay(doc, target, allow_filter=True)

    def test_filter_cache_preserves_charges_and_width_checks(self):
        from check_proof_v1 import FilterBudget
        meter = FilterBudget()
        start = meter.left
        for raw in ("0", "1", "-7", "2/3"):
            value = meter.scalar(raw)
            self.assertEqual(value, Fraction(raw))
            self.assertEqual(meter.scalar(raw), value)
            self.assertEqual(meter.div(value, 3), Fraction(raw) / 3)
        self.assertEqual(start - meter.left, 12)
        for raw in ([], 1, True, "-0", "2/2", "0/1", "1"*257):
            with self.assertRaises(ReplayError):
                meter.scalar(raw)
        self.assertEqual(len(meter.parsed), 4)
        self.assertFalse(FilterBudget().parsed)
        # Exact cancellation does not waive the unreduced component bound.
        x = Fraction(2**8192, 2**8192+1)
        with self.assertRaisesRegex(ReplayError, "component bit limit"):
            meter.mul(x, 1/x)
        with self.assertRaisesRegex(ReplayError, "component bit limit"):
            meter.mul(2**8192, 2**8192)
        meter.left = 1
        self.assertEqual(meter.scalar("0"), 0)
        with self.assertRaisesRegex(ReplayError, "work limit"):
            meter.scalar("0")

    def test_filter_intervals_require_independent_authorization(self):
        from check_proof_v1 import canonical
        root = Path(__file__).resolve().parent
        for directory in (root / "formal/filters/bounds", root.parent / "qa/integration/filter/endpoint"):
            proof_path, goal_path = directory / "proof.json", directory / "goal.json"
            doc, goal = read_wire(proof_path), read_wire(goal_path)
            self.assertIsNone(check_pair(proof_path, goal_path))
            self.assertIsNone(check_pair(proof_path, goal_path, allow_filter=True))
            self.assertEqual(check_pair(proof_path, goal_path, allow_bounds=True).encode(), canonical(goal))
            self.assertEqual(replay(doc, goal, allow_bounds=True), goal)
            for args, code in (([], 1), (["--allow-filter"], 1), (["--allow-bounds"], 0)):
                result = subprocess.run([sys.executable, "-B", str(root / "check_proof_v1.py"),
                                         str(proof_path), str(goal_path), *args], capture_output=True)
                self.assertEqual(result.returncode, code, result.stderr)

    def test_filter_interval_tampering(self):
        directory = Path(__file__).resolve().parent / "formal/filters/bounds"
        doc = read_wire(directory / "proof.json")
        goal = read_wire(directory / "goal.json")
        for mutation in (
                lambda w: w["lower"].pop(),
                lambda w: w["lower"][0].update(contacts=[]),
                lambda w: w["lower"][0].update(contacts=[["-1", "-1"]]),
                lambda w: w["lower"][0].update(contacts=[["0", "1"]]),
                lambda w: w["lower"][0].update(value="3/2"),
                lambda w: w["boundary"].update(square=["2"]),
                lambda w: w["boundary"].update(left=True),
                lambda w: w["boundary"].update(tree="10"),
                lambda w: w["boundary"].update(tree="1000"),
                lambda w: w["boundary"].update(tree="1"*31+"0"*32),
                lambda w: w["boundary"].update(residual=["1"+"0"*5000, "0"]),
                lambda w: w.update(a=["1", "-1"])):
            copy_doc = copy.deepcopy(doc)
            mutation(copy_doc["steps"][-1]["witness"])
            with self.assertRaises(ReplayError):
                replay(copy_doc, goal, allow_bounds=True)
        for key in ("lower", "upper"):
            forged = dict(goal, **{key: "3/2"})
            with self.assertRaises(ReplayError):
                replay(dict(doc, statement=forged), forged, allow_bounds=True)

    def test_filter_batch_and_numeric_sign_control(self):
        from check_proof_v1 import canonical
        p = {"kind": "positiveRealHingeV1", "rows": 2, "columns": 2,
             "rowMajor": ["2", "1", "-2", "1"], "signs": ["-1", "1"]}
        target = {"type": "positiveRealFilterOptimum", "value": "1",
                  "problemSha256": "47cd74f5023c28b8b23cc49a2b638c63d58c5cf6ba00239d5e3b49a5e3d76143"}
        w = {"sign": "1", "value": "1", "a": ["1", "-1"], "boundary": "l1",
             "lower": [{"sign": "-1", "box": [[1, "1"]]}, {"sign": "1", "box": [[0, "1"]]}]}
        doc = certificate("positiveRealFilterProblem", p, target["type"], w, target)
        with tempfile.TemporaryDirectory() as work:
            proof_path, goal_path = Path(work)/"0.proof", Path(work)/"0.goal"
            proof_path.write_bytes(canonical(doc))
            goal_path.write_bytes(canonical(target))
            self.assertIsNone(check_pair(proof_path, goal_path))
            self.assertEqual(check_pair(proof_path, goal_path, allow_filter=True).encode(), goal_path.read_bytes())
            p["signs"] = [-1, 1]
            proof_path.write_bytes(canonical(doc))
            self.assertIsNone(check_pair(proof_path, goal_path, allow_filter=True))


    def test_batch_distinguishes_invalid_evidence_from_harness_failures(self):
        case = self.fixtures / "signed-gram"
        source, target = case / "proof.json", case / "goal.json"
        self.assertEqual(check_pair(source, target).encode(), target.read_bytes())
        with tempfile.TemporaryDirectory() as work:
            bad = Path(work) / "malformed"
            bad.write_bytes(source.read_bytes() + b"\n")
            self.assertIsNone(check_pair(bad, target))
            with self.assertRaises(FileNotFoundError):
                check_pair(bad, Path(work) / "missing")
        with patch("check_proof_v1_batch.replay", side_effect=RuntimeError("oracle failure")):
            with self.assertRaisesRegex(RuntimeError, "oracle failure"):
                check_pair(source, target)

    def test_rejects_both_kinds_of_goal_substitution(self):
        proof, goal = self.fixture("signed-gram")
        wrong_goal = {**goal, "quadraticValue": "-1"}
        with self.assertRaisesRegex(ReplayError, "independently supplied goal"):
            replay(proof, wrong_goal)
        with self.assertRaisesRegex(ReplayError, "declared proposition"):
            replay({**proof, "statement": wrong_goal}, goal)

    def test_rejects_wrong_gram_determinant(self):
        proof, goal = self.fixture("signed-gram")
        witness = next(step for step in proof["steps"] if step["rule"] == "explicitGramWitness")
        witness["witness"]["gramDeterminant"] = "2"
        with self.assertRaisesRegex(ReplayError, "Gram determinant"):
            replay(proof, goal)

    def test_rejects_residual_equal_to_squared_shift(self):
        proof, goal = self.fixture("shifted-factor")
        proof["steps"][0]["witness"][0][0] = "3"
        proof["statement"]["matrix"][0][0] = "3"
        goal["matrix"][0][0] = "3"
        with self.assertRaisesRegex(ReplayError, "strict bound"):
            replay(proof, goal)

    def test_rejects_noncanonical_fraction(self):
        proof, goal = self.fixture("shifted-factor")
        proof["steps"][-1]["witness"]["shift"] = "2/2"
        with self.assertRaisesRegex(ReplayError, "noncanonical rational"):
            replay(proof, goal)

    def test_rejects_unrelated_or_forward_steps(self):
        proof, goal = self.fixture("signed-gram")
        with self.assertRaisesRegex(ReplayError, "unreachable proof step"):
            replay({**proof, "steps": [
                {"id": "unrelated", "rule": "rationalScalar", "premises": [], "witness": "0"},
                *proof["steps"],
            ]}, goal)
        proof["steps"] = [proof["steps"][-1], *proof["steps"][:-1]]
        with self.assertRaisesRegex(ReplayError, "forward premise"):
            replay(proof, goal)

    def test_reads_canonical_bytes_and_rejects_duplicates_or_crlf(self):
        raw = (self.fixtures / "signed-gram" / "proof.json").read_bytes()
        with tempfile.TemporaryDirectory() as directory:
            altered = Path(directory) / "proof.json"
            altered.write_bytes(raw.replace(b"\n", b"\r\n"))
            with self.assertRaisesRegex(ReplayError, "canonical UTF-8 JSON"):
                read_wire(altered)
            altered.write_bytes(b'{\n  "format": "",' + raw[1:])
            with self.assertRaisesRegex(ReplayError, "duplicate JSON key"):
                read_wire(altered)

    def test_spectral_shift_uses_the_physical_metric_and_full_complement(self):
        source = [["1", "1"], ["1", "1"]]
        goal = {"type": "matrixLowerBound", "matrix": source, "lowerBound": "-12"}
        core = {"columns": [["1", "1"]], "coordinates": [["1/2", "1/2"]],
                "projector": [["1/2", "1/2"], ["1/2", "1/2"]]}
        facts = [step("matrix", "rationalSymmetricMatrix", source),
                 step("core", "orthogonalCore", core, "matrix"),
                 step("shift", "rationalScalar", "12"),
                 step("leak", "wholeComplementLeakage", {"eta": "0"}, "core", "shift"),
                 step("psd", "shiftedCorePsd", {"lower": [["1"]], "diagonal": ["26"]}, "core", "shift"),
                 step("root", "spectralCoreShift", None, "leak", "psd")]
        self.assertEqual(replay(proof(facts, goal), goal), goal)
        facts[4]["witness"]["diagonal"] = ["15"]
        with self.assertRaisesRegex(ReplayError, "wrong congruence"):
            replay(proof(facts, goal), goal)
        facts[4]["witness"]["diagonal"] = ["26"]
        # A perturbation entirely in the orthogonal complement preserves the core form.
        facts[0]["witness"] = [["-4", "6"], ["6", "-4"]]
        changed_goal = {**goal, "matrix": facts[0]["witness"]}
        with self.assertRaisesRegex(ReplayError, "whole-complement leakage"):
            replay(proof(facts, changed_goal), changed_goal)
        facts[0]["witness"] = source
        facts.insert(3, step("sameShift", "rationalScalar", "12"))
        facts[5]["premises"][-1] = "sameShift"
        with self.assertRaisesRegex(ReplayError, "same core and shift"):
            replay(proof(facts, goal), goal)

    def test_schur_checks_predecessor_coupling_and_strict_energy(self):
        source = [["1", "-1", "0"], ["-1", "1", "1"], ["0", "1", "2"]]
        w = {"predecessorLdl": {"lower": [["1", "0"], ["-1", "1"]], "diagonal": ["1", "0"]},
             "kernel": ["1", "1"], "scale": "-2"}
        goal = {"type": "notPositiveSemidefinite", "matrix": source, "witness": ["-2", "-2", "1"],
                "quadraticValue": "-2"}
        def replay_shell(witness):
            return replay(certificate("rationalSymmetricMatrix", source, "singularSchurWitness", witness, goal), goal)
        self.assertEqual(replay_shell(w), goal)
        for altered in ({**w, "kernel": ["0", "1"]}, {**w, "scale": "-1"},
                        {**w, "kernel": ["0", "0"]},
                        {**w, "predecessorLdl": {**w["predecessorLdl"], "diagonal": ["1", "1"]}}):
            with self.subTest(altered=altered), self.assertRaises(ReplayError):
                replay_shell(altered)

    def test_stopping_paths_include_leaves_before_delay_and_require_exact_cover(self):
        nodes = [{"kind": "fork", "cost": "-1", "left": 1, "right": 2},
                 {"kind": "fork", "cost": "0", "left": 3, "right": 4},
                 {"kind": "leaf", "cost": "2"}, {"kind": "leaf", "cost": "3"},
                 {"kind": "leaf", "cost": "1"}]
        def tree(delay, limit, rule, witness, kind):
            problem = {"nodes": nodes, "delay": delay, "limit": limit}
            target = {"type": kind, "problem": problem}
            return replay(certificate("stoppingTreeProblem", problem, rule, witness, target), target)
        cover = lambda chosen, delay=1: tree(delay, "2", "stoppingCover", {"cover": chosen}, "stoppingCoverExists")
        path = lambda chosen: tree(2**32-1, "2", "strictHighPath", {"path": chosen}, "strictHighPathExists")
        self.assertEqual(cover([1, 2])["type"], "stoppingCoverExists")
        self.assertEqual(path([0, 1, 3])["type"], "strictHighPathExists")
        for check in (lambda: cover([0]), lambda: cover([1]), lambda: cover([1, 2, 4]),
                      lambda: cover([1, 2], 2), lambda: path([0, 2]), lambda: path([0, 3]),
                      lambda: path([0, 1]), lambda: path([False, 1, 3])):
            with self.assertRaises(ReplayError):
                check()
        nodes[0]["left"] = 2
        with self.assertRaises(ReplayError):
            cover([1, 2])

    def test_original_linear_system_and_type_sensitive_goals(self):
        system = {"variables": 0, "matrix": [[], []], "rhs": ["0", "-1/2"]}
        goal = {"type": "linearSystemInconsistent", "system": system}
        document = certificate("rationalLinearSystem", system, "linearInconsistency", {"left": ["0", "2"]}, goal)
        self.assertEqual(replay(document, goal), goal)
        with self.assertRaisesRegex(ReplayError, "independently supplied"):
            replay(document, {**goal, "system": {**system, "variables": False}})
        document["steps"][-1]["witness"] = {"left": ["1", "0"]}
        with self.assertRaisesRegex(ReplayError, "does not contradict"):
            replay(document, goal)

    def test_linear_policy_version_two(self):
        policy = {"format": LINEAR_POLICY, "allowedAssumptions": [], "allowedRules": list(LINEAR_RULES),
                  "limits": dict(LINEAR_LIMITS)}

        def wide(n):
            row = ["1"] * n
            system = {"variables": n, "matrix": [row, row], "rhs": ["1", "2"]}
            goal = {"type": "linearSystemInconsistent", "system": system}
            return certificate("rationalLinearSystem", system, "linearInconsistency", {"left": ["1", "-1"]}, goal), goal

        narrow = {**policy, "limits": {**LINEAR_LIMITS, "maxLinearDimension": 24}}
        with self.assertRaises(PolicyRefusal) as denied:
            replay(*wide(25), linear_policy=narrow)
        error = denied.exception
        self.assertEqual((error.category, error.limit, error.phase), ("resource_limit", "maxLinearDimension", "replay"))
        packet, goal = wide(300)
        with self.assertRaises(ReplayError):
            replay(packet, goal)
        self.assertEqual(replay(packet, goal, linear_policy=policy), goal)
        with self.assertRaises(ReplayError):
            replay(packet, goal)
        small, small_goal = wide(3)
        self.assertEqual(replay(small, small_goal), replay(small, small_goal, linear_policy=policy))
        self.assertEqual(replay(*wide(1024), linear_policy=policy)["type"], "linearSystemInconsistent")
        with self.assertRaises(ReplayError):
            replay(*wide(1025), linear_policy=policy)
        for change in ({"format": "riemann-encabulator/rust-proof-policy-v1"},
                       {"allowedRules": [*LINEAR_RULES, "positiveByLdl"]},
                       {"limits": {**LINEAR_LIMITS, "maxLinearDimension": 1025}},
                       {"limits": {**LINEAR_LIMITS, "maxLinearDimension": 23}},
                       {"limits": {**LINEAR_LIMITS, "maxLinearDimension": 299}},
                       {"allowedAssumptions": ["x"]}):
            with self.subTest(change=change), self.assertRaises(ReplayError):
                replay(packet, goal, linear_policy={**policy, **change})
        wrong = copy.deepcopy(packet)
        wrong["steps"][1]["witness"]["left"] = ["1", "1"]
        with self.assertRaises(ReplayError):
            replay(wrong, goal, linear_policy=policy)

    def test_result_scalar_is_exact_to_the_verifier_ceiling(self):
        large = 10**4500
        self.assertEqual(result_scalar(Fraction(-large, large + 1)), "-1" + "0"*4500 + "/1" + "0"*4499 + "1")
        self.assertEqual(len(result_scalar(2**16_384 - 1)), 4_933)
        for value in (Fraction(1, 2**16_384), -(2**16_384)):
            with self.assertRaisesRegex(ReplayError, "component bit ceiling"):
                result_scalar(value)

    def test_sos_replays_complete_polynomial_and_trailing_factor_zero(self):
        poly = ["1", "-2", "2", "-2", "1"]
        goal = {"type": "polynomialNonnegative", "coefficients": poly}
        def check(squares):
            return replay(certificate("rationalPolynomial", poly, "sumOfSquares", {"squares": squares}, goal), goal)
        self.assertEqual(check([["1", "-1"], ["0", "1", "-1", "0"]]), goal)
        with self.assertRaisesRegex(ReplayError, "do not reproduce"):
            check([["1", "-1"]])
        with self.assertRaisesRegex(ReplayError, "exceeds target"):
            check([["1", "-1", "0", "1"]])

    def test_ldl_and_all_standard_form_lp_alternatives(self):
        source = [["2", "2"], ["2", "3"]]
        goal = {"type": "positiveDefinite", "matrix": source}
        w = {"lower": [["1", "0"], ["1", "1"]], "diagonal": ["2", "1"]}
        self.assertEqual(replay(certificate("rationalSymmetricMatrix", source, "positiveByLdl", w, goal), goal), goal)
        w["diagonal"][1] = "0"
        with self.assertRaisesRegex(ReplayError, "congruence diagonal"):
            replay(certificate("rationalSymmetricMatrix", source, "positiveByLdl", w, goal), goal)
        for problem, witness, result, forged in [
                ({"objective": ["2", "3"], "constraints": [["1", "1"], ["2", "2"]], "rhs": ["1", "2"]},
                 {"kind": "optimal", "primal": ["1", "0"], "dual": ["0", "1"]},
                 {"type": "linearProgramOptimal", "point": ["1", "0"], "value": "2"}, {"dual": ["0", "0"]}),
                ({"objective": ["0"], "constraints": [["1"]], "rhs": ["-1"]},
                 {"kind": "infeasible", "dual": ["3"]}, {"type": "linearProgramInfeasible"}, {"dual": ["-3"]}),
                ({"objective": ["-1", "1"], "constraints": [], "rhs": []},
                 {"kind": "unbounded", "primal": ["0", "0"], "ray": ["1", "0"]},
                 {"type": "linearProgramUnbounded"}, {"ray": ["1", "1"]})]:
            with self.subTest(result=result):
                target = {**result, "problem": problem}
                doc = certificate("linearProgramProblem", problem, "linearProgramCertificate", witness, target)
                self.assertEqual(replay(doc, target), target)
                doc["steps"][-1]["witness"] = {**witness, **forged}
                with self.assertRaises(ReplayError):
                    replay(doc, target)


if __name__ == "__main__":
    if len(sys.argv) not in (1, 2):
        raise SystemExit("usage: python test_check_proof_v1.py [generated fixture directory]")
    if len(sys.argv) == 2:
        ProofV1OracleTests.fixtures = Path(sys.argv[1])
    unittest.main(argv=[sys.argv[0]], verbosity=2)
