"""Replay is available even when native construction is disabled."""
from copy import deepcopy
import json
import os
import subprocess
from pathlib import Path
import unittest
from unittest.mock import patch

from encabulator_mcp import research_math as cases, solver, bridge, backends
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
        self.assertEqual(len(names), 9)
        catalogue = cases.case_adapters()
        self.assertEqual(catalogue["count"], 100)
        methods = [m for entry in catalogue["adapters"] for m in entry.get("methods", ())]
        self.assertEqual(len(methods), 70)
        self.assertEqual(set(methods), {r["id"] for r in CHECK.ROUTES})
        uri = "encabulator://solver/v1/relation.member"
        data = json.loads(read_resource(uri, "solver")["text"])
        self.assertEqual(set(data["examples"]), {"q_sparse","q_prepared","q_components","integral_transform"})
        with self.assertRaises(RPCError):
            read_resource(uri, "linear")
        with self.assertRaises(RPCError):
            read_resource("encabulator://solver/v1/other/relation.member", "solver")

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

    @unittest.skipUnless(os.environ.get("ENCABULATOR_NATIVE"),"needs a matching native bridge")
    def test_negotiation_precedes_construction(self):
        request = args(load("02"),"solve")
        exe = os.environ["ENCABULATOR_NATIVE"]
        expected = backends.native_identity()
        versions = json.loads((Path(__file__).resolve().parents[3] / "qa/calculus/versions.json").read_bytes())
        self.assertEqual(expected["native"], versions["current"]["native"])
        self.assertEqual(expected["solver"], versions["solver_capabilities"])
        self.assertEqual((expected["solver"]["routes"],expected["solver"]["goals"]),(70,57))
        for module in ("solver","composition"):
            raw = json.dumps([module,"solve",request]).encode()
            self.assertEqual(json.loads(subprocess.check_output([exe],input=raw,timeout=10)),
                             {"error":"Unknown native module"})
        # Alpha 13 and 14 share registry digests. Both worker versions must
        # still match, independently of whether those digests changed.
        versions_to_reject = {key: versions["previous"][key] for key in ("native", "solver")}
        for key in (*versions_to_reject, "catalogue_sha256","calculus_sha256","roles_sha256","composition_sha256"):
            stale = deepcopy(expected)
            component = stale if key == "native" else stale["solver"]
            component[key] = versions_to_reject.get(key, "0"*64)
            bridge._negotiate.cache_clear()
            with self.subTest(key=key), patch.object(bridge,"native",return_value=stale) as probe, \
                    patch.object(bridge.subprocess,"run",side_effect=AssertionError("producer was started")):
                for module in ("solver","composition"):
                    with self.assertRaises(ToolFailure) as failure:
                        solver.native(module,"solve",request)
                    self.assertEqual(failure.exception.code,Code.UNAVAILABLE)
                self.assertEqual(probe.call_count,2)
                probe.assert_called_with("runtime","capabilities",{},timeout=3)
        bridge._negotiate.cache_clear()
        with patch.object(backends,"native_identity",wraps=backends.native_identity) as probe:
            reply = solver.goal_solve(**request)
            self.assertEqual(reply["status"],"checked")
            self.assertEqual(solver.goal_solve(**request),reply)
            self.assertEqual(probe.call_count,1)
        bridge._negotiate.cache_clear()

    def test_summary_requires_independent_replay(self):
        request = args(load("02"),"solve")
        original = load("02")["expected_solve"]
        with patch.object(solver, "REQUEST_LIMIT", 1), patch.object(solver, "native", return_value=original):
            summary = solver.goal_solve(**request)
            self.assertEqual(summary["delivery"]["status"], "offline")
            self.assertEqual(summary["evidence_sha256"], CHECK.digest(original["evidence"]))
            self.assertEqual(summary["answer_sha256"], CHECK.digest(original))
            self.assertNotIn("evidence",summary)
            self.assertLessEqual(solver.result_bytes(summary),2048)
            small = deepcopy(request)
            small["limits"]["replay_work"] = 1
            with self.assertRaises(ToolFailure) as low:
                solver.goal_solve(**small)
            self.assertEqual(low.exception.code,Code.LIMIT)
            original["evidence"]["leaf"]["certificate"]["witness"] = []
            with self.assertRaises(ToolFailure) as bad:
                solver.goal_solve(**request)
            self.assertEqual(bad.exception.code,Code.REJECTED)

    @unittest.skipUnless(os.environ.get("ENCABULATOR_NATIVE"),"requires native solver")
    def test_real_batch_too_large_for_subsequent_inline_replay(self):
        request = args(load("02"),"solve")
        labels = ["r"+str(i) for i in range(64)]
        block = dict(id="matrix",columns=[[[s,"1"]] for s in labels],
                     targets=[[[s,str(10**31+j)] for s in labels] for j in range(64)])
        request["goal"].update(kind="relation.batch",variables=labels,blocks=[block])
        request["limits"].update(construct_work=10_000_000, replay_work=100_000)
        request["objective"]["conclusion"]={"decided":True}
        self.assertLess(solver.call_bytes("goal_solve",request),solver.REQUEST_LIMIT)
        summary=solver.goal_solve(**request)
        self.assertEqual(summary["delivery"]["status"],"offline")
        self.assertGreater(summary["delivery"]["bytes"], solver.REQUEST_LIMIT)
        self.assertTrue(summary["objective_met"])
        self.assertEqual(summary["answer_sha256"],CHECK.digest(solver.native("solver","solve",request)))

    def test_inline_caps_apply_before_opening_a_checker(self):
        for kind,name,key,value in [("energy.prefix","energy_prefix","n",6),
                                    ("energy.signed_window","energy_signed_window","level",9)]:
            goal={"format":"encabulator/solver-goal-v1","kind":kind,key:value}
            node=dict(id="probe",adapter=name,goal=goal,evidence={})
            with self.assertRaises(ToolFailure) as error:
                cases.case_replay([node])
            self.assertEqual(error.exception.code,Code.LIMIT)
            self.assertIn(cases._OFFLINE, str(error.exception))
            request = dict(args(load("02"), "solve"), goal=goal)
            for call in (solver.goal_plan, solver.goal_solve):
                with self.assertRaises(ToolFailure) as failure:
                    call(**request)
                self.assertEqual(failure.exception.code, Code.LIMIT)
                packet = failure.exception.result(call.__name__, request)["structuredContent"]
                self.assertIn(packet["recovery"]["offline_route"], packet["message"])
                self.assertNotIn("research_case", packet["message"])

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
