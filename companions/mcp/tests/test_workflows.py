"""Every route must resolve against the installed contracts, including base installs."""
import asyncio
import json
import unittest
from unittest.mock import patch

from encabulator_mcp import domains, guidance, registry, research_math, service, workflows
from encabulator_mcp.failures import ToolFailure
from encabulator_mcp.registry import ROOT
from encabulator_mcp.solver_composition import REGISTRY


class ResourceLifetime(unittest.IsolatedAsyncioTestCase):
    async def test_completed_and_unknown_workflows_release_their_probes(self):
        server = service.Service("solver")
        for key in ["W17", "J01", "missing", "unknown", "bad/uri"]:
            read = server.dispatch("resources/read", {"uri":"encabulator://workflows/" + key})
            if key in ("W17", "J01"):
                self.assertEqual(json.loads((await read)["contents"][0]["text"])["id"], key)
            else:
                with self.assertRaises(service.RPCError):
                    await read
            self.assertEqual(server.resource_probes, {})

    async def test_cancelled_reader_leaves_other_readers_and_no_stale_result(self):
        server = service.Service("solver")
        started = asyncio.Event()
        finish = asyncio.Event()
        uri = "encabulator://workflows/W17"

        async def probe(*args):
            started.set()
            await finish.wait()
            return {"uri": uri}

        with patch.object(service.asyncio, "to_thread", side_effect=probe) as invoke:
            reads = [asyncio.create_task(server.dispatch("resources/read", {"uri":uri})) for _ in range(2)]
            await asyncio.wait_for(started.wait(), 2)
            reads[0].cancel()
            with self.assertRaises(asyncio.CancelledError):
                await reads[0]
            finish.set()
            self.assertEqual(await reads[1], {"contents":[{"uri":uri}]})
            self.assertEqual(invoke.call_count, 1)
            self.assertFalse(server.resource_probes)
            await server.dispatch("resources/read", {"uri":uri})
            self.assertEqual(invoke.call_count, 2)
            self.assertFalse(server.resource_probes)


class Workflows(unittest.TestCase):
    def test_find_stored_proof_without_a_producer(self):
        profile = "solver-composition"
        for guide in ("find:review a stored parametric certificate for two weights",
                      "composition:parametric", "condition:parametric"):
            link = guidance.lookup(profile, guide)["stored_example"]
            self.assertEqual(link["guide"], "review:parametric")
            args = guidance.lookup(profile, link["guide"])["arguments"]
            self.assertEqual(args["action"], "check")
            self.assertIn("proof", args)
        other = guidance.lookup("linear", "find:check existing parametric certificate")
        self.assertEqual(other["stored_example"]["profile"], profile)
        with self.assertRaises(ToolFailure):
            guidance.lookup("linear", "review:parametric")

    def test_reject_stale_edges(self):
        profiles = {p:set(registry.advertised(p)) for p in registry.PROFILES}
        for change in ("cycle", "role", "alias", "missing", "hidden"):
            data = workflows.catalogue()
            row = data["workflows"]["W17"]
            edge = data["journeys"]["J01"]["edges"][0]
            if change == "cycle":
                edge["target"] = edge["source"]
            elif change == "role":
                edge["role"] = "inference"
            elif change == "alias":
                row["aliases"].append("")
            elif change == "missing":
                data["protocols"]["goal"]["calls"].clear()
            else:
                row["tools"].append("missing")
            with self.assertRaises(ValueError):
                workflows.validate(data, profiles)

    def test_intent(self):
        for text, expected in (("lim¹","W52"), ("lim^1","W52"), ("derived inverse limit","W52"),
                               ("one shared witness","W17"), ("same vector","W17"),
                               ("stalled minor test","W42"), ("completion versus direct sum","W57"),
                               ("W17","W17"), ("J01","J01")):
            item = guidance.lookup("full", "find:"+text)
            self.assertEqual(item["candidates"][0]["id"],expected)
        self.assertEqual(guidance.lookup("full","find:W99")["status"],"clarify")
        self.assertIn("clarify", guidance.lookup("full","find:torsion"))
        with self.assertRaises(ToolFailure):
            guidance.lookup("laws","read:composition_solve")
        with self.assertRaises(ToolFailure):
            guidance.lookup("full","review:integral_schur")
        from encabulator_mcp.solver_composition import _digest, composition_solve
        with patch("encabulator_mcp.solver_composition._supports_native",side_effect=AssertionError):
            for kind in json.loads(REGISTRY.read_bytes())["contracts"]:
                row = guidance.lookup("solver-composition","review:"+kind)
                args = row["arguments"]
                self.assertEqual(args["action"],"check")
                if not row["capability"]["actions"]["check"]:
                    self.assertIn(kind, ("lag_tail","integral_moment_lift"))
                    with self.assertRaises(ToolFailure) as ctx:
                        composition_solve(**args)
                    self.assertEqual(ctx.exception.code.value, "RUNTIME_UNAVAILABLE")
                    continue
                result = composition_solve(**args)
                self.assertEqual(_digest(result),row["expected_sha256"])
                self.assertFalse(result["formal"])
                args["request"]["objective"]["scope"] = "altered"
                with self.assertRaises(ToolFailure):
                    composition_solve(**args)

    def test_links(self):
        def read(path):
            return json.loads((ROOT/path).read_bytes())
        db = workflows.catalogue()
        self.assertEqual(len(db["workflows"]), 96)
        self.assertEqual(len(db["sequences"]), 11)
        engine = research_math._engine()
        analysis = read("companions/discovery/analysis/checker_dependencies.json")["rules"]
        contract = engine.load_module("_workflow_contract", ROOT/"verification/check_case_contract.py")
        indexes = {
            "adapters": set(engine.ADAPTERS),
            "core": {m["id"].removeprefix("mod:") for m in read("verification/module_contracts.json")["modules"]},
            "domains": set(domains.domain_catalog()["domains"]),
            "case_inferences": set(contract.RULES),
            "compositions": set(json.loads(REGISTRY.read_bytes())["contracts"]),
            "methods": {r["id"] for r in engine.SOLVER_ROUTES},
            "analysis_inferences": {k[5:] for k in analysis if k.startswith("edge:")},
            "analysis_leaves": {k[5:] for k in analysis if k.startswith("leaf:")},
            "kits": set(service.KITS),
        }
        seen = {key: set() for key in indexes}
        for key, w in db["workflows"].items():
            self.assertTrue(w["review"] and w["actions"] and w["tools"])
            for index, ids in w["links"].items():
                self.assertFalse(set(ids) - indexes[index], (key, index, set(ids)-indexes[index]))
                seen[index].update(ids)
            for name in w["tools"]:
                registry.model(name).model_validate(registry.example(name), strict=True)
            if w.get("example"):
                self.assertIn(w["example"], workflows.CONDITIONS)
        for index in ("adapters", "methods", "compositions", "core", "domains", "analysis_leaves",
                      "analysis_inferences", "case_inferences"):
            self.assertEqual(seen[index], indexes[index], index)
        for key, path in db["sequences"].items():
            self.assertLessEqual(set(path["guides"]), db["workflows"].keys())
            self.assertTrue(path["contract"] and path["control"])
            self.assertEqual(len(guidance.lookup("full","sequence:"+key)["handoffs"]), len(path["guides"]))

    def test_every_profile(self):
        for profile in registry.PROFILES:
            index = guidance.lookup(profile, "workflows")
            self.assertEqual(len(index["workflows"]) + len(index["other_profiles"]), 96)
            for key in index["workflows"]:
                result = guidance.lookup(profile, "workflow:"+key)
                self.assertEqual(set(result["tools"]), set(result["calls"]))
                self.assertLessEqual(set(result["calls"]), set(registry.advertised(profile)))
                for item in result["protocols"].values():
                    self.assertLessEqual(set(item.get("calls", [])), set(registry.advertised(profile)))
                if result["availability"] == "ready":
                    example = guidance.lookup(profile, result["entry"])
                    registry.model(example["tool"]).model_validate(example["arguments"], strict=True)
            for key in index["other_profiles"]:
                row = guidance.lookup(profile, "workflow:"+key)
                self.assertEqual(row["tools"], [])
                self.assertNotEqual(row["handoff"]["profile"], profile)
        self.assertIn("analysis", guidance.start("laws")["quotient"])
        for bad in ("workflow:../", "sequence:W01", "condition:../README"):
            with self.assertRaises(ToolFailure):
                guidance.lookup("solver-composition", bad)

    def test_focused_calls_do_not_probe_unrelated_engines(self):
        with patch("encabulator_mcp.formal.ready", side_effect=AssertionError), \
             patch("encabulator_mcp.proofs._node", side_effect=AssertionError), \
             patch("encabulator_mcp.backends.solver_available", side_effect=AssertionError):
            guidance.lookup("full","exact_arithmetic")
            status = service.capabilities("solver-composition", ["composition_solve"],
                                          subject="rational_panels", action="check")
            self.assertEqual(status["tools"]["composition_solve"]["actions"], {"solve":False,"check":True})
        data = workflows.catalogue()
        data["workflows"]["W01"]["tools"].clear()
        self.assertTrue(workflows.catalogue()["workflows"]["W01"]["tools"])
