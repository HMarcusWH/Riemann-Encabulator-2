"""Installed MCP production, portable review, engine bridges and mutation tests."""
from copy import deepcopy
import os
import unittest
from unittest.mock import patch

from encabulator_mcp import registry, service, shtuka as api
from encabulator_mcp.failures import Code, ToolFailure
from test_solver_composition import installed_server, validate


def sample(op):
    return deepcopy(api.describe(op)["operations"][op]["example"])


def solve(op, **data):
    return api.shtuka("solve", op, data)["evidence"]


def review(request, evidence):
    return api.shtuka(**dict(request, action="check", evidence=evidence))


class Portable(unittest.TestCase):
    def test_inventory_and_profiles(self):
        for profile in ("full", "solver", "solver-composition"):
            self.assertIn("shtuka", registry.advertised(profile))
        self.assertNotIn("shtuka", registry.advertised("analysis"))
        with patch.dict(os.environ, ENCABULATOR_NATIVE=""), patch.object(api, "native", side_effect=AssertionError):
            book = api.shtuka("catalogue")
            self.assertEqual(len(book["operations"]), 37)
            validate("shtuka", book)
            status = service.capabilities("solver", ["shtuka"])["tools"]["shtuka"]
            self.assertEqual(status["actions"], dict(solve=False, check=True, catalogue=True))
            for bad in (dict(action="check"), dict(action="catalogue", data={}),
                        dict(action="solve", data={}, operation="unknown"), dict(action="solve", evidence={})):
                with self.assertRaises(ToolFailure) as ctx:
                    api.shtuka(**bad)
                self.assertEqual(ctx.exception.code, Code.INVALID)


@unittest.skipUnless(os.environ.get("ENCABULATOR_NATIVE"), "requires matching installed producer")
class EndToEnd(unittest.TestCase):
    def test_two_installed_servers_every_operation(self):
        def call(server, name, args):
            reply = server("tools/call", dict(name=name, arguments=args))
            self.assertFalse(reply["isError"], str(reply)[:500])
            result = reply["structuredContent"]
            validate(name, result)
            return result

        with installed_server(True) as producer, installed_server(False) as reviewer:
            book = call(reviewer, "shtuka", dict(action="catalogue"))
            guide = call(producer, "engine_status", {"guide": "shtuka:compressed_tower"})
            self.assertTrue(guide["actions"]["solve"])
            self.assertEqual(guide["arguments"], book["operations"]["compressed_tower"]["example"])
            examples = [v["example"] for v in book["operations"].values()]
            for start in range(0, len(examples), 8):
                requests = examples[start:start+8]
                answers = call(producer, "shtuka", dict(batch=requests))["items"]
                checks = []
                for item, request in zip(answers, requests, strict=True):
                    self.assertIn("result", item, request["operation"])
                    self.assertTrue(item["result"]["verified"])
                    checks.append(dict(request, action="check", evidence=item["result"]["evidence"]))
                checked = call(reviewer, "shtuka", dict(batch=checks))["items"]
                for a, b in zip(answers, checked, strict=True):
                    self.assertEqual(a["result"], b["result"])
            check = checks[0]
            bad = dict(check, evidence=dict(check["evidence"], input_sha256="0"*64))
            batch = call(reviewer, "shtuka", dict(batch=[bad, check, requests[0]]))["items"]
            self.assertEqual(batch[0]["failure"]["code"], Code.REJECTED)
            self.assertTrue(batch[1]["result"]["verified"])
            self.assertEqual(batch[2]["failure"]["code"], Code.UNAVAILABLE)

    def test_reuse_proposals_never_verdicts(self):
        request = sample("filtered_defect")
        reordered = dict(request, data=dict(reversed(list(request["data"].items()))))
        different = dict(request, data=dict(request["data"], shift=-33))
        checker = api._checker()
        with patch.object(api, "_checker", return_value=checker), patch.object(
                checker, "check", wraps=checker.check) as replay, patch.object(
                api, "native", wraps=api.native) as native:
            items = api.shtuka(batch=[request, reordered, different])["items"]
            self.assertEqual(replay.call_count, 3)
            self.assertEqual(native.call_count, 2)
            self.assertEqual(items[0]["result"], items[1]["result"])
            self.assertNotEqual(items[1]["result"], items[2]["result"])
            api.shtuka(**request)
            self.assertEqual(native.call_count, 3)

    def test_cross_engine_obligations_and_mutations(self):
        request = sample("compressed_tower")
        evidence = api.shtuka(**request)["evidence"]
        out = evidence["result"]
        self.assertEqual(out["original"]["active_pages"], [0, 3])
        self.assertEqual(out["reduced"]["active_pages"], [3])
        self.assertFalse(out["subject"]["summary"]["integral_member"])
        for side in ("original", "reduced"):
            self.assertEqual(out[side]["stable_from"], 4)
            self.assertEqual(out[side]["chain_bound"], 1)
            tower = out[side]["translation"]["summary"]
            self.assertEqual(tower["obligations"], ["theorem_8_2"])
            self.assertTrue(tower["W_zero"])
            self.assertFalse(tower["boardman_applied"])
        with patch.object(api, "native", side_effect=AssertionError):
            for path, replacement in [
                (("reduced", "active_pages"), [0, 3]),
                (("original", "chain_bound"), True),
                (("original", "root", "conditions", "certificate", "potential"), [0]*4),
                (("original", "translation", "summary", "boardman_applied"), True),
                (("reduced", "translation", "summary", "obligations"), []),
                (("subject", "summary", "integral_member"), True),
                (("subject", "reduced_pages"), out["subject"]["pages"]),
            ]:
                bad = deepcopy(evidence)
                target = bad["result"]
                for key in path[:-1]:
                    target = target[key]
                target[path[-1]] = replacement
                with self.assertRaises(ToolFailure, msg=str(path)) as exc:
                    review(request, bad)
                self.assertEqual(exc.exception.code, Code.REJECTED)
            moved = dict(request, data=dict(request["data"], block=1))
            forged = dict(evidence, input_sha256=api._checker().digest(dict(
                operation=moved["operation"], data=moved["data"])))
            with self.assertRaises(ToolFailure):
                review(moved, forged)

    def test_all_page_sources_and_differential_scaling(self):
        for name in ("schur_pages", "family_pages", "boardman_pages", "filtered_page_ranks"):
            data = sample(name)["data"]
            if name == "filtered_page_ranks":
                c = data["goal"]["complex"]
                c.update(degrees=[0, 0, -1, -1], grading="chain")
                c["d"][0][2], c["d"][1][3] = "1/2", "1/3"
            result = solve("discover_conditions", operation=name, data=data,
                           stable_by=0, chain_at_most=12)["result"]["original"]
            self.assertTrue(result["chain_at_most_met"])
            self.assertFalse(result["stable_by_met"])
            if name == "filtered_page_ranks":
                self.assertEqual(result["scale"], "6")
                law = result["subject"]["law"]
                self.assertEqual(law["matrix"][2], [3, 6, 0, 0])
                self.assertEqual(law["degrees"], [0, 0, 1, 1])

    def test_distinct_witnesses_and_vacuity(self):
        request = sample("select_candidates")
        proof = api.shtuka(**request)["evidence"]
        self.assertEqual(len(proof["result"]["witnesses"]), 2)
        decisions = proof["result"]["decisions"]
        self.assertEqual([x["status"] for x in decisions], ["fail", "pass", "fail"])
        decisions[2]["witness"] = 1
        with self.assertRaises(ToolFailure):
            review(request, proof)
        for op, threshold in (("filtered_defect", 0), ("realize_legs", 1), ("division_inclusion", 1),
                              ("filtered_page_ranks", 2), ("family_pages", 5),
                              ("schur_pages", 4), ("boardman_pages", 3)):
            candidate = sample(op)["data"]
            if op == "division_inclusion":
                candidate["cap"] = 1
            r = solve("select_candidates", operation=op, candidates=[candidate]*2, threshold=threshold)["result"]
            self.assertEqual(len(r["witnesses"]), 1)
            if op == "division_inclusion":
                self.assertEqual(r["decisions"][0]["status"], "vacuous")
        for candidates in ([], [{}]*17):
            with self.assertRaises(ToolFailure):
                solve("select_candidates", operation="jets_erasure", candidates=candidates, threshold=0)
