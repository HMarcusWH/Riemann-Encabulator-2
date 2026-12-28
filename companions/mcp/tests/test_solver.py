"""Replay is available even when native construction is disabled."""
from copy import deepcopy
import json
import os
from pathlib import Path
import unittest
from unittest.mock import patch

from encabulator_mcp import research_math as cases, solver
from encabulator_mcp.backends import available
from encabulator_mcp.failures import Code, ToolFailure
from encabulator_mcp.registry import advertised
from encabulator_mcp.service import RPCError, read_resource

PILOTS = Path(__file__).resolve().parents[2] / "solver/fixtures/examples"
CHECK = cases._engine().load_module("_test_solver", solver.ROOT / "verification/check_solver.py")


def load(name):
    return json.loads(next(PILOTS.glob(name+"-*.json")).read_bytes())


def args(fixture, op):
    return deepcopy(fixture[op+"_call"]["params"]["arguments"])


class Solver(unittest.TestCase):
    def test_inventory(self):
        names = advertised("solver")
        self.assertIn("case_replay", names)
        self.assertEqual(len(names), 8)
        catalogue = cases.case_adapters()
        self.assertEqual(catalogue["count"], 68)
        methods = [m for entry in catalogue["adapters"] for m in entry.get("methods", ())]
        self.assertEqual(len(methods), 37)
        self.assertEqual(set(methods), {r["id"] for r in CHECK.ROUTES})
        uri = "encabulator://solver/v1/relation.member"
        data = json.loads(read_resource(uri, "solver")["text"])
        self.assertEqual(set(data["examples"]), {"q_sparse","q_prepared","q_components","integral_transform"})
        with self.assertRaises(RPCError):
            read_resource(uri, "linear")

    def test_seven_requests(self):
        has_solver = available()["native solver"]
        for path in sorted(PILOTS.glob("*.json")):
            fixture = json.loads(path.read_bytes())
            with self.subTest(path=path.stem):
                for op in ("plan","solve"):
                    if op+"_call" not in fixture:
                        continue
                    request = args(fixture,op)
                    reply = fixture["expected_"+op]
                    solver._verify(CHECK,request,reply,op)
                    if has_solver:
                        self.assertEqual(solver._execute(op,**request),reply)
                if "replay_call" in fixture:
                    with patch.dict(os.environ, {"ENCABULATOR_NATIVE":""}):
                        replay = cases.case_replay(**args(fixture,"replay"))
                        self.assertEqual(replay["objectives"]["complete"], fixture["expected_replay_objectives_complete"])

    def test_inline_caps_apply_before_opening_a_checker(self):
        for kind,name,key,value in [("energy.prefix","energy_prefix","n",6),
                                    ("energy.signed_window","energy_signed_window","level",9)]:
            goal={"format":"encabulator/solver-goal-v1","kind":kind,key:value}
            node=dict(id="probe",adapter=name,goal=goal,evidence={})
            with self.assertRaises(ToolFailure) as error:
                cases.case_replay([node])
            self.assertEqual(error.exception.code,Code.LIMIT)

    def test_old_native_and_untrusted_producer(self):
        request = args(load("02"),"solve")
        with patch.object(solver, "native", side_effect=ToolFailure(Code.FAILED,"Unknown native module")):
            with self.assertRaises(ToolFailure) as failure:
                solver.goal_solve(**request)
            self.assertEqual(failure.exception.code, Code.UNAVAILABLE)
        for key in ("route","scope","goal_sha256","objective_sha256","objective_met","delivery","conclusion"):
            answer = deepcopy(load("02")["expected_solve"])
            answer[key] = None
            with patch.object(solver,"native",return_value=answer), self.assertRaises(ToolFailure) as failure:
                solver.goal_solve(**request)
            self.assertEqual(failure.exception.code, Code.REJECTED, key)

    def test_rank_is_checked_even_if_original_solution_is_valid(self):
        g = json.loads((solver.BASE / "examples/relation/q_prepared.json").read_bytes())
        e = load("02")["expected_solve"]["evidence"]
        e["goal_sha256"] = CHECK.digest(g)
        CHECK.check(g,e)
        for bad in (dict(rows=[],columns=[],coefficients=[]), dict(rows=[False],columns=[0],coefficients=[])):
            g["rank"] = bad
            e["goal_sha256"] = CHECK.digest(g)
            with self.assertRaises(ValueError):
                CHECK.check(g,e)

    def test_refreshed_digests_cannot_change_a_labelled_witness(self):
        a = load("02")["expected_solve"]["evidence"]
        g = args(load("02"),"solve")["goal"]
        for witness in ([], [[0,"1"]], [[False,"1"], [1,"-1"]], [[0,"1"],[0,"-1"]], [[0,"1.0"]]):
            b=deepcopy(a)
            b["leaf"]["certificate"]["witness"]=witness
            with self.assertRaises(ValueError):
                CHECK.check(g,b)
        g["blocks"][1]["columns"][0] = []
        a["goal_sha256"] = CHECK.digest(g)
        with self.assertRaises(ValueError):
            CHECK.check(g,a)

    @unittest.skipUnless(os.environ.get("ENCABULATOR_NATIVE"),"requires native solver")
    def test_joint_rule_with_refreshed_parent_edges(self):
        def node(name, ids, chosen):
            req=args(load("01"),"solve")
            g=req["goal"]
            g["variables"]=["u","v"]
            g["blocks"]=[dict(id=i,columns=[[["a","1"]],[["a","1"]]],target=[["a","1"]]) for i in ids]
            e=solver.goal_solve(**req)["evidence"]
            e["leaf"]["certificate"]["solution"]=[[chosen,"1"]]
            CHECK.check(g,e)
            return dict(id=name,adapter="relation_member",goal=g,evidence=e,expected_goal_sha256=CHECK.digest(g),
                        objective=req["objective"])
        a,b,c=node("left",["x"],0),node("right",["y"],0),node("joint",["x","y"],0)
        edges=[dict(id=n["id"],role="inference",conclusion="relation_member",
                    transformation="stack",rule="same_coefficients_v1") for n in (a,b)]
        c.update(parents=edges,expected_parents=deepcopy(edges))
        def replay():
            return cases.case_replay([a,b,c],requested=["joint"])
        self.assertTrue(replay()["objectives"]["complete"])
        for n in [a,b,c]:
            vector=n["evidence"]["leaf"]["certificate"]["solution"]
            vector[0][0]=1
            r=replay()
            self.assertFalse(r["objectives"]["complete"])
            self.assertEqual(r["nodes"][-1]["status"],"own_claim_only")
            vector[0][0]=0
        c["parents"].pop()
        self.assertFalse(replay()["objectives"]["complete"])
