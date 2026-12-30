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
    def test_rank_limit_covers_pivot_normalization(self):
        from fractions import Fraction
        q = Fraction(1, 2**9000)
        with self.assertRaisesRegex(ValueError, "rank arithmetic limit"):
            api._checker().rank([[q, 1/q]])

    def test_inventory_and_profiles(self):
        for profile in ("full", "solver", "solver-composition"):
            self.assertIn("shtuka", registry.advertised(profile))
        self.assertNotIn("shtuka", registry.advertised("analysis"))
        with patch.dict(os.environ, ENCABULATOR_NATIVE=""), patch.object(api, "native", side_effect=AssertionError):
            with patch("encabulator_mcp.research_math._engine", side_effect=AssertionError):
                book = api.shtuka("catalogue")
                self.assertEqual(set(book["operations"]),set(api._checker().catalogue()))
            self.assertTrue({"compressed_tower","select_candidates","family_pages","block_window","transport_page"} <= book["operations"].keys())
            validate("shtuka", book)
            status = service.capabilities("solver", ["shtuka"])["tools"]["shtuka"]
            self.assertEqual({k:v for k,v in status["actions"].items() if k != "review"},
                             dict(solve=False, check=True, catalogue=True, evaluate=True, plan=True,compose=False))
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

    @unittest.skipUnless(os.environ.get("ENCABULATOR_LEAN"), "requires the pinned Lean compiler")
    def test_installed_formal_composition_handoffs(self):
        def call(server, name, args):
            reply = server("tools/call", dict(name=name, arguments=args))
            self.assertFalse(reply["isError"], str(reply)[:500])
            return reply["structuredContent"]

        with installed_server(True, lean=True) as producer, installed_server(False, lean=True) as reviewer:
            for op, route in (("compressed_tower", None), ("family_pages", "direct"),
                              ("family_pages", "crossing")):
                args = sample(op)
                if route:
                    args["data"]["route"] = route
                answer = call(producer, "shtuka", args)
                checked = call(reviewer, "shtuka", dict(args, action="check", evidence=answer["evidence"]))
                self.assertEqual(checked["handoffs"], answer["handoffs"])
                expected = {"filtered_family"} if route else {
                    "original_conditions", "reduced_conditions", "integral_schur"}
                self.assertEqual(set(checked["handoffs"]), expected)
                for name, request in checked["handoffs"].items():
                    with self.subTest(name=name, route=route):
                        self.assertTrue(request["request"]["objective"]["formal"])
                        plan = call(producer, "composition_plan", request)
                        self.assertEqual(plan["missing"], [])
                        proof = call(producer, "composition_solve", request)
                        self.assertTrue(proof["objective_met"])
                        replay = call(reviewer, "composition_solve",
                                      dict(request, action="check", proof=proof["proof"]))
                        self.assertEqual(replay, proof["verification"])
                        self.assertTrue(replay["formal"])
                        result = answer["evidence"]["result"]
                        claim = replay["conclusion"]
                        if route:
                            self.assertEqual(claim["obstruction_route"], route)
                            self.assertTrue(claim["boardman_applied"])
                            self.assertTrue(claim["strong_convergence"])
                        elif name == "integral_schur":
                            self.assertEqual(claim["image_member"], result["subject"]["summary"]["integral_member"])
                            self.assertEqual(claim["cancelled"], result["subject"]["summary"]["cancelled"])
                        else:
                            original = result[name.removesuffix("_conditions")]["root"]
                            self.assertEqual(claim["family_sha256"], original["family_sha256"])
                            self.assertEqual(claim["certificate"], original["conditions"]["certificate"])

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

    def test_empty_reduction_has_no_tower_obligation(self):
        source = dict(kind="integral_schur", ring="Z", weights=[[0], [0]], differentials=[[["1"]]],
                      degree=0, pivot=None, index=None, rhs=["1"])
        answer = solve("compressed_tower", source=source, block=0, step=3, chain_at_most=1, stable_by=0)
        reduced = answer["result"]["reduced"]
        self.assertEqual(reduced["translation"], {"status": "empty_block"})
        self.assertEqual(reduced["stable_from"], 0)
        self.assertTrue(reduced["stable_by_met"])
        self.assertFalse(answer["result"]["original"]["stable_by_met"])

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
        truncated = deepcopy(proof)
        truncated["result"]["witnesses"].pop()
        with self.assertRaisesRegex(ValueError, "missing candidate"):
            api._checker().check("select_candidates", request["data"], truncated)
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
