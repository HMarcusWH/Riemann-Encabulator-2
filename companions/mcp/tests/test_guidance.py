"""MCP clients can bootstrap the same workflow with or without resources."""
import json
import os
import unittest
from unittest.mock import patch

from encabulator_mcp import case_proposals, guidance, research_math, solver
from encabulator_mcp.backends import configure
from encabulator_mcp.failures import Code, ToolFailure
from encabulator_mcp.protocol import MODERN, PREFIX, Protocol
from encabulator_mcp.registry import PROFILES, advertised, example, model
from encabulator_mcp.service import RPCError, Service, capabilities, read_resource


class Guidance(unittest.IsolatedAsyncioTestCase):
    @classmethod
    def setUpClass(cls):
        configure()

    async def test_discovery_matches_the_active_guide(self):
        for profile in PROFILES:
            service = Service(profile)
            protocol = Protocol(service)
            call = {"jsonrpc": "2.0", "id": 1}
            for method, params in [
                ("server/discover", {"_meta": {PREFIX + "protocolVersion": MODERN,
                                              PREFIX + "clientCapabilities": {}}}),
                ("initialize", {"protocolVersion": "2025-11-25", "capabilities": {},
                                "clientInfo": {"name": "guide", "version": "1"}}),
            ]:
                reply, _ = await protocol.handle(dict(call, method=method, params=params))
                self.assertEqual(reply["result"]["instructions"], guidance.instructions(profile))
            resources = await service.dispatch("resources/list", {})
            self.assertIn("encabulator://guide", [r["uri"] for r in resources["resources"]])
            guide = json.loads(read_resource("encabulator://guide", profile)["text"])
            result = await service.dispatch("tools/call", {"name": "engine_status", "arguments": {"guide": "start"}})
            self.assertFalse(result["isError"], result)
            self.assertEqual(result["structuredContent"], guide)
            self.assertEqual(guide["profile"], profile)
            self.assertIn(guide["example"]["guide"], service.names)
            self.assertCountEqual([n for group in guide["tools_by_group"].values() for n in group], service.names)
            self.assertEqual(guide["limits"]["request_bytes"], capabilities(profile)["limits"]["request_bytes"])
            self.assertEqual("solver" in guide, "goal_plan" in service.names)
            self.assertEqual("composition" in guide, "composition_plan" in service.names)
            for path in guide["workflows"]:
                self.assertLessEqual(set(path["tools"]), set(service.names))

    @patch.dict(os.environ, ENCABULATOR_LEAN="")
    def test_examples_are_real_requests(self):
        for profile in PROFILES:
            caps = capabilities(profile)
            with patch("encabulator_mcp.service.capabilities", return_value=caps):
                for name in advertised(profile):
                    item = guidance.lookup(profile, name)
                    self.assertEqual(item["arguments"], example(name))
                    self.assertEqual(item["capability"], caps["tools"][name])
                    model(name).model_validate(item["arguments"], strict=True)
                    if name == "linear_solve":
                        self.assertIn("detail=true", item["follow_up"])
                    if name == "case_propose":
                        self.assertIn("both returned digests", item["follow_up"])
        guide = guidance.start("solver-composition")
        methods = guide["solver"]["methods_by_goal"]
        self.assertEqual((len(methods), sum(map(len, methods.values()))), (57, 70))
        with patch("encabulator_mcp.service.capabilities", return_value=capabilities("solver-composition")):
            for goal, providers in methods.items():
                for method in providers:
                    item = guidance.lookup("solver-composition", "solver:" + method)
                    self.assertEqual(item["arguments"]["goal"]["kind"], goal)
                    self.assertEqual(item["provider"]["id"], method)
                    model("goal_plan").model_validate(item["arguments"], strict=True)
            self.assertEqual(len(guide["composition"]["kinds"]), 42)
            for kind in guide["composition"]["kinds"]:
                item = guidance.lookup("solver-composition", "composition:" + kind)
                model("composition_plan").model_validate(item["arguments"], strict=True)
                q = item["arguments"]["request"]
                self.assertEqual(q["objects"][q["subject"]]["kind"], kind)
                self.assertEqual(item["contract"]["predicate"], q["objective"]["predicate"])
                self.assertTrue(item["rules"])
                self.assertEqual(item["formal"], q["objective"].get("formal", False))
                self.assertEqual(set(item["rules"]), {r["rule"] for r in item["strategies"]})
                if kind == "causal_complex":
                    subject = item["subject_guide"]
                    self.assertIn("unit minors", subject["auto"])
                    self.assertIn("action=check", subject["workflow"])
                    self.assertIn("reversible", subject["shears"])
                    self.assertIn("projected_target", subject["projection"])
                if kind == "filtered_family":
                    self.assertTrue(item["formal"] and item["formal_translator"])
                    self.assertEqual(item["request_actions"], {"solve": False, "check": False})
                    self.assertIn("--lean", item["offline_solve"])
                    self.assertIn("--lean", item["offline_check"])
                    self.assertEqual(item["rules"], ["boardman_8_2_v1"])
                    self.assertEqual({r["strategy"] for r in item["strategies"]}, {"crossing", "direct"})
                elif kind in ("lag_tail", "integral_moment_lift"):
                    self.assertTrue(item["formal_child"])
                    self.assertEqual(item["request_actions"], {"solve":False,"check":False})
                    self.assertIn("--lean", item["offline_check"])
                elif not item["formal"]:
                    self.assertEqual(item["request_actions"], item["actions"])

    def test_formal_guide_tracks_compiler_and_producer_independently(self):
        profile = "solver-composition"
        selector = "composition:filtered_family"
        for producer in (False, True):
            with self.subTest(producer=producer):
                caps = capabilities(profile)
                actions = {"solve": producer, "check": True}
                caps["tools"]["composition_solve"]["actions"] = actions
                with patch("encabulator_mcp.service.capabilities", return_value=caps):
                    for compiler in (None, "/installed/lean"):
                        with patch("encabulator_mcp.solver_composition.lean_runtime", return_value=compiler):
                            guide = guidance.lookup(profile, selector)
                        self.assertTrue(guide["arguments"]["request"]["objective"]["formal"])
                        self.assertEqual(guide["actions"], actions)
                        self.assertEqual(guide["request_actions"], {
                            "solve": producer and compiler is not None, "check": compiler is not None,
                        })
                        if compiler is None:
                            self.assertIn("formal_instance", guide["follow_up"])

    def test_solver_guides_replay_without_native_construction(self):
        caps = capabilities("solver")
        if not caps["tools"]["goal_solve"]["available"]:
            self.skipTest("requires native solver for initial construction")
        with patch("encabulator_mcp.service.capabilities", return_value=caps):
            for providers in guidance.start("solver")["solver"]["methods_by_goal"].values():
                for method in providers:
                    with self.subTest(method=method):
                        item = guidance.lookup("solver", "solver:" + method)
                        args = item["arguments"]
                        plan = solver.goal_plan(**args)
                        self.assertEqual(plan["status"], "planned")
                        answer = solver.goal_solve(**args)
                        self.assertEqual(answer["route"], method)
                        self.assertTrue(answer["objective_met"])
                        node = dict(id="original", adapter=item["adapter"], goal=args["goal"],
                                    objective=args["objective"], expected_parents=[], evidence=answer["evidence"])
                        with patch.dict(os.environ, {"ENCABULATOR_NATIVE": ""}):
                            replay = research_math.case_replay([node])
                        self.assertTrue(replay["objectives"]["complete"])

    async def test_unpinned_exactness_fallback(self):
        service = Service("solver")

        async def call(name, **kwargs):
            result = await service.dispatch("tools/call", {"name": name, "arguments": kwargs})
            self.assertFalse(result["isError"], str(result)[:500])
            return result["structuredContent"]

        start = await call("engine_status", guide="start")
        item = await call("engine_status", guide=start["solver"]["automatic"]["guide"])
        args = item["arguments"]
        self.assertNotIn("method", args["goal"])
        self.assertEqual([r["id"] for r in item["providers"]], ["minor_pair", "gap_witness"])
        model("goal_plan").model_validate(args, strict=True)
        if not item["capability"]["available"]:
            return
        short = dict(args, limits=dict(args["limits"], max_attempts=1))
        first = await call("goal_solve", **short)
        self.assertEqual(first["status"], "open")
        self.assertEqual(first["missing"], ["gap_witness"])
        plan = await call("goal_plan", **args)
        self.assertEqual([r["route"] for r in plan["routes"]], ["minor_pair", "gap_witness"])
        answer = await call("goal_solve", **args)
        self.assertEqual(answer["route"], "gap_witness")
        self.assertTrue(answer["objective_met"])
        self.assertEqual(answer["conclusion"]["gap"], 1)
        node = dict(id="original", adapter=item["adapter"], goal=args["goal"],
                    objective=args["objective"], expected_parents=[], evidence=answer["evidence"])
        report = await call("case_replay", nodes=[node])
        self.assertTrue(report["objectives"]["complete"])

    def test_proposal_limit_has_no_checked_delivery_to_recover(self):
        args = dict(example("case_propose"), goal={"dimension": 40001})
        with self.assertRaises(ToolFailure) as failure:
            case_proposals.case_propose(**args)
        self.assertEqual(failure.exception.code, Code.LIMIT)
        packet = failure.exception.result("case_propose", args)["structuredContent"]
        self.assertNotIn("research_case", packet["message"])
        self.assertNotIn("offline_route", packet["recovery"])
        self.assertIn("digests", packet["recovery"]["instruction"])

    def test_no_hidden_or_path_lookups(self):
        for profile, key in [("full", "composition:integral_schur"), ("formal", "solver:q_sparse"),
                             ("linear", "goal_plan"), ("full", "solver:../request"),
                             ("solver-composition", "composition:../composition"), ("full", "file:///etc/hosts")]:
            with self.assertRaises(ToolFailure) as exc:
                guidance.lookup(profile, key)
            self.assertEqual(exc.exception.code, Code.INVALID)
        with self.assertRaises(RPCError):
            read_resource("encabulator://solver/v1/other/relation.member")

    async def test_tool_only_composition_review(self):
        service = Service("solver-composition")

        async def call(name, **kwargs):
            result = await service.dispatch("tools/call", {"name": name, "arguments": kwargs})
            self.assertFalse(result["isError"], str(result)[:500])
            return result["structuredContent"]

        sample = await call("engine_status", guide="composition:integral_schur")
        self.assertTrue(sample["actions"]["check"])
        self.assertFalse(sample["formal"])
        if not sample["actions"]["solve"]:
            self.assertIn("--proof", sample["offline_check"])
            return
        args = sample["arguments"]
        plan = await call("composition_plan", **args)
        self.assertEqual(plan["status"], "planned")
        result = await call("composition_solve", **args)
        checked = await call("composition_solve", action="check", proof=result["proof"], **args)
        self.assertEqual(result["verification"], checked)
        self.assertTrue(checked["objective_met"])
        self.assertFalse(checked["conclusion"]["image_member"])
        self.assertEqual(checked["conclusion"]["reduced"]["differentials"], [[["2"]]])

    async def test_tool_only_single_goal_review(self):
        service = Service("solver")

        async def call(name, **kwargs):
            reply = await service.dispatch("tools/call", {"name": name, "arguments": kwargs})
            self.assertFalse(reply["isError"], str(reply)[:500])
            return reply["structuredContent"]

        example = await call("engine_status", guide="solver:q_sparse")
        if not example["capability"]["available"]:
            self.assertIn("plan", example["capability"]["offline_route"])
            return
        args = example["arguments"]
        plan = await call("goal_plan", **args)
        self.assertEqual(plan["status"], "planned")
        answer = await call("goal_solve", **args)
        node = dict(id="original", adapter=example["adapter"], goal=args["goal"],
                    objective=args["objective"], expected_parents=[], evidence=answer["evidence"])
        report = await call("case_replay", nodes=[node])
        self.assertTrue(report["objectives"]["complete"])
        self.assertFalse(answer["conclusion"]["member"])


if __name__ == "__main__":
    unittest.main()
