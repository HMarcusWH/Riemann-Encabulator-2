#!/usr/bin/env python3
"""Exercise the exact Python oracle against the generated Lean replay fixtures."""

import sys
import tempfile
import unittest
from pathlib import Path

from check_proof_v1 import ReplayError, read_wire, replay


class ProofV1OracleTests(unittest.TestCase):
    def fixture(self, name):
        case = self.fixtures / name
        return read_wire(case / "proof.json"), read_wire(case / "goal.json")

    def test_receipt_fixtures_replay_to_separate_goals(self):
        for name in ("signed-gram", "shifted-factor"):
            with self.subTest(name=name):
                proof, goal = self.fixture(name)
                self.assertEqual(replay(proof, goal), goal)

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


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: python test_check_proof_v1.py <generated fixture directory>")
    ProofV1OracleTests.fixtures = Path(sys.argv[1])
    unittest.main(argv=[sys.argv[0]], verbosity=2)
