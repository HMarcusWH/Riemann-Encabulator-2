"""Offline case checkers called through the installed or source MCP group."""
import asyncio
from copy import deepcopy
import json
import os
from pathlib import Path
import unittest
from unittest.mock import patch

from encabulator_mcp import research_math as api
from encabulator_mcp import registry, worker
from encabulator_mcp.failures import Code, ToolFailure

ROOT = Path(__file__).resolve().parents[3]
CASES = ROOT / "qa/integration/research-capabilities/cases"
BS = ROOT / "qa/integration/beilinson-soule"


def load(path):
    return json.loads(path.read_bytes())


def fixture(tag, *ids):
    """Expand only trusted test fixtures, as the calling client would."""
    folder = CASES / "plans"
    nodes = []
    for node in load(folder / (tag + ".json"))["nodes"]:
        if node["id"] not in ids:
            continue
        for field in ("goal", "evidence"):
            value = node[field]
            if "file" in value:
                node[field] = load(folder / value["file"])
            elif "files" in value:
                node[field] = {"files": {k: load(folder / f) for k, f in value["files"].items()}}
        nodes.append(node)
    return nodes


def joint():
    return deepcopy(api.EXAMPLES["case_replay"]["nodes"][0])


class Inline(unittest.TestCase):
    def test_generator_access_tracks_active_profile_independently_of_replay(self):
        from encabulator_mcp.service import Service
        with patch.dict(os.environ, ENCABULATOR_NATIVE="", ENCABULATOR_WORKER_PROFILE="full"):
            for profile in ("solver-composition", "linear", "analysis"):
                server = Service(profile)
                packet = asyncio.run(server.dispatch("tools/call", {"name": "case_adapters"}))
                self.assertFalse(packet["isError"], packet)
                result = packet["structuredContent"]
                self.assertEqual(result["profile"], profile)
                self.assertIn("case_replay", server.names)
                self.assertIn("goal_solve", result["generator_access"])
                self.assertIn("linear_solve", result["generator_access"])
                for tool, route in result["generator_access"].items():
                    self.assertEqual(route["advertised"], tool in server.names)
                    self.assertIn(tool, registry.advertised(route["profile"]))
                for row in result["adapters"]:
                    if row["generator"] == "goal_solve":
                        self.assertIn("ENCABULATOR_NATIVE", row["generator_missing"])
                        self.assertFalse(row["missing"])

    def assert_refused(self, code, **kw):
        with self.assertRaises(ToolFailure) as caught:
            api.case_replay(**kw)
        self.assertEqual(caught.exception.code, code, caught.exception)

    def test_inventory(self):
        from typing import get_args
        from encabulator_mcp.case_proposals import Adapter

        from encabulator_mcp.__main__ import check_result
        inventory = api.case_adapters()
        check_result("case_adapters", inventory)
        adapters = inventory["adapters"]
        self.assertEqual({e["adapter"] for e in adapters}, set(api._engine().ADAPTERS))
        self.assertGreaterEqual(len(adapters), 38)
        for entry in adapters:
            self.assertTrue(entry["goal"])
            self.assertTrue(entry["checkers"])
            self.assertFalse(set(entry["missing"]) - {"python-flint"})
            self.assertFalse(set(entry.get("generator_missing", [])) - {"ENCABULATOR_NATIVE"})
            if entry["generator"] is not None:
                self.assertIn(entry["generator"], registry.catalogue())
            for route in entry.get("generators_by_kind", {}).values():
                self.assertIn(route, registry.catalogue())
        self.assertEqual({e["adapter"] for e in adapters if e["generator"] == "case_propose"}, set(get_args(Adapter)))
        with self.assertRaises(ToolFailure):
            api.case_adapters("../../other")

    def test_worker(self):
        for name, args in api.EXAMPLES.items():
            self.assertIn(name, registry.catalogue())
            result = asyncio.run(worker.execute(name, args))
            if name == "case_adapters":
                # The worker is isolated from Python packages in the caller's user site.
                self.assertEqual({entry["adapter"] for entry in result["adapters"]}, set(api._engine().ADAPTERS))
            else:
                self.assertEqual(result, registry.TOOLS[name](**args))

    def test_lp_parent_and_portable_child(self):
        lp, proof = fixture("base", "lp", "lp-proof")
        result = api.case_replay([proof, lp], requested=["lp-proof"])
        self.assertEqual(result["established"], ["lp-proof"])
        self.assertTrue(result["nodes"][1]["conclusion"]["bridge"])
        lp["goal"]["objective"].reverse()
        changed = api.case_replay([lp, proof])
        self.assertFalse(changed["replayed"])
        self.assertEqual([x["status"] for x in changed["nodes"]], ["rejected", "own_claim_only"])
        self.assertFalse(changed["established"])

    def test_coverage_and_signed_reconstruction(self):
        nodes = fixture("bs10-11", "discovery", "lift", "winner", "coverage-5")
        want = load(CASES / "expected/bs10-11.json")["nodes"]["lift"]
        nodes[1].update(expected_parents=want["parents"], expected_goal_sha256=want["goal_sha256"],
                        objective=want["objective"])
        rules = api.case_adapters("signed_full_lift")["adapters"][0]["inference_rules"]
        self.assertEqual(rules["signed_lift"], "projected-solution")
        result = asyncio.run(worker.execute("case_replay", {"nodes": nodes}))
        self.assertTrue(result["replayed"], result["unresolved"])
        self.assertEqual(result["objectives"]["met"], ["lift"])
        self.assertEqual(result["nodes"][1]["inference"], "checked")
        discovery, lift, winner, coverage = [r["conclusion"] for r in result["nodes"]]
        self.assertEqual((discovery["candidates"], lift["terms"], winner["terms"]), (38, 557, 398))
        self.assertEqual((coverage["covered"], coverage["missing"]), (3, 0))

    def test_signed_lift_requires_the_reconstruction_and_independent_edge(self):
        source, lift, winner = fixture("bs10-11-quick", "discovery", "lift", "winner")
        want = load(CASES / "expected/bs10-11.json")["nodes"]["lift"]
        lift["objective"] = want["objective"]

        def replay(child):
            report = api.case_replay([source, child], requested=[child["id"]])
            self.assertFalse(report["objectives"]["complete"])
            return report["nodes"][-1]

        self.assertEqual(replay(lift)["status"], "own_claim_only")
        legacy = deepcopy(lift)
        for key in ("role", "rule"):
            del legacy["parents"][0][key]
        self.assertEqual(replay(legacy)["status"], "replayed")
        self.assertEqual(replay(dict(lift, expected_parents=want["parents"],
                                     evidence=winner["evidence"]))["status"], "rejected")
        # The winner is a valid direct filling, but cannot claim this derivation.
        winner.update(parents=lift["parents"], expected_parents=want["parents"],
                      objective=dict(want["objective"], conclusion={"terms": 398}))
        row = replay(winner)
        self.assertEqual(row["status"], "own_claim_only")
        self.assertIn("direct signed witness", row["first_failure"])

    def test_truncated_lift_cost_is_only_a_bound(self):
        nodes = fixture("bs10-11", "cost")
        self.assert_refused(Code.LIMIT, nodes=nodes)
        nodes[0]["policy"] = {"scan_limit": 2}
        result = api.case_replay(nodes)
        self.assertTrue(result["replayed"])
        scan = result["nodes"][0]["conclusion"]["scan"]
        self.assertEqual((scan["status"], scan["replayed"]), ("upper_bound", 2))

    def test_linear_separator(self):
        folder = BS / "reduction"
        s, t, proof = [load(folder / f"exterior-row-{key}.json") for key in ("S", "T", "reduce")]
        node = dict(id="r", adapter="linear_certificate", goal={"kind": "reduce", "inputs": [s, t]},
                    evidence=proof)
        result = api.case_replay([node])
        self.assertEqual(result["established"], ["r"])
        node["goal"]["inputs"][0] = load(folder / "exterior-row-closed-S.json")
        self.assertEqual(api.case_replay([node])["unresolved"], ["r"])

    def test_assumptions_and_expected_claim(self):
        nodes = fixture("base", "translate")
        self.assertEqual(api.case_replay(nodes)["conditional"], ["translate"])
        nodes[0]["allowed_assumptions"] = []
        self.assertEqual(api.case_replay(nodes)["unresolved"], ["translate"])
        node = joint()
        for bad in ({"extra_directions": False}, {"unknown": None}):
            node["expected_conclusion"] = bad
            self.assertEqual(api.case_replay([node])["unresolved"], ["joint"])

    def test_no_paths_commands_or_user_controlled_materialization(self):
        with patch.object(Path, "write_bytes", side_effect=AssertionError):
            for bad in ({"file": "anything"}, {"files": {"../x": {}}}, "propose"):
                self.assert_refused(Code.INVALID, nodes=[dict(joint(), evidence=bad)])
            self.assert_refused(Code.INVALID, nodes=[dict(joint(), command="anything")])
            self.assert_refused(Code.INVALID, nodes=[dict(joint(), policy={"file": "anything"})])
            nodes = fixture("bs10-11", "coverage-5")
            for bad in ("..", "../outside.json", "C:\\path", "/tmp/file.json"):
                node = deepcopy(nodes[0])
                node["evidence"]["files"][bad] = {}
                self.assert_refused(Code.INVALID, nodes=[node])

    def test_types_and_dependency_order(self):
        for change in (dict(allowed_assumptions="anything"), dict(adapter_version=True),
                       dict(adapter="unlisted"), dict(goal="derive"), dict(parameters={"unknown": 1}),
                       dict(parents=[dict(id="joint", conclusion="t", transformation="identity")])):
            self.assert_refused(Code.INVALID, nodes=[dict(joint(), **change)])
        self.assert_refused(Code.INVALID, nodes=[joint(), joint()])
        self.assert_refused(Code.INVALID, nodes=[joint()], requested=["absent"])
        self.assert_refused(Code.INVALID, nodes=[joint()], max_work=True)

    def test_oversize_and_work_limits(self):
        self.assert_refused(Code.LIMIT, nodes=[dict(joint(), scope="x"*worker.REQUEST_LIMIT)])
        self.assert_refused(Code.LIMIT, nodes=[dict(joint(), goal={"rows": 2**40})])
        self.assert_refused(Code.LIMIT, nodes=[dict(joint(), adapter="relative_image_coverage", goal={"n": 7})])
        self.assert_refused(Code.LIMIT, nodes=[dict(joint(), adapter="integer_sum_window",
                                                     goal={"materialize": True, "window": {"L": 2**50, "R": 2}})])
        self.assert_refused(Code.INVALID, nodes=[dict(joint(), goal={"x": "1e99999999"})])
        nodes = fixture("base", "lp")
        result = api.case_replay(nodes, max_work=1)
        self.assertFalse(result["replayed"])
        self.assertEqual(result["work"]["spent"], 0)
        self.assertEqual(result["nodes"][0]["phase"], "budget")

    def test_missing_optional_backend(self):
        with patch.object(api.importlib.util, "find_spec", return_value=None):
            entries = {row["adapter"]: row for row in api.case_adapters()["adapters"]}
            self.assertEqual({name: row["missing"] for name, row in entries.items() if row["missing"]},
                             {"substitution": ["python-flint"]})
            self.assertEqual(entries["substitution"]["replay_requires"], ["python-flint"])
            for name in ("linear_program", "linear_program_portable"):
                self.assertEqual(entries[name]["generator_missing"], [])
                optional = entries[name]["generator_optional"]
                self.assertEqual(optional["missing"], ["numpy", "scipy"])
                self.assertIn("simplex", optional["fallback"])
            self.assert_refused(Code.UNAVAILABLE, nodes=[dict(joint(), adapter="substitution")])
            self.assertTrue(api.case_replay(fixture("base", "lp", "lp-proof"))["replayed"])

    def test_native_missing_only_blocks_proposals(self):
        source = load(BS / "trace/campaign22.json")
        support = dict(id="r2", adapter="support_enlargement", goal=source["goal"], evidence=source["evidence"])
        cubical = dict(id="lift", adapter="cubical_lift", goal=load(BS / "cubical-lift/goal.json"),
                       evidence=load(BS / "cubical-lift/evidence.json"),
                       allowed_assumptions=["defect3-q-faces", "j-face-identification"])
        with patch.dict(os.environ, {"ENCABULATOR_NATIVE": ""}):
            entries = api.case_adapters()["adapters"]
            missing = {row["adapter"]: row["generator_missing"] for row in entries if row.get("generator_missing")}
            solvers = {r["adapter"] for r in api._engine().SOLVER_ROUTES}
            self.assertEqual(len(solvers), 57)
            expected = solvers | {"shtuka", "support_enlargement", "cubical_lift", "linear_certificate"}
            self.assertEqual(missing, {k: ["ENCABULATOR_NATIVE"] for k in expected})
            for row in entries:
                self.assertNotIn("ENCABULATOR_NATIVE", row["missing"])
                if row["adapter"] in missing:
                    self.assertEqual(row["generator_requires"], missing[row["adapter"]])
            result = api.case_replay([support, cubical])
            self.assertEqual(result["established"], ["r2"])
            self.assertEqual(result["conditional"], ["lift"])

    def test_missing_proposer_does_not_disable_replay(self):
        module = "companions/discovery/graph_periods.py"
        folder = BS / "graph-periods"
        node = dict(id="graph", adapter="graph_periods", goal=load(folder / "af5-small-control.goal.json"),
                    evidence=load(folder / "af5-small-control.claims.json"))
        exists = Path.is_file
        with patch.object(Path, "is_file", lambda p: p != api.ROOT / module and exists(p)):
            row = api.case_adapters("graph_periods")["adapters"][0]
            self.assertEqual(row["missing"], [])
            self.assertEqual(row["generator_missing"], [module])
            self.assertEqual(api.case_replay([node])["established"], ["graph"])


if __name__ == "__main__":
    unittest.main()
