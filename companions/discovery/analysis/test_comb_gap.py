"""Finite signed comb controls for both assertion and feasibility requests."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import analysis_cli as api
import comb
import proof_graph as graph


def query(m, gap):
    return {"kind": "signed-comb", "spacing_inverse": m, "gap_steps": gap, "query": "feasibility/1"}


class SignedGap(unittest.TestCase):
    def test_domain_and_independent_witness_digests(self):
        # Reference products were expanded by signed shifts in Z[u]/(u^(N/2)+1)
        # and converted to the real basis before hashing the compact JSON.
        expected = {
            4: (116, "1c739d2e7509424aa53851e0cc7f57f56f6112c748fdf122962582ea4c242ed0"),
            8: (2364, "7b12f2a12d8381aaa51ab3fad31cd2f2e295479a476ed08931ed69c2be00a673"),
        }
        total = feasible = 0
        for m in (4, 8):
            n, h = m * m, m * m // 4
            for gap in range(m, n // 2 + 1):
                with self.subTest(m=m, gap=gap):
                    goal = query(m, gap)
                    legacy = dict(goal)
                    del legacy["query"]
                    total += 1
                    cert = comb.propose(goal)
                    result = comb.verify(goal, cert)
                    self.assertEqual(result["status"], "established")
                    self.assertIs(result["feasible"], gap <= h)
                    if gap > h:
                        self.assertEqual(result["obstruction"], "degree/1")
                        self.assertEqual(result["degree_bound"], n - 2 * gap)
                        self.assertEqual(result["required_roots"], 2 * gap - 1)
                        self.assertGreater(result["required_roots"], result["degree_bound"])
                        self.assertNotIn("lift", result)
                        with self.assertRaises(ArithmeticError):
                            comb.propose(legacy)
                        with self.assertRaises(ValueError):
                            comb.verify(legacy, cert)
                        for field in ("degree_bound", "required_roots"):
                            with self.assertRaises(ValueError):
                                comb.verify(goal, {**cert, field: cert[field] + 1})
                        continue

                    feasible += 1
                    self.assertEqual((len(api.wire(cert)), api.digest(cert)), expected[m])
                    self.assertEqual(cert, comb.propose(legacy))
                    self.assertEqual(result, dict(comb.verify(legacy, cert), feasible=True))
                    self.assertIn(h + 1, result["negative_off_grid"])
                    self.assertIn(h + 2, result["positive_off_grid"])
                    self.assertEqual(result["lift"]["status"], "conditional")
                    for i, reason in ((0, "inside the requested gap"), (h, "DFT eigenrelation failed")):
                        bad = deepcopy(cert)
                        bad["half_weights"][i][0] += 1
                        with self.assertRaisesRegex(ValueError, reason):
                            comb.verify(goal, bad)
        self.assertEqual((total, feasible), (30, 10))

    def test_replay_is_independent_and_cache_cannot_be_poisoned(self):
        positive, negative = query(8, 16), query(8, 17)
        proof = comb.propose(positive)
        proof["half_weights"][16][0] = 0
        self.assertEqual(comb.propose(positive)["half_weights"][16][0], 1)
        batch = {"kind": "all", "goals": [positive, negative, positive]}
        bundle = api.construct(batch)
        with patch.object(comb, "_endpoint", side_effect=AssertionError), \
                patch.object(comb, "propose", side_effect=AssertionError):
            report = api.replay(batch, bundle)
        self.assertEqual(report["unique_goals"], 2)
        self.assertEqual([r["feasible"] for r in report["results"]], [True, False, True])
        with self.assertRaises(ValueError):
            api.replay(dict(batch, goals=[negative, positive, positive]), bundle)

    def test_rejection_controls(self):
        positive, negative = query(4, 4), query(4, 8)
        bad_cutoff = {"obstruction": "degree/1", "degree_bound": 8, "required_roots": 7}
        with self.assertRaisesRegex(ValueError, "false signed-comb degree obstruction"):
            comb.verify(positive, bad_cutoff)
        cert = comb.propose(negative)
        for changes in ({"degree_bound": False}, {"degree_bound": 0.0}, {"required_roots": 15.0},
                        {"obstruction": "degree/2"}, {"half_weights": []}, {"extra": 0}):
            with self.assertRaises(ValueError):
                comb.verify(negative, dict(cert, **changes))
        with self.assertRaises(ValueError):
            comb.verify(negative, comb.propose(positive))
        with self.assertRaises(ValueError):
            comb.verify(query(4, 7), cert)
        for changes in ({"query": None}, {"query": False}, {"query": "feasibility/2"},
                        {"spacing_inverse": 16}, {"gap_steps": 3}, {"gap_steps": 9},
                        {"gap_steps": True}, {"extra": 0}):
            goal = dict(negative, **changes)
            with self.assertRaises(ValueError):
                comb.verify(goal, cert)
            with self.assertRaises(ValueError):
                comb.propose(goal)

    def test_graph_uses_the_finite_conclusion(self):
        for gap in (16, 17):
            plan = {"format": graph.GRAPH, "target": "comb",
                    "nodes": [{"id": "comb", "goal": query(8, gap)}]}
            evidence, _ = graph.construct(plan)
            result = graph.verify(plan, evidence)
            self.assertEqual(result["status"], "established")
            self.assertIs(result["conclusion"]["feasible"], gap == 16)
            self.assertEqual("lift" in result["conclusion"], gap == 16)

    def test_cli_mixed_batch_and_rejection(self):
        with TemporaryDirectory() as tmp:
            goal, proof = Path(tmp) / "goal.json", Path(tmp) / "proof.json"
            batch = {"kind": "all", "goals": [query(8, 16), query(8, 17)]}
            goal.write_bytes(api.wire(batch))

            def run(action, code):
                command = [sys.executable, "-B", api.__file__, action, goal, proof]
                p = subprocess.run(command, capture_output=True)
                self.assertEqual(p.returncode, code, (p.stdout, p.stderr))
                return json.loads(p.stdout)

            observed = run("prove", 0)
            self.assertEqual(observed, run("verify", 0))
            self.assertEqual([r["feasible"] for r in observed["results"]], [True, False])
            evidence = json.loads(proof.read_bytes())
            evidence["proofs"][api.digest(query(8, 17))]["required_roots"] += 1
            proof.write_bytes(api.wire(evidence))
            self.assertEqual(run("verify", 2)["status"], "rejected")


if __name__ == "__main__":
    unittest.main()
