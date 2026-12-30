"""Release checks against the installed package and the real isolated workers."""
import json
import os
import sys
import unittest
from unittest.mock import patch

from jsonschema import Draft202012Validator

from encabulator_mcp import registry, service, shtuka, shtuka_pipeline
from encabulator_mcp.failures import Code, ToolFailure
from encabulator_mcp.protocol import CAPABILITIES_KEY, MODERN, PREFIX, Protocol, VERSION


class Discovery(unittest.IsolatedAsyncioTestCase):
    async def test_no_accidental_legacy_dispatch(self):
        protocol = Protocol(service.Service())
        protocol.initialized = True
        for key in (CAPABILITIES_KEY, PREFIX + "clientInfo"):
            msg = dict(jsonrpc="2.0", id=1, method="tools/list", params={"_meta": {key: {}}})
            for headers, code in ((None, -32602), ({}, -32020)):
                body, status = await protocol.handle(msg, headers=headers)
                self.assertEqual((status, body["error"]["code"]), (400, code))
        msg["params"]["_meta"] = {VERSION: MODERN, CAPABILITIES_KEY: {}}
        body, status = await protocol.handle(msg)
        self.assertEqual((status, body["result"]["resultType"]), (200, "complete"))

    async def test_all_profiles_prompts_resources_and_completions(self):
        for profile in registry.PROFILES:
            server = service.Service(profile)
            async def complete(template, argument):
                row = await server.dispatch("completion/complete", {
                    "ref": {"type": "ref/resource", "uri": template},
                    "argument": {"name": argument, "value": ""}})
                return row["completion"]

            with self.subTest(profile=profile):
                for row in (await server.dispatch("prompts/list", {}))["prompts"]:
                    self.assertTrue((await server.dispatch("prompts/get", {"name": row["name"]}))["messages"])
                for row in (await server.dispatch("resources/list", {}))["resources"]:
                    content = (await server.dispatch("resources/read", {"uri": row["uri"]}))["contents"][0]
                    self.assertEqual(content["uri"], row["uri"])
                    if row["mimeType"] == "application/json":
                        json.loads(content["text"])
                templates = (await server.dispatch("resources/templates/list", {}))["resourceTemplates"]
                for row in templates:
                    template = row["uriTemplate"]
                    argument = template.split("{")[1].removesuffix("}")
                    result = await complete(template, argument)
                    self.assertEqual(len(result["values"]), min(result["total"], 100))
                    self.assertEqual(result["hasMore"], result["total"] > 100)
                    if argument == "name":
                        self.assertEqual(result["values"], server.names[:100])
        # Include a future workflow index above the limit, even if today's fits.
        index = dict(workflows={str(i): {} for i in range(117)}, journeys={}, other_profiles={})
        with patch.object(service.guidance, "lookup", return_value=index):
            row = await complete("encabulator://workflows/{id}", "id")
            self.assertEqual((len(row["values"]), row["total"], row["hasMore"]), (100, 117, True))

    @unittest.skipUnless(os.environ.get("MCP_REQUIRE_ALL_TOOLS") == "1", "full installation gate")
    async def test_every_command_with_bad_input_and_external_engines_removed(self):
        seen = set()
        env = {k: v for k, v in os.environ.items() if not k.startswith("ENCABULATOR_")}
        env["PATH"] = os.devnull
        with patch.dict(os.environ, env, clear=True):
            for profile in ("full", "solver-composition"):
                server = service.Service(profile)
                report = service.runtime(profile)
                for name in server.names:
                    if name in seen:
                        continue
                    seen.add(name)
                    example = registry.example(name)
                    checks = [(dict(example, _unexpected_field=True), Code.INVALID)]
                    if name in report["unavailable"]:
                        checks.append((example, Code.UNAVAILABLE))
                    for arguments, expected in checks:
                        with self.subTest(tool=name, code=expected):
                            reply = await server.dispatch("tools/call", {"name": name, "arguments": arguments})
                            self.assertTrue(reply["isError"])
                            result = reply["structuredContent"]
                            Draft202012Validator(registry.specification(name)["outputSchema"]).validate(result)
                            self.assertEqual(result["code"], expected)
                            self.assertFalse(result["recovery"]["automatic_retry"])
                            self.assertEqual(result["mathematical_status"], "undetermined")
                            if expected == Code.INVALID:
                                self.assertFalse(result["alternatives"])
                            for route in result["alternatives"]:
                                self.assertIn(route["tool"], server.names)
        self.assertEqual(seen, set(registry.TOOLS))


class ShtukaContracts(unittest.TestCase):
    def test_selector_guide_uses_the_actual_candidate_family(self):
        with patch.dict(os.environ, ENCABULATOR_NATIVE=""):
            guide = service.guidance.lookup("solver", "shtuka:select_candidates")
        self.assertEqual(guide["arguments"]["data"]["operation"], "jets_erasure")
        for action in ("evaluate", "compose", "review"):
            self.assertFalse(guide["actions"][action])
        self.assertEqual(shtuka_pipeline.action_scope("select_candidates", {"operation": "schur_pages"}),
                         (True, True))

    def test_formal_scope_does_not_override_rejection(self):
        request = {"objective": {"formal": True}}
        for code, action in ((Code.REJECTED, "stop_rejected"), (Code.FAILED, "stop_unknown"),
                             (Code.INVALID, "correct_input")):
            reply = ToolFailure(code, "fixture").result("composition_solve", {"request": request})
            recovery = reply["structuredContent"]["recovery"]
            self.assertEqual(recovery["action"], action)
            self.assertNotIn("offline_route", recovery)

    def test_action_schema_single_and_batch(self):
        validator = Draft202012Validator(registry.specification("shtuka")["inputSchema"])
        for action in ("catalogue", "plan", "solve", "compose", "check", "review", "evaluate"):
            request = dict(action=action)
            if action != "catalogue":
                request.update(operation="compressed_tower", data={})
            if action in ("check", "review", "evaluate"):
                request["evidence"] = {}
            request["objectives"] = [{"stable_by": 4}]
            for args in (request, {"batch": [request]}):
                self.assertEqual(validator.is_valid(args), action == "evaluate", action)

    def test_review_never_probes_producers(self):
        with patch.object(shtuka, "producer_identity", side_effect=AssertionError), \
                patch.object(shtuka_pipeline, "formal_ready", return_value=True), \
                patch.dict(os.environ, ENCABULATOR_SOURCE=""):
            for action in ("review", "check", "catalogue", "plan", "evaluate"):
                row = service.capabilities("solver", ["shtuka"], subject="compressed_tower",
                                           action=action)["tools"]["shtuka"]
                self.assertFalse(row["actions"]["solve"] or row["actions"]["compose"])
                self.assertTrue(row["actions"]["evaluate"])
                self.assertEqual(row["evaluate_composed"], action in ("review", "evaluate"))

    def test_operation_scope_and_single_probe(self):
        with patch.object(shtuka, "producer_identity", return_value={"compatible": True}) as probe, \
                patch.dict(os.environ, ENCABULATOR_NATIVE=os.path.abspath(sys.executable)):
            # An unrelated executable cannot negotiate the required native protocol.
            unavailable = service.capabilities("solver", ["shtuka"], subject="filtered_defect")["tools"]["shtuka"]
            self.assertFalse(unavailable["actions"]["solve"])
            probe.assert_not_called()
            with patch("encabulator_mcp.backends.native_identity", return_value={"native":"0.5.0"}):
                row = service.capabilities("solver", ["shtuka"], subject="filtered_defect")["tools"]["shtuka"]
            probe.assert_called_once()
            self.assertTrue(row["actions"]["solve"])
            for action in ("compose", "review", "evaluate"):
                self.assertFalse(row["actions"][action])
        ids = shtuka.identities()
        cap = dict(ids, adapter_sha256="g"*64,
                   probe=dict(greatest_shift=-2, leaks=[[1, 1], [2, 1]], preserves=False, shear_distance=4))
        with patch.object(shtuka, "native", return_value=cap):
            self.assertIsNone(shtuka.producer_identity(ids))

    def test_recovery_keeps_the_required_proof(self):
        failure = ToolFailure(Code.UNAVAILABLE, "fixture")
        for action in ("compose", "review", "evaluate"):
            args = {"action": action, "evidence": {"format": shtuka_pipeline.FORMAT}}
            result = failure.result("shtuka", args)["structuredContent"]
            self.assertIn("action=review", result["recovery"]["check"])
            self.assertIn("Lean", result["recovery"]["requires"])
            self.assertFalse(result["alternatives"])
        solve = failure.result("shtuka", {"action": "solve"})["structuredContent"]["recovery"]
        self.assertIn("native", solve["requires"])
        self.assertIn("action=check", solve["check"])
        tools = service.capabilities("linear")["tools"]
        for name in ("linear_support", "linear_exclude", "linear_program", "linear_check"):
            recovery = failure.result(name)["structuredContent"]["recovery"]
            self.assertEqual(recovery["offline_route"], tools[name]["offline_route"])


if __name__ == "__main__":
    unittest.main()
