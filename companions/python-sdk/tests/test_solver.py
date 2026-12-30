"""Independent solver and composition checks without a native producer."""
from copy import deepcopy
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from encabulator_proof import review_calculus, review_composition, solver_capabilities


ROOT = Path(__file__).resolve().parents[3]


def read(path):
    return json.loads((ROOT / path).read_bytes())


class SolverReviewTests(unittest.TestCase):
    def test_exact_capability_negotiation(self):
        caps = solver_capabilities(root=ROOT)
        self.assertEqual((caps["routes"], caps["goals"]), (70, 57))
        with patch("encabulator_proof.solver.subprocess.run") as run:
            run.return_value.returncode = 0
            run.return_value.stdout = json.dumps(caps).encode()
            self.assertEqual(solver_capabilities(root=ROOT, executable=__file__), caps)
            for key in caps:
                run.return_value.stdout = json.dumps({**caps, key: None}).encode()
                with self.assertRaises(ValueError):
                    solver_capabilities(root=ROOT, executable=__file__)

    def test_separate_proof_and_objective(self):
        request = read("qa/calculus/scale.request.json")
        evidence = read("qa/calculus/scale.evidence.json")
        review = review_calculus(request, evidence, root=ROOT)
        self.assertTrue(review.objective_met)
        self.assertFalse(review.formal)
        self.assertEqual(review.conclusion["cutoff"], 17211)
        self.assertEqual(review.scope, "finite_scale")
        changed = deepcopy(request)
        changed["objective"]["conclusion"]["cutoff"] = 17210
        second = review_calculus(changed, evidence, root=ROOT)
        self.assertFalse(second.objective_met)
        self.assertEqual(second.proof_sha256, review.proof_sha256)
        self.assertNotEqual(second.request_sha256, review.request_sha256)
        changed["objective"]["conclusion"] = {"aperture_ok": 1}
        self.assertFalse(review_calculus(changed, evidence, root=ROOT).objective_met)
        for key, value in (("max_bits", True), ("replay_work", review.replay_work - 1)):
            with self.assertRaises(ValueError):
                review_calculus(dict(request, limits={**request["limits"], key: value}), evidence, root=ROOT)
        changed["goal"]["level"] -= 1
        with self.assertRaises(ValueError):
            review_calculus(changed, evidence, root=ROOT)
        evidence["result"]["proof"]["work"] += 1
        with self.assertRaises(ValueError):
            review_calculus(request, evidence, root=ROOT)

    def test_independent_composition(self):
        request = read("companions/solver/examples/composition/strip_transfer.json")
        review = read("companions/mcp/src/encabulator_mcp/reviews.json")["strip_transfer"]
        proof = review["arguments"]["proof"]
        before = review_composition(request, proof, root=ROOT)
        self.assertEqual(before.method, "strip_transfer_v1")
        self.assertTrue(before.objective_met)
        self.assertFalse(before.formal)
        with self.assertRaises(ValueError):
            review_composition(read("companions/solver/examples/composition/pole_obstruction.json"),
                               proof, root=ROOT)
        proof["candidate"]["nodes"].pop()
        with self.assertRaises(ValueError):
            review_composition(request, proof, root=ROOT)


if __name__ == "__main__":
    unittest.main()
