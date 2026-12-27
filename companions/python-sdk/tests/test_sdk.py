import hashlib
import subprocess
import sys
import unittest
from decimal import localcontext
from fractions import Fraction
from pathlib import Path
from unittest.mock import patch

from encabulator_proof import (
    ConditionalVerificationReceipt,
    ProofVerifier,
    VerificationStatus,
    VerifierInvocationError,
    VerifierProtocolError,
    VerifierTimeout,
    canonical_bytes,
    filter_bounds_goal,
    filter_goal,
    rational,
)


def digest(value):
    return hashlib.sha256(value).hexdigest()


class WireTests(unittest.TestCase):
    def test_caller_supplied_filter_goal(self):
        problem = {"kind": "positiveRealHingeV1", "rows": 2, "columns": 2,
                   "rowMajor": ["2", "1", "-2", "1"], "signs": ["-1", "1"]}
        raw = canonical_bytes(problem)
        goal = filter_goal(raw, value=Fraction(2, 2))
        self.assertEqual(goal, canonical_bytes({
            "type": "positiveRealFilterOptimum", "value": "1",
            "problemSha256": "47cd74f5023c28b8b23cc49a2b638c63d58c5cf6ba00239d5e3b49a5e3d76143",
        }))
        for data in (raw[:-1], canonical_bytes({**problem, "signs": [-1, 1]}),
                     canonical_bytes({**problem, "columns": 1}),
                     canonical_bytes({**problem, "rows": 4097})):
            with self.assertRaises(ValueError):
                filter_goal(data, value=1)
        with self.assertRaises(TypeError):
            filter_goal(raw, value=1.0)

    def test_filter_policy_is_an_explicit_minimal_policy(self):
        v = ProofVerifier("unused")
        original = {"format": "riemann-encabulator/rust-proof-policy-v1", "allowedAssumptions": [],
                    "allowedRules": ["rationalScalar"], "limits": {"maxDimension": 2}}
        with patch.object(v, "policy", return_value=canonical_bytes(original)):
            self.assertEqual(v.filter_policy(), canonical_bytes({
                **original, "allowedRules": ["positiveRealFilterOptimum", "positiveRealFilterProblem"]}))
            self.assertEqual(v.policy(), canonical_bytes(original))

    def test_filter_interval_targets_and_policy(self):
        raw = canonical_bytes({"kind": "positiveRealHingeV1", "rows": 1, "columns": 1,
                               "rowMajor": ["1"], "signs": ["1"]})
        for lo in (Fraction(2, 4), 1):
            goal = filter_bounds_goal(raw, lower=lo, upper=1)
            self.assertEqual(goal, canonical_bytes({
                "type": "positiveRealFilterBoundsV1", "lower": rational(lo),
                "upper": "1", "problemSha256": digest(raw),
            }))
            self.assertNotEqual(goal, filter_goal(raw, value=1))
        for lo, hi in [(-1, 0), (1, 0)]:
            with self.assertRaises(ValueError):
                filter_bounds_goal(raw, lower=lo, upper=hi)
        with self.assertRaises(ValueError):
            filter_bounds_goal(raw[:-1], lower=0, upper=1)
        for invalid in [True, 1.0, "1"]:
            with self.assertRaises(TypeError):
                filter_bounds_goal(raw, lower=0, upper=invalid)

        client = ProofVerifier("unused")
        settings = {"format": "riemann-encabulator/rust-proof-policy-v1", "allowedAssumptions": [],
                    "allowedRules": ["positiveRealFilterBoundsV1", "positiveRealFilterProblem"],
                    "limits": {"maxDimension": 2}}
        policy = canonical_bytes(settings)
        with patch.object(client, "_policy", return_value=policy) as emit:
            self.assertEqual(client.bounds_policy(), policy)
            emit.assert_called_once_with("bounds-policy", settings["format"])
        wider = canonical_bytes({**settings, "allowedRules": settings["allowedRules"] + ["rationalScalar"]})
        with patch.object(client, "_policy", return_value=wider), self.assertRaises(VerifierProtocolError):
            client.bounds_policy()

    def test_linear_policy_is_version_two_and_linear_only(self):
        client = ProofVerifier("unused")
        rules = ["linearInconsistency", "linearProgramCertificate", "linearProgramProblem", "rationalLinearSystem"]
        settings = {"format": "riemann-encabulator/rust-proof-policy-v2", "allowedAssumptions": [],
                    "allowedRules": rules, "limits": {"maxDimension": 24, "maxLinearDimension": 1024}}
        policy = canonical_bytes(settings)
        with patch.object(client, "_policy", return_value=policy) as emit:
            self.assertEqual(client.linear_policy(), policy)
            emit.assert_called_once_with("linear-policy", settings["format"])
        for changed in ({"allowedRules": rules + ["positiveByLdl"]}, {"allowedAssumptions": ["x"]}):
            with (patch.object(client, "_policy", return_value=canonical_bytes({**settings, **changed})),
                  self.assertRaises(VerifierProtocolError)):
                client.linear_policy()

    def test_exact_canonical_encoding(self):
        value = {"z": [Fraction(-4, 6), Fraction(2), None], "a": {"code": 2, "text": "é"}}
        expected = (
            '{\n  "a": {\n    "code": 2,\n    "text": "é"\n  },\n'
            '  "z": [\n    "-2/3",\n    "2",\n    null\n  ]\n}\n'
        ).encode()
        self.assertEqual(canonical_bytes(value), expected)
        self.assertEqual(rational(10**99), "1" + "0" * 99)
        self.assertEqual(rational(Fraction(0, -3)), "0")

    def test_exact_results_above_python_decimal_digit_guard(self):
        n = 10**4500
        expected = "-1" + "0" * 4500 + "/1" + "0" * 4499 + "1"
        with localcontext() as context:
            context.prec = 2
            self.assertEqual(rational(-n), "-1" + "0" * 4500)
            self.assertEqual(canonical_bytes(Fraction(-n, n + 1)), canonical_bytes(expected))
        self.assertEqual(len(rational(2**16_384 - 1)), 4_933)
        for value in (2**16_384, Fraction(1, 2**16_384)):
            with self.assertRaisesRegex(ValueError, "bit ceiling"):
                rational(value)

    def test_rejects_nonexact_or_unbounded_wire_metadata(self):
        for value in (0.5, True, float("nan"), {1: "not a string key"}):
            with self.subTest(value=value), self.assertRaises(TypeError):
                canonical_bytes(value)
        with self.assertRaises(TypeError):
            rational(0.125)
        with self.assertRaises(ValueError):
            canonical_bytes({"index": 2**53})
        with self.assertRaises(ValueError):
            canonical_bytes("x" * 1_048_576)
        nested = {}
        for _ in range(13):
            nested = [nested]
        with self.assertRaises(ValueError):
            canonical_bytes(nested)


class ClientTests(unittest.TestCase):
    def setUp(self):
        self.proof = canonical_bytes({"steps": []})
        self.statement = {"type": "declared test goal", "value": "3/7"}
        self.goal = canonical_bytes(self.statement)
        self.policy = canonical_bytes({"format": "riemann-encabulator/rust-proof-policy-v1"})
        self.value = {
            "format": "riemann-encabulator/verification-receipt-v1",
            "status": "established",
            "statement": self.statement,
            "usedAssumptions": [],
            "work": 9,
            "proofSha256": digest(self.proof),
            "goalSha256": digest(self.goal),
            "policySha256": digest(self.policy),
            "registrySha256": "a" * 64,
            "verifierSourceSha256": "b" * 64,
        }
        self.verifier = ProofVerifier("trusted-verifier", timeout_seconds=2)

    def verify_with(self, code, output, verifier=None):
        def run(argv, *, stdin, stdout, stderr, timeout, check):
            self.assertEqual(argv[:2], ["trusted-verifier", "verify"])
            self.assertEqual(timeout, 2)
            self.assertFalse(check)
            self.assertEqual(stdin, subprocess.DEVNULL)
            self.assertEqual(stderr, subprocess.DEVNULL)
            paths = [Path(p) for p in argv[2:]]
            self.assertEqual(
                [p.read_bytes() for p in paths], [self.proof, self.goal, self.policy]
            )
            self.assertEqual(len({p.parent for p in paths}), 1)
            stdout.write(output)
            return subprocess.CompletedProcess(argv, code)

        with patch("encabulator_proof._client.subprocess.run", side_effect=run):
            return (verifier or self.verifier).verify(
                self.proof, goal=self.goal, policy=self.policy
            )

    def test_checks_established_receipt_and_canonical_digest(self):
        output = canonical_bytes(self.value)
        verifier = ProofVerifier(
            "trusted-verifier",
            timeout_seconds=2,
            expected_registry_sha256="a" * 64,
            expected_verifier_source_sha256="b" * 64,
        )
        result = self.verify_with(0, output, verifier)
        self.assertIs(result.status, VerificationStatus.ESTABLISHED)
        receipt = result.receipt
        self.assertEqual(receipt.canonical_bytes, output)
        self.assertEqual(receipt.receipt_sha256, digest(output))
        self.assertEqual(receipt.proof_sha256, digest(self.proof))
        self.assertEqual(receipt.goal_sha256, digest(self.goal))
        self.assertEqual(receipt.policy_sha256, digest(self.policy))
        self.assertIs(receipt.statement_bytes, self.goal)
        self.assertEqual(receipt.statement, self.statement)
        self.assertEqual(receipt.work, 9)

    def test_conditional_replay_retains_only_used_authorized_antecedents(self):
        atom = {"type": "matrixLowerBound", "matrix": [["2"]], "lowerBound": "1"}
        statement = {"type": "positiveDefinite", "matrix": [["2"]]}
        allowed = [statement, atom]
        goal = canonical_bytes({"format": "riemann-encabulator/conditional-goal-v1",
                                "antecedents": allowed, "consequent": statement})
        proof = canonical_bytes({"format": "riemann-encabulator/conditional-proof-v1",
                                 "steps": [{"rule": "assume", "hypothesis": 1},
                                           {"rule": "positiveFromLowerBound", "premise": 0}]})
        policy = canonical_bytes({"format": "riemann-encabulator/conditional-policy-v1",
                                  "allowedAssumptions": allowed})
        value = {**self.value, "format": "riemann-encabulator/conditional-receipt-v1", "status": "conditional",
                 "statement": statement, "usedAssumptions": [atom], "usedAntecedentIndices": [1],
                 "proofSha256": digest(proof), "goalSha256": digest(goal), "policySha256": digest(policy)}

        def verify(output, client=self.verifier):
            def invoke(command, *paths):
                self.assertEqual(command, "verify-conditional")
                self.assertEqual([p.read_bytes() for p in paths], [proof, goal, policy])
                return 0, canonical_bytes(output), output
            with patch.object(client, "_run", side_effect=invoke):
                return client.verify_conditional(proof, sequent=goal, policy=policy)

        result = verify(value)
        self.assertIs(result.status, VerificationStatus.CONDITIONAL)
        receipt = result.receipt
        self.assertIsInstance(receipt, ConditionalVerificationReceipt)
        self.assertIs(receipt.status, VerificationStatus.CONDITIONAL)
        self.assertEqual(receipt.statement_bytes, canonical_bytes(statement))
        self.assertEqual(receipt.sequent_bytes, goal)
        self.assertEqual(receipt.used_assumptions, (atom,))
        self.assertEqual(receipt.used_antecedent_indices, (1,))
        for update in (
            {"status": "established", "usedAssumptions": [], "usedAntecedentIndices": []},
            {"usedAssumptions": [statement], "usedAntecedentIndices": [0]},
            {"usedAssumptions": allowed, "usedAntecedentIndices": [0, 1]},
            {"goalSha256": digest(canonical_bytes(statement))}, {"statement": atom},
            {"format": "riemann-encabulator/verification-receipt-v1"},
        ):
            with self.subTest(update=update), self.assertRaises(VerifierProtocolError):
                verify({**value, **update})
        with self.assertRaises(VerifierProtocolError):
            verify(value, ProofVerifier(expected_registry_sha256="0" * 64))
        closed = canonical_bytes({"format": "riemann-encabulator/conditional-proof-v1",
                                  "steps": [{"rule": "closedReplay", "proof": "{}"}]})
        grounded_value = {**value, "status": "established", "usedAssumptions": [], "usedAntecedentIndices": [],
                          "proofSha256": digest(closed)}
        with patch.object(self.verifier, "_run", return_value=(0, canonical_bytes(grounded_value), grounded_value)):
            grounded = self.verifier.verify_conditional(closed, sequent=goal, policy=policy)
        self.assertIs(grounded.status, VerificationStatus.ESTABLISHED)
        self.assertEqual(grounded.receipt.used_assumptions, ())

    def test_rejects_mismatched_hashes_statement_and_policy_pins(self):
        for field in ("proofSha256", "goalSha256", "policySha256"):
            with self.subTest(field=field), self.assertRaises(VerifierProtocolError):
                self.verify_with(0, canonical_bytes({**self.value, field: "0" * 64}))
        for invalid in (
            {**self.value, "statement": {"type": "different", "value": "3/7"}},
            {**self.value, "usedAssumptions": ["external"]},
            {**self.value, "registrySha256": "A" * 64},
        ):
            with self.subTest(invalid=invalid), self.assertRaises(VerifierProtocolError):
                self.verify_with(0, canonical_bytes(invalid))
        for keyword in ("expected_registry_sha256", "expected_verifier_source_sha256"):
            with self.subTest(keyword=keyword), self.assertRaises(VerifierProtocolError):
                verifier = ProofVerifier("trusted-verifier", timeout_seconds=2, **{keyword: "0" * 64})
                self.verify_with(0, canonical_bytes(self.value), verifier)

    def test_reports_distinct_statuses_and_rejects_exit_disagreement(self):
        for code, status, phase in (
            (1, VerificationStatus.INVALID_INPUT, "proof"),
            (1, VerificationStatus.REJECTED, "replay"),
            (1, VerificationStatus.UNSUPPORTED, "policy"),
            (1, VerificationStatus.RESOURCE_LIMIT, "goal"),
            (2, VerificationStatus.INPUT_ERROR, "cli"),
        ):
            output = canonical_bytes({"status": status.value, "phase": phase, "message": "diagnostic"})
            with self.subTest(status=status):
                result = self.verify_with(code, output)
                self.assertIs(result.status, status)
                self.assertIsNone(result.receipt)
                self.assertEqual(result.phase, phase)
                self.assertEqual(result.message, "diagnostic")
                with self.assertRaises(VerifierProtocolError):
                    self.verify_with(2 if code == 1 else 1, output)
        with self.assertRaises(VerifierProtocolError):
            self.verify_with(1, canonical_bytes(self.value))

    def test_rejects_malformed_noncanonical_or_oversized_binary_output(self):
        good = canonical_bytes(self.value)
        for data in (
            b"",
            b"\xff",
            b'{"work": 1.0}\n',
            b'{"work": NaN}\n',
            b'{\n  "work": 1,\n  "work": 1\n}\n',
            good + b"\n",
            b"x" * 1_048_577,
        ):
            with self.subTest(prefix=data[:40]), self.assertRaises(VerifierProtocolError):
                self.verify_with(0, data)

    def test_policy_returns_exact_binary_bytes(self):
        def run(argv, *, stdout, **kwargs):
            self.assertEqual(argv, ["trusted-verifier", "policy"])
            stdout.write(self.policy)
            return subprocess.CompletedProcess(argv, 0)
        with patch("encabulator_proof._client.subprocess.run", side_effect=run):
            self.assertEqual(self.verifier.policy(), self.policy)

    def test_goal_policy_and_proof_bytes_are_explicit(self):
        with self.assertRaises(TypeError):
            self.verifier.verify(self.proof, policy=self.policy)
        with self.assertRaises(TypeError):
            self.verifier.verify(self.proof, goal=self.goal)
        with self.assertRaises(TypeError):
            self.verifier.verify(self.proof, goal=self.statement, policy=self.policy)
        with self.assertRaises(ValueError):
            self.verifier.verify(b"x" * 1_048_577, goal=self.goal, policy=self.policy)
        with self.assertRaises(ValueError):
            ProofVerifier(timeout_seconds=0)
        with self.assertRaises(ValueError):
            ProofVerifier(timeout_seconds=0.25)

    def test_process_timeout_and_missing_executable(self):
        with self.assertRaises(VerifierTimeout):
            ProofVerifier(sys.executable, timeout_seconds=1)._run(
                "-c", "import time; time.sleep(8)"
            )
        with patch("encabulator_proof._client.subprocess.run", side_effect=FileNotFoundError):
            with self.assertRaises(VerifierInvocationError):
                self.verifier.policy()


if __name__ == "__main__":
    unittest.main()
