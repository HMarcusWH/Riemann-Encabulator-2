"""Per-claim scope and cross-plan sharing regressions."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import proof_graph as graph
import weil

HERE = Path(__file__).resolve().parent


def plan():
    return json.loads((HERE / "examples/graph-positivity.goal.json").read_bytes())


class ScopeTests(unittest.TestCase):
    def test_exact_claim_and_environment(self):
        request = plan()
        proof, _ = graph.construct(request)
        report = graph.audit_scope(request, proof)
        self.assertEqual(report["result"], graph.verify(request, proof))
        self.assertEqual(report["target"], graph.leaf.digest(request))
        self.assertEqual(report["nodes"][1]["claim_sha256"], report["result"]["claim_sha256"])
        self.assertEqual(report["nodes"][1]["depends_on"],
                         [{"id": "inertia", "claim_sha256": report["nodes"][0]["claim_sha256"]}])
        self.assertEqual(set(report["rules"]), {"leaf:spectral-auto", "edge:inertia-to-positivity"})
        self.assertIn("analysis/routing.py", report["sources"])
        self.assertNotIn(str(HERE), json.dumps(report))
        with patch.object(graph.checker_dependencies.CheckerFingerprints, "scoped_paths", return_value=None):
            with self.assertRaisesRegex(ValueError, "reviewed checker dependencies"):
                graph.audit_scope(request, proof)
        proof["proofs"]["inertia"]["proofs"].clear()
        with self.assertRaises(ValueError):
            graph.audit_scope(request, proof)

    def test_conditional_parent_is_preserved(self):
        goal = weil.samples()[3]
        goal["shift"] = "-100"
        request = {"format": graph.GRAPH, "target": "derived", "nodes": [
            {"id": "direction", "goal": goal},
            {"id": "derived", "rule": "positive-weil-direction", "parents": ["direction"], "parameters": {}}
        ]}
        proof, _ = graph.construct(request)
        report = graph.audit_scope(request, proof)
        pending = sorted(map(graph.leaf.digest, report["result"]["unresolved"]))
        self.assertTrue(pending)
        for node in report["nodes"]:
            self.assertEqual(node["status"], "conditional")
            self.assertEqual(node["unresolved"], pending)

    def test_scope_command(self):
        request = plan()
        proof, _ = graph.construct(request)
        with tempfile.TemporaryDirectory() as work:
            args = [sys.executable, "-B", str(HERE / "proof_graph.py"), "scope"]
            for name, value in [("goal", request), ("proof", proof)]:
                path = Path(work) / name
                path.write_bytes(graph.leaf.wire(value))
                args.append(str(path))
            result = json.loads(subprocess.check_output(args))
            self.assertEqual(result["format"], "encabulator/analysis-scope/1")
            self.assertEqual(result["result"], graph.verify(request, proof))

    def test_reuse_proposals_across_distinct_plans_only(self):
        first = plan()
        second = deepcopy(first)
        second["nodes"][0]["id"] = "renamed"
        second["nodes"][1]["parents"] = ["renamed"]
        third = deepcopy(second)
        third["nodes"][1]["parameters"]["interval"] = ["0", "1"]
        fourth = deepcopy(third)
        fourth["nodes"][0]["goal"]["coefficients"][0][0][0] = "2"
        cases = [first, second, third, fourth]
        with patch.object(graph, "_build_node", wraps=graph._build_node) as build:
            proofs, report = graph.construct_batch(cases)
        self.assertEqual(build.call_count, 5)
        self.assertEqual(report["shared_proposals"], 3)
        self.assertEqual(report["cache_replayed"], 0)
        self.assertEqual(graph.verify_batch(cases, proofs)["results"], report["results"])
        proofs[1]["proofs"]["renamed"]["proofs"].clear()
        self.assertTrue(proofs[0]["proofs"]["inertia"]["proofs"])
        with self.assertRaises(ValueError):
            graph.verify_batch(cases, proofs)
