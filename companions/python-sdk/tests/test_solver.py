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
        versions = read("qa/calculus/versions.json")
        self.assertEqual(caps, versions["solver_capabilities"])
        self.assertEqual((caps["routes"], caps["goals"]), (70, 57))
        with patch("encabulator_proof.solver.subprocess.run") as run:
            run.return_value.returncode = 0
            run.return_value.stdout = json.dumps(caps).encode()
            self.assertEqual(solver_capabilities(root=ROOT, executable=__file__), caps)
            run.return_value.stdout = json.dumps(dict(caps, solver=versions["previous"]["solver"])).encode()
            with self.assertRaisesRegex(ValueError, "solver capability mismatch"):
                solver_capabilities(root=ROOT, executable=__file__)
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

    def test_unknown_bracket_objectives(self):
        proof = read("companions/mcp/src/encabulator_mcp/reviews.json")["contact_crossing"]["arguments"]["proof"]
        crossing = next(n["evidence"] for n in proof["candidate"]["nodes"] if n["id"] == "bracket")
        tangent = read("qa/calculus/bracket-tangent.json")
        question = dict(crossing["question"], mode="direct", limits=tangent["request"]["limits"])
        for request, evidence, assessment, exists in (
                (question, crossing["evidence"], "exact", True),
                (tangent["request"], tangent["evidence"], "unresolved", None)):
            baseline = review_calculus(request, evidence, root=ROOT)
            self.assertTrue(baseline.objective_met)
            self.assertIsNone(baseline.conclusion["unique"])
            self.assertIs(baseline.conclusion["existence"], exists)
            for field in ("existence", "unique"):
                for value in (None, True, False, 1, 0):
                    for qualified in (False, True):
                        with self.subTest(assessment=assessment, field=field, want=value, qualified=qualified):
                            want = {field: value}
                            if qualified:
                                want["assessment"] = assessment
                            obj = dict(request["objective"], conclusion=want)
                            result = review_calculus(dict(request, objective=obj), evidence, root=ROOT)
                            self.assertIs(result.objective_met, field == "existence" and value is True and exists is True)
                            self.assertEqual(result.proof_sha256, baseline.proof_sha256)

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
