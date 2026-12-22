"""Cross-check MCP proof routes and reject goals changed after a successful plan."""

from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import sys
import unittest
from unittest.mock import patch
from typing import get_args

from encabulator_mcp import proofs


def complement_case():
    matrix = [["1", "0"], ["0", "1"]]
    return ("spectral-complement-budget",
            {"matrix": matrix, "columns": [["1", "0"]], "epsilon": "2", "gamma": "1"},
            {"type": "matrixLowerBound", "matrix": matrix, "lowerBound": "-2"})


class Proofs(unittest.TestCase):
    def setUp(self):
        self.input = deepcopy(proofs.EXAMPLES["verify_proof"])
        self.changed = {"type": "positiveDefinite", "matrix": [["2"]]}

    def test_exact_replay_and_rejection(self):
        accepted = proofs.verify_proof(**self.input)
        self.assertEqual(accepted["status"], "established")
        self.assertEqual(accepted["statement"], self.input["goal"])
        self.assertEqual(accepted["goalSha256"],
                         "82acc830544b2835a0e0267751d2e93e921210986796c6f08263a18f5313b684")
        self.assertEqual(proofs.verify_proof(self.input["proof"], self.changed)["status"], "rejected")
        self.input["proof"]["steps"][-1]["witness"]["diagonal"] = ["2"]
        self.assertEqual(proofs.verify_proof(**self.input)["status"], "rejected")

    def test_invalid_wire(self):
        for matrix_value in (True, 1.0, -1, 2**32, "1" * 1_048_576):
            with self.subTest(value_type=type(matrix_value).__name__), self.assertRaises(ValueError):
                proofs.verify_proof(self.input["proof"], {"matrix": [[matrix_value]]})
        with self.assertRaises(ValueError):
            proofs.verify_proof(**self.input, policy="allow_any")

        for policy in ("filter", "bounds"):
            self.assertEqual(proofs.verify_proof(**self.input, policy=policy)["status"], "rejected")

    def test_no_ambient_verifier(self):
        for value in ("", "encabulator-proof-verifier", str(Path.cwd())):
            with patch.dict(os.environ, ENCABULATOR_VERIFIER=value), self.assertRaises(ValueError):
                proofs.verify_native(**self.input)

    def test_complement_policy_is_narrow_and_canonical(self):
        sdk = proofs._load("_encabulator_sdk", "companions/python-sdk/src/encabulator_proof/__init__.py")
        base = {"format": "riemann-encabulator/rust-proof-policy-v1", "allowedAssumptions": [],
                "allowedRules": ["positiveByLdl"], "limits": {"maxSteps": 64}}
        expected = {**base, "allowedRules": ["rationalScalar", "rationalSymmetricMatrix",
                                              "wholeComplementBudgetShift"]}
        rejected = sdk.VerificationResult(status=sdk.VerificationStatus.REJECTED)
        with patch.dict(os.environ, ENCABULATOR_VERIFIER=sys.executable):
            with patch.object(sdk.ProofVerifier, "policy", return_value=sdk.canonical_bytes(base)), \
                    patch.object(sdk.ProofVerifier, "verify", return_value=rejected) as replay:
                proofs.verify_native(**self.input, policy="complement")
                self.assertEqual(replay.call_args.kwargs["policy"], sdk.canonical_bytes(expected))
            with self.assertRaises(ValueError):
                proofs.verify_native(**self.input, policy="complement", allowed_assumptions=[self.changed])

    def test_native_receipt_binding(self):
        # Exercise the actual SDK checks without invoking a native binary.
        sdk = proofs._load("_encabulator_sdk", "companions/python-sdk/src/encabulator_proof/__init__.py")
        policy = {"format": "riemann-encabulator/rust-proof-policy-v1"}
        policy_bytes = sdk.canonical_bytes(policy)
        result = proofs.verify_proof(**self.input)
        receipt = {
            "format": "riemann-encabulator/verification-receipt-v1", "status": "established",
            "statement": self.input["goal"], "usedAssumptions": [], "work": 1,
            "proofSha256": result["proofSha256"], "goalSha256": result["goalSha256"],
            "policySha256": sha256(policy_bytes).hexdigest(),
            "registrySha256": "1" * 64, "verifierSourceSha256": "2" * 64,
        }
        def replies():
            return [(0, policy_bytes, policy), (0, sdk.canonical_bytes(receipt), receipt)]
        with patch.dict(os.environ, ENCABULATOR_VERIFIER=sys.executable):
            with patch.object(sdk.ProofVerifier, "_run", side_effect=replies()):
                outcome = proofs.verify_native(**self.input)
                self.assertEqual(outcome["receipt"], receipt)
            receipt["proofSha256"] = "0" * 64
            with patch.object(sdk.ProofVerifier, "_run", side_effect=replies()):
                with self.assertRaisesRegex(ValueError, "valid, bound response"):
                    proofs.verify_native(**self.input)

    @unittest.skipUnless(os.environ.get("ENCABULATOR_VERIFIER"), "requires a trusted Rust executable")
    def test_native_bound_receipt(self):
        expected = proofs.verify_proof(**self.input)
        native = proofs.verify_native(**self.input)
        self.assertEqual(native["status"], "established")
        for key in ("goalSha256", "proofSha256", "statement"):
            self.assertEqual(native["receipt"][key], expected[key])
        rejected = proofs.verify_native(self.input["proof"], self.changed)
        self.assertEqual(rejected["status"], "rejected")
        self.assertNotIn("receipt", rejected)

    def test_linear_policy_version_two(self):
        root = Path(__file__).resolve().parents[3] / "qa/integration/beilinson-soule/obstruction-d5"
        proof, goal = (json.loads((root / name).read_bytes()) for name in ("proof.json", "goal.json"))
        self.assertEqual(proofs.verify_proof(proof, goal)["status"], "rejected")
        linear = proofs.verify_proof(proof, goal, policy="linear")
        self.assertEqual(linear["status"], "established")
        self.assertEqual(linear["statement"]["type"], "linearSystemInconsistent")
        self.assertEqual(proofs.verify_proof(**self.input, policy="linear")["status"], "rejected")
        changed = deepcopy(goal)
        changed["system"]["rhs"][0] = "7" if changed["system"]["rhs"][0] != "7" else "8"
        self.assertEqual(proofs.verify_proof(proof, changed, policy="linear")["status"], "rejected")
        if os.environ.get("ENCABULATOR_VERIFIER"):
            native = proofs.verify_native(proof, goal, policy="linear")
            self.assertEqual(native["status"], "established")
            self.assertEqual(native["receipt"]["goalSha256"], linear["goalSha256"])
            self.assertEqual(proofs.verify_native(proof, goal)["status"], "resource_limit")

    def test_relative_path_does_not_find_node(self):
        with patch.dict(os.environ, PATH="."), self.assertRaisesRegex(ValueError, "Node.js"):
            proofs.show_goal(self.changed)


@unittest.skipUnless(shutil.which("node"), "requires Node.js 22+")
class NodeProofs(unittest.TestCase):
    @unittest.skipUnless(os.environ.get("ENCABULATOR_VERIFIER"), "requires a trusted Rust executable")
    def test_native_complement_opt_in(self):
        family, problem, goal = complement_case()
        plan = proofs.plan_proof(family, problem, goal)
        self.assertEqual(proofs.verify_native(plan["proof"], goal)["status"], "rejected")
        native = proofs.verify_native(plan["proof"], goal, policy="complement")
        self.assertEqual(native["status"], "established")
        for key in ("statement", "proofSha256", "goalSha256"):
            self.assertEqual(native["receipt"][key], plan[key])
        changed = proofs.verify_native(plan["proof"], {**goal, "lowerBound": "-1"}, policy="complement")
        self.assertEqual(changed["status"], "rejected")
        self.assertNotIn("receipt", changed)

    def test_all_planner_families(self):
        examples = proofs.ROOT / "companions/proof-runtime/examples"
        cases = [complement_case()]
        for path in sorted(examples.glob("*.input.json")):
            name = path.name.removesuffix(".input.json")
            problem = json.loads(path.read_bytes())
            goal = json.loads((examples / (name + ".goal.json")).read_bytes())
            if name in ("linear-program-infeasible", "linear-program-unbounded"):
                # The archived manual certificates also include a witness. Ask
                # the planner for a fresh one from just the underlying problem.
                name, problem = "linear-program", problem["problem"]
            cases.append((name, problem, goal))
        self.assertEqual({name for name, _, _ in cases}, set(get_args(proofs.Family)))
        self.assertEqual(len(cases), 13)
        for family, problem, goal in cases:
            with self.subTest(family=family, conclusion=goal["type"]):
                plan = proofs.plan_proof(family, problem, goal)
                self.assertEqual(plan["status"], "established")
                replay = proofs.verify_proof(plan["proof"], goal)
                for key in ("status", "statement", "proofSha256", "goalSha256"):
                    self.assertEqual(plan[key], replay[key])

    def test_typed_construction_and_admission(self):
        with patch.dict(os.environ, NODE_OPTIONS="--intentionally-invalid"):
            typed = proofs.build_goal(**proofs.EXAMPLES["build_goal"])
        self.assertEqual(typed["status"], "constructed")
        display = proofs.show_goal(typed["goal"])
        self.assertEqual(display["formula"], typed["formula"])
        plan = proofs.plan_proof(**proofs.EXAMPLES["plan_proof"])
        self.assertEqual(typed["goalSha256"], plan["goalSha256"])
        self.assertEqual(proofs.admit_proof(plan["proof"], typed["goal"])["status"], "established")
        other = {"type": "positiveDefinite", "matrix": [["2"]]}
        changed = proofs.admit_proof(plan["proof"], other)
        self.assertEqual(changed["code"], "TARGET_MISMATCH")
        mismatch = proofs.plan_proof("positive-definite", {"matrix": [["1"]]}, other)
        self.assertEqual(mismatch["status"], "rejected")
        self.assertNotIn("proof", mismatch)

    def test_failed_search_has_no_proof(self):
        result = proofs.plan_proof("positive-definite", {"matrix": [["0"]]},
                                   {"type": "positiveDefinite", "matrix": [["0"]]})
        self.assertEqual(result["status"], "open_obligation")
        self.assertTrue(result["openObligations"])
        self.assertNotIn("proof", result)


if __name__ == "__main__":
    unittest.main()
