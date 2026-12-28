"""W29–W50. Exercise the installed examples against their mathematical checkers.

Run python3 -IB -m unittest discover -s companions/mcp/tests -p test_analysis_guides.py
in an installed environment. Set ENCABULATOR_NATIVE to include the Rust methods.
"""
from copy import deepcopy
import os
import unittest
from unittest.mock import patch

from encabulator_mcp import composition, guidance, limits, registry, workflows
from encabulator_mcp.failures import ToolFailure


def call(name, **args):
    limits.client_call(name, args)
    data = registry.model(name).model_validate(args, strict=True).model_dump()
    result = registry.TOOLS[name](**data)
    if limits.result_bytes(result) > limits.RESULT_LIMIT:
        raise AssertionError(f"unusable result from {name}")
    return result


def linked(rows, key):
    return {item for row in rows.values() for item in row["links"].get(key, [])}


class AnalyticalGuides(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        registry.modules()
        cls.rows = {k: row for k, row in workflows.catalogue()["workflows"].items() if "W29" <= k <= "W50"}

    def test_examples_are_bound_to_advertised_tools(self):
        self.assertEqual(len(self.rows), 22)
        selected = {
            "W31": ("graph", "inertia-to-positivity"), "W32": ("goal", "spectral-complement"),
            "W37": ("graph", "energy-to-literal-moment"), "W40": ("graph", "weil-spectrum-bracket"),
            "W50": ("adapter", "graph_periods"),
        }
        for key, row in self.rows.items():
            for profile in row["profiles"]:
                with self.subTest(key=key, profile=profile):
                    active = guidance.lookup(profile, "workflow:" + key)
                    self.assertEqual(set(active["calls"]), set(row["tools"]))
                    self.assertTrue(set(active["calls"]) <= set(registry.advertised(profile)))
                    if active["entry"] is None:
                        self.assertEqual(active["availability"], "unavailable")
                        continue
                    entry = guidance.lookup(profile, active["entry"])
                    self.assertIn(entry["tool"], row["tools"])
                    args = entry["arguments"]
                    registry.model(entry["tool"]).model_validate(args, strict=True)
                    if key in selected and active["availability"] == "ready":
                        field, expected = selected[key]
                        value = args[field]
                        if field == "graph":
                            value = value["nodes"][-1]["rule"]
                        elif field == "goal":
                            value = value["kind"]
                        self.assertEqual(value, expected)
        for key in ("analysis:../", "graph:missing", "graph:../../goal.json"):
            with self.assertRaises(ToolFailure):
                guidance.lookup("analysis", key)
        with self.assertRaises(ToolFailure):
            guidance.lookup("solver", "graph:moment")

    def test_adapter_claims_have_registered_checkers_and_edges(self):
        catalogue = {item["adapter"]: item for item in call("case_adapters")["adapters"]}
        for key, row in self.rows.items():
            with self.subTest(key=key):
                edges = {}
                for name in row["links"].get("adapters", []):
                    self.assertTrue(catalogue[name]["checkers"])
                    edges.update(catalogue[name]["inference_rules"])
                self.assertEqual(set(edges), set(row["links"].get("case_inferences", [])))

    def test_every_leaf_replays_the_same_goal(self):
        leaves = linked(self.rows, "analysis_leaves")
        self.assertEqual(leaves, set(composition._graphs().leaf.PROFILES))
        self.assertGreaterEqual(len(leaves), 20)
        for kind in sorted(leaves):
            with self.subTest(kind=kind):
                guide = guidance.lookup("analysis", "analysis:" + kind)
                original = deepcopy(guide["arguments"]["goal"])
                self.assertEqual(original["kind"], kind)
                self.assertEqual(guide["tool"], "prove_analysis")
                proposed = call(guide["tool"], **guide["arguments"])
                evidence = proposed.pop("evidence")
                self.assertEqual(proposed.pop("goal"), original)
                checked = call("verify_analysis", goal=original, evidence=evidence)
                self.assertEqual(checked, proposed)
                self.assertEqual(checked["status"], "conditional" if kind == "weil-direction" else "established")

    def test_all_implications_and_negative_controls(self):
        api = composition._graphs()
        rules = sorted(linked(self.rows, "analysis_inferences"))
        self.assertEqual(set(rules), set(api.RULES))
        self.assertGreaterEqual(len(rules), 8)
        graphs = [guidance.lookup("analysis", "graph:" + k)["arguments"]["graph"] for k in rules]
        retained = deepcopy(graphs)
        batch = call("analysis_graph_batch", graphs=graphs)
        self.assertEqual(graphs, retained)
        proofs = batch["proofs"]
        verified = call("analysis_graph_batch", graphs=retained, proofs=proofs)
        self.assertEqual(verified["results"], batch["results"])
        self.assertEqual(verified["source_rebuilds"], 1)
        for rule, graph, result in zip(rules, graphs, verified["results"], strict=True):
            self.assertEqual(graph["nodes"][-1]["rule"], rule)
            self.assertEqual(result["rule"], rule)
            self.assertEqual(result["status"], "conditional" if rule == "positive-weil-direction" else "established")
            if rule == "positive-weil-direction":
                self.assertTrue(result["unresolved"])
                for premise in result["unresolved"]:
                    self.assertEqual(premise["subject_sha256"], api.leaf.digest(graph["nodes"][0]["goal"]))
            else:
                self.assertFalse(result["unresolved"])

        for rule in ("energy-to-literal-moment", "inertia-to-positivity", "weil-spectrum-bracket"):
            i = rules.index(rule)
            graph, evidence = graphs[i], proofs[i]
            options = {}
            changed = deepcopy(graph)
            if rule == "energy-to-literal-moment":
                changed["nodes"][-2]["parents"].reverse()
            elif rule == "inertia-to-positivity":
                changed["nodes"][0]["goal"]["coefficients"].reverse()
            else:
                changed["nodes"][0]["goal"]["aperture"] = "13"
                options["slack"] = guidance.lookup("analysis", "graph:weil")["portable_child"]["slack"]
            with self.assertRaisesRegex(ValueError, "foreign graph target|aperture"):
                call("check_analysis_graph", graph=changed, evidence=evidence)
            checked = call("check_analysis_graph", graph=graph, evidence=evidence, scope=True, **options)
            self.assertEqual(checked["scope"]["result"], verified["results"][i])
            for node, scope in zip(graph["nodes"], checked["scope"]["nodes"], strict=True):
                self.assertEqual(node["id"], scope["id"])
                expected = "edge:" + node["rule"] if "rule" in node else "leaf:" + node["goal"]["kind"]
                self.assertEqual(scope["rule"], expected)
                self.assertEqual(node.get("parents", []), [d["id"] for d in scope["depends_on"]])
            if options:
                # Keep the genuine target and change the order in its source transcript.
                bad = deepcopy(evidence)
                source = bad["proofs"]["source"]
                source["proofs"][source["target"]]["indices"].reverse()
                with self.assertRaisesRegex(ValueError, "source transcript mismatch"):
                    call("check_analysis_graph", graph=graph, evidence=bad)
                # The child establishes only positivity of a shifted rational matrix.
                child = checked["portable_child"]
                self.assertEqual(child["goal"]["type"], "positiveDefinite")
                self.assertEqual(child["replay"]["status"], "established")
                wrong = deepcopy(child["goal"])
                wrong["matrix"][0][0] = "0"
                self.assertEqual(call("verify_proof", goal=wrong, proof=child["proof"])["status"], "rejected")

    @unittest.skipUnless(os.environ.get("ENCABULATOR_NATIVE"), "requires native solver")
    def test_replay_each_linked_method_at_its_original_scope(self):
        for method in sorted(linked(self.rows, "methods")):
            with self.subTest(method=method):
                guide = guidance.lookup("solver", "solver:" + method)
                args = guide["arguments"]
                saved = deepcopy(args)
                decision = call("goal_solve", **args)
                self.assertEqual(args, saved)
                self.assertEqual(decision["route"], method)
                self.assertEqual(decision["scope"], saved["objective"]["scope"])
                self.assertTrue(decision["objective_met"])
                node = dict(id="root", adapter=guide["adapter"], goal=saved["goal"], objective=saved["objective"],
                            evidence=decision["evidence"], expected_parents=[], allowed_assumptions=[])
                with patch.dict(os.environ, {"ENCABULATOR_NATIVE": ""}):
                    result = call("case_replay", nodes=[node])
                    self.assertTrue(result["objectives"]["complete"])
                    if method in ("both_planes", "symbol_templates", "joint_terminal_flags"):
                        node["objective"]["scope"] = "global"
                        self.assertFalse(call("case_replay", nodes=[node])["objectives"]["complete"])
                if method == "both_planes":
                    self.assertFalse(decision["conclusion"]["retained"])
                    self.assertEqual(decision["scope"], "finite_equation")

    @unittest.skipUnless(os.environ.get("ENCABULATOR_NATIVE"), "requires native arithmetic")
    def test_witness_and_interval_examples(self):
        tools = {name for row in self.rows.values() for name in row["tools"]}
        for name in sorted(tools):
            if name.startswith(("core_", "complex_")) or name in (
                    "gaussian_weights", "validated_integral", "signed_sum", "signed_comb", "native_analytic_batch",
                    "positive_real_filter", "psd_budget", "psd_budget_batch", "affine_matrix_bound",
                    "eigenvalue_bracket", "hidden_rank", "trace_rank", "trace_rank_bound", "spectral_tail_rank"):
                with self.subTest(tool=name):
                    result = call(name, **registry.example(name))
                    self.assertTrue(result)
                    self.assertNotIn(result.get("status"), ("rejected", "unavailable", "open"))


if __name__ == "__main__":
    unittest.main()
