"""Every route must resolve against the installed contracts, including base installs."""
import json
import unittest
from unittest.mock import patch

from encabulator_mcp import domains, guidance, registry, research_math, service, workflows
from encabulator_mcp.failures import ToolFailure
from encabulator_mcp.registry import ROOT
from encabulator_mcp.solver_composition import REGISTRY


class Workflows(unittest.TestCase):
    def test_links(self):
        def read(path):
            return json.loads((ROOT/path).read_bytes())
        db = workflows.catalogue()
        self.assertEqual(len(db["workflows"]), 71)
        self.assertEqual(len(db["sequences"]), 8)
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
            self.assertEqual(len(index["workflows"]) + len(index["other_profiles"]), 71)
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
