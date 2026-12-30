"""Independent expectations for W71–88 and the linked v3 boundary."""
from copy import deepcopy
import json
import unittest
from unittest.mock import patch

from encabulator_mcp import guidance, registry, service, solver_composition as sc, workflows
from encabulator_mcp.failures import Code, ToolFailure

KINDS = ("window_energy paired_source green_budget strip_transfer pole_obstruction common_window "
         "moment_border contact_crossing moment_extremum confluent_transform pick_parity "
         "moment_annihilator parameter_energy uniform_inertia orbit_tail_sum centered_observations "
         "lag_tail integral_moment_lift").split()
LINKS = {"J09": ("W76", "common_window"), "J10": ("W74", "strip_transfer"),
         "J11": ("W75", "pole_obstruction")}
PROFILE = "solver-composition"


def shortened(proof, n):
    result = deepcopy(proof)
    result["candidate"]["nodes"] = result["candidate"]["nodes"][:n]
    return result


class LinkedReview(unittest.TestCase):
    def test_prefix_replay_and_strict_pairs(self):
        for journey, (workflow, kind) in LINKS.items():
            with self.subTest(journey=journey), patch.object(sc, "native", side_effect=AssertionError), \
                    patch.object(sc, "lean_runtime", side_effect=AssertionError):
                args = guidance.lookup(PROFILE, "linked:"+journey)["arguments"]
                question, proof = args["question"], args["proof"]
                self.assertEqual(question["requested_link"], kind+"_v1")
                self.assertEqual(question["journey"], journey)
                whole = sc.linked_review(**args)
                self.assertEqual(whole["status"], "replayed")
                self.assertEqual(whole["workflow"], workflow)
                self.assertEqual(whole["verification"]["status"], "verified")
                self.assertTrue(whole["obligations"])
                if journey == "J09":
                    self.assertIn("canonical_source", whole["obligations"])
                    self.assertFalse(whole["verification"]["conclusion"]["canonical"])
                else:
                    self.assertTrue(whole["verification"]["conclusion"]["conditional"])
                roles = question["roles"]
                self.assertEqual([x["id"] for x in whole["records"]], roles)
                previous = None
                for n in range(1,len(roles)):
                    part = shortened(proof, n)
                    previous = sc.linked_review(question, part, previous)
                    self.assertEqual(previous["status"], "stopped")
                    self.assertEqual(previous["pending"], roles[n:])
                    self.assertNotIn("verification", previous)
                    self.assertEqual(previous["records"], whole["records"][:n])
                    # A prefix does not satisfy ordinary composition replay.
                    with self.assertRaises(ToolFailure):
                        sc.composition_solve(question["request"], "check", part)
                self.assertEqual(whole, sc.linked_review(question, proof, previous))
                for receipt in (dict(previous, pending=[]), dict(previous, records=[]),
                                dict(previous, request_sha256="0"*64), whole):
                    with self.assertRaises(ToolFailure):
                        sc.linked_review(question, proof, receipt)
                bad = deepcopy(previous)
                bad["records"][0]["conclusion_sha256"] = "1"*64
                with self.assertRaises(ToolFailure):
                    sc.linked_review(question, proof, bad)
                for other in (dict(question, format="encabulator/linked-question-v1"),
                              dict(question, format="encabulator/linked-question-v2"),
                              dict(question, format="encabulator/linked-question-v4"),
                              dict(question, arithmetic="binary64"),
                              dict(question, roles=roles[::-1]), dict(question, journey="J06"),
                              dict(question, roles=roles[:-1]+roles[:1]),
                              *[dict(question, journey=j) for j in LINKS if j != journey]):
                    with self.assertRaises(ToolFailure) as ctx:
                        sc.linked_review(other, proof)
                    self.assertEqual(ctx.exception.code, Code.INVALID)
                for change in ("gap", "duplicate", "reorder", "no_parent", "empty", "wrong"):
                    wrong = deepcopy(proof)
                    nodes = wrong["candidate"]["nodes"]
                    if change == "gap":
                        nodes.pop(1)
                    elif change == "duplicate":
                        nodes[1] = nodes[0]
                    elif change == "reorder":
                        nodes[1], nodes[2] = nodes[2], nodes[1]
                    elif change == "no_parent":
                        nodes[-1]["parents"] = []
                    elif change == "empty":
                        nodes.clear()
                    else:
                        nodes[0]["evidence"].clear()
                        del nodes[1:]
                    with self.assertRaises(ToolFailure):
                        sc.linked_review(question, wrong)
                with self.assertRaises(ToolFailure):
                    sc.linked_review(dict(question, max_evidence_bytes=1), proof)
                altered = deepcopy(question)
                altered["request"]["limits"]["max_bits"] -= 1
                with self.assertRaises(ToolFailure):
                    sc.linked_review(altered, proof, previous)

    def test_selector_uses_exact_installed_contract(self):
        for i, kind in enumerate(KINDS, 71):
            key = "W"+str(i)
            with self.subTest(kind=kind):
                route = guidance.lookup(PROFILE, "workflow:"+key)
                self.assertEqual(route["selector"], "composition:"+kind)
                args = guidance.lookup(PROFILE, route["selector"])
                self.assertEqual(args["tool"], "composition_plan")
                request = args["arguments"]["request"]
                self.assertEqual(request["objects"][request["subject"]]["kind"], kind)
                self.assertEqual(request["objective"]["required_rule"], kind+"_v1")
                registry.model("composition_plan").model_validate(args["arguments"],strict=True)
                for alias in workflows.catalogue()["workflows"][key]["aliases"]:
                    item = guidance.lookup("linear", "find:"+alias)
                    self.assertEqual(item["candidates"][0]["id"], key, alias)
                for other in set(registry.PROFILES)-{PROFILE}:
                    result = guidance.lookup(other, "workflow:"+key)
                    self.assertEqual(result["handoff"]["profile"], PROFILE)
                    self.assertEqual(result["tools"], [])
        for journey, (workflow, kind) in LINKS.items():
            for profile in registry.PROFILES:
                j = guidance.lookup(profile, "journey:"+journey)
                self.assertEqual(j, guidance.lookup(profile, "sequence:S"+journey[1:]))
                self.assertEqual(j["guides"][-1], workflow)
                self.assertEqual(j["contract"], kind+"_v1")
                self.assertTrue(all(x["role"] in ("schedule","hint") for x in j["edges"]))

    def test_registry_rejects_misdirection(self):
        profiles = {p:set(registry.advertised(p)) for p in registry.PROFILES}
        for key in ["W68", "W71", "W87", "J09", "J10"]:
            book = workflows.catalogue()
            if key.startswith("W"):
                book["workflows"][key]["selector"] = "linked:J06"
            else:
                book["journeys"][key]["contract"] = "pole_obstruction_v1"
            with self.assertRaises(ValueError):
                workflows.validate(book, profiles)
        with self.assertRaises(ValueError):
            json.loads('{"W01":{}, "W01":{}}', object_pairs_hook=workflows._unique)


class Completions(unittest.IsolatedAsyncioTestCase):
    async def test_complete_by_prefix(self):
        all_ids = {f"{p}{i:02}" for p,n in (("W",88),("F",8),("J",11)) for i in range(1,n+1)}
        for profile in registry.PROFILES:
            server = service.Service(profile)
            async def get(prefix, **extra):
                response = await server.dispatch("completion/complete", dict(
                    ref=dict(type="ref/resource", uri="encabulator://workflows/{id}"),
                    argument=dict(name="id", value=prefix), **extra))
                return response["completion"]
            self.assertEqual(await get(""), dict(values=sorted(all_ids)[:100],total=107,hasMore=True))
            seen = set()
            for prefix in ("w", "f", "j", "unlisted"):
                names = sorted(x for x in all_ids if x.startswith(prefix.upper()))
                self.assertEqual(await get(prefix), dict(values=names,total=len(names),hasMore=False))
                seen.update(names)
            self.assertEqual(seen, all_ids)
            with self.assertRaises(service.RPCError):
                await get("", cursor="100")
