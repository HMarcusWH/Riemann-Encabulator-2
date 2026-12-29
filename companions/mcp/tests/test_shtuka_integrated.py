"""Cross the native, independent review, formal and installed MCP boundaries."""
from copy import deepcopy
from itertools import product
import json
import os
from pathlib import Path
import unittest
from unittest.mock import patch

from encabulator_mcp import shtuka as api
from encabulator_mcp.failures import Code, ToolFailure
from encabulator_mcp.limits import encode, RESULT_LIMIT
from encabulator_mcp.solver_composition import composition_solve
from test_solver_composition import installed_server, validate


def sample(key):
    return deepcopy(api.describe(key)["operations"][key]["example"]["data"])


def solve(key, data):
    r = api.shtuka("solve", key, data)
    assert api.shtuka("check", key, data, r["evidence"]) == r
    return r["evidence"]


def select(items):
    return dict(operation="discover_conditions", threshold=4, candidates=items)


def residual(n):
    q = sample("schur_pages")
    q["source"]["differentials"][0][1][1] = str(n+1)
    return dict(operation="schur_pages", data=q, stable_by=4, chain_at_most=1)


@unittest.skipUnless(os.environ.get("ENCABULATOR_NATIVE"), "needs the matching release worker")
class Integrated(unittest.TestCase):
    def test_scale_and_basis(self):
        q = sample("discover_conditions")
        d = q["data"]["goal"]["complex"]["d"]
        for col in d:
            col[:] = ["1000001" if x == "1" else x for x in col]
        ev = solve("discover_conditions",q)
        fact = ev["result"]["original"]
        self.assertEqual(fact["scale"],"1/1000001")
        fact["scale"]="1"
        with self.assertRaises(ToolFailure):
            api.shtuka("check","discover_conditions",q,ev)
        zero = ["0"]*4
        outputs = []
        for matrix in ([["0","1","0","0"],zero,["0","0","0","1"],zero],
                       [["0","1","1","0"],["0","0","0","-1"],["0","0","0","1"],zero]):
            g = q["data"]["goal"]
            g["filtration"] = [0,1,1,2]
            g["complex"].update(degrees=[0,1,1,2],d=matrix)
            outputs.append(solve("discover_conditions",q)["result"]["original"])
        self.assertEqual([x["active_pages"] for x in outputs],[[1],[1]])
        self.assertEqual({x["chain_bound"] for x in outputs},{1,2})

    def test_new_objectives_source_binding_and_ties(self):
        key="select_candidates"
        q=select([residual(i) for i in [1,2,3,1]])
        ev=solve(key,q)
        goals=[dict(stable_by=4,integral_member=True,chain_at_most=1,survivors_at_least=0),
               dict(formal_schedule=True),dict(integral_member=False)]
        with patch.object(api,"native",side_effect=AssertionError):
            a,b,c=api.shtuka("evaluate",key,q,ev,goals)["assessment"]["answers"]
        self.assertEqual([d["facts"]["smith_diagonal"][-1] for d in a["decisions"]],["1","2","3","1"])
        self.assertEqual(a["pareto"],[0,3])
        self.assertEqual(c["pareto"],[1,2])
        self.assertFalse(b["complete"])
        self.assertEqual(b["decisions"][1]["missing"],["formal_schedule"])
        q["threshold"]=5
        with self.assertRaises(ToolFailure):
            api.shtuka("evaluate",key,q,ev,goals)

    def test_partial_coverage_and_capacity(self):
        key="select_candidates"
        q=select([residual(1),{},residual(3)])
        with self.assertRaises(ToolFailure):
            api.shtuka("solve",key,q)
        q.update(partial=True,start=0,limit=2)
        r=solve(key,q)["result"]
        self.assertEqual((r["covered"],r["next"],r["complete"]),(1,2,False))
        self.assertEqual(r["decisions"][1]["status"],"unresolved")
        q["start"]=2
        self.assertEqual(solve(key,q)["result"]["decisions"][0]["index"],2)
        w=sample("block_window")
        w.update(blocks=[-1000001]+list(range(-12,12)),partial=True,limit=25)
        ev=solve("block_window",w)
        r=ev["result"]
        self.assertFalse(r["complete"])
        self.assertEqual({x["unresolved"] for x in r["rows"] if "unresolved" in x},
                         {"capacity","outside_contract"})
        r["complete"]=True
        with self.assertRaises(ToolFailure):
            api.shtuka("check","block_window",w,ev)

    def test_heterogeneous_delivery_and_retry(self):
        w=sample("block_window")
        w.update(blocks=list(range(10)),limit=10,partial=True)
        wide=dict(operation="block_window",action="solve",data=w)
        slim=dict(operation="charge_branch",action="solve",data=sample("charge_branch"))
        both=api.shtuka(batch=[wide]+[slim]*7)
        self.assertGreater(both["items"][0]["result"]["delivery"]["evidence_bytes"],65536)
        requests=[wide]*6+[slim,wide]
        batch=api.shtuka(batch=requests)
        self.assertLessEqual(len(encode({"ok":batch})),RESULT_LIMIT)
        found={x["index"]:x["result"] for x in batch["items"] if "result" in x}
        self.assertTrue(batch["retry_batches"])
        for group in batch["retry_batches"]:
            for index,row in zip(group,api.shtuka(batch=[requests[i] for i in group])["items"],strict=True):
                found[index]=row["result"]
        self.assertEqual([found[i] for i in range(8)],
                         [both["items"][0 if req==wide else 1]["result"] for req in requests])
        for d,e,stage in [({"x":"x"*65536},None,"input"),(w,{"x":"x"*163840},"evidence")]:
            with self.assertRaises(ToolFailure) as fail:
                api.shtuka("check" if e else "solve","block_window",d,e)
            self.assertEqual((fail.exception.code,fail.exception.stage),(Code.LIMIT,stage))

    def test_compatibility_probe(self):
        cap=api.native("shtuka","capabilities",{})
        with patch.object(api,"native",return_value=cap):
            cap["catalogue_sha256"]="0"*64
            self.assertTrue(api.producer_available())
            cap["probe"]["shear_distance"]+=1
            self.assertFalse(api.producer_available())
            cap["probe"]["shear_distance"]-=1
            cap["schema_sha256"]="a"*64
            self.assertFalse(api.producer_available())

    def test_loss_noise_and_minimum(self):
        key="recovery_design"
        d=dict(measurements=[["1"],["1"],["1/100"]],costs=[1,1,1],target=["1"],
               loss=0,radius="1",max_error_squared="1")
        ev=solve(key,d)
        self.assertEqual(ev["result"]["winners"],[1,2])
        self.assertEqual(ev["result"]["panels"][4]["error_squared"],"10000")
        d["loss"]=1
        self.assertEqual(solve(key,d)["result"]["winners"],[3])
        d.update(measurements=[["1","0"],["0","1"]]*2,target=[["1","0"],["0","1"]],costs=[1,2]*2)
        ev=solve(key,d)
        self.assertEqual(ev["result"]["winners"],[15])
        ev["result"]["panels"][1][0]["decoder"]=["2"]
        with self.assertRaises(ToolFailure):
            api.shtuka("check",key,d,ev)

    def test_charge_paths_and_changed_relation(self):
        for leaves in product((-1,1), repeat=4):
            q=dict(leaves=list(leaves),threshold=sum(leaves),exponent=0)
            ev=solve("charge_branch",q)
            self.assertEqual(ev["result"]["scope"],"signed_branch_only")
        ev["result"]["scope"]="minimum_cost"
        with self.assertRaises(ToolFailure):
            api.shtuka("check","charge_branch",q,ev)
        for key in ["map_transfer","moment_observations"]:
            q=sample(key)
            ev=solve(key,q)
            if key=="map_transfer":
                ev["result"]["columns"][0][0]="9"
            else:
                q["center"]=-1
                ev["input_sha256"]=api._checker().digest(dict(operation=key,data=q))
            with self.assertRaises(ToolFailure):
                api.shtuka("check",key,q,ev)

    def test_active_lifts_and_adaptive_production(self):
        for b in (2,-16):
            q=sample("transport_page")
            q.update(block=b,page=abs(b)+1)
            # Add a permanent class so the adjacent target is nonempty.
            source=q["source"]
            source["weights"][1].append(0)
            source["differentials"][0].append(["0","0"])
            source["rhs"].append("0")
            for axis,weight in (("linear",1),("absolute",0)):
                source["index"][axis][1].append(weight)
            ev=solve("transport_page",q)
            self.assertEqual(ev["result"]["summary"]["stable_dimension"],1)
            handoffs=api.shtuka("check","transport_page",q,ev)["handoffs"]
            for name in ("pages_target","reduced_pages_target"):
                child=composition_solve(**handoffs[name])
                self.assertTrue(child["objective_met"])
                self.assertEqual(composition_solve(**handoffs[name],action="check",proof=child["proof"]),
                                 child["verification"])
            w=ev["result"]["projection"]["evidence"]["result"]
            self.assertEqual(w["conclusion"]["page"],q["page"])
            w["proof"]["comparison"]["page"][0][0]="-1"
            with self.assertRaises(ToolFailure):
                api.shtuka("check","transport_page",q,ev)
        root=Path(__file__).resolve().parents[2]
        request=json.loads((root/"solver/examples/composition.json").read_bytes())
        request["policy"].update(version=2,preferred_strategies=["direct"])
        answer=composition_solve(request,action="adaptive")
        self.assertEqual(composition_solve(request,action="check",proof=answer["proof"]),answer["verification"])

    @unittest.skipUnless(os.environ.get("ENCABULATOR_LEAN"), "requires Lean 4.37.1")
    def test_translation_proofs(self):
        for op in ("translated_couple","indexed_family_pages","sparse_family_pages"):
            d=sample(op)
            ev=api.shtuka("compose",op,d)["evidence"]
            self.assertIn("translation_check",ev["conclusion"])
            if op!="sparse_family_pages":
                self.assertFalse(ev["conclusion"]["premises"]["indexed_couple"]["formal"])
            with patch.dict(os.environ,ENCABULATOR_NATIVE=""):
                self.assertTrue(api.shtuka("review",op,d,ev)["verified"])
            ev["conclusion"]["translation_check"]["question_sha256"]="0"*64
            with self.assertRaises(ToolFailure):
                api.shtuka("review",op,d,ev)

    @unittest.skipUnless(os.environ.get("ENCABULATOR_LEAN"), "requires Lean 4.37.1")
    def test_installed_join_and_substitution(self):
        def invoke(server,q):
            reply=server("tools/call",dict(name="shtuka",arguments=q))
            self.assertFalse(reply["isError"],str(reply)[:500])
            validate("shtuka",reply["structuredContent"])
            return reply["structuredContent"]
        with installed_server(True,lean=True) as producer, installed_server(False,lean=True) as reviewer:
            q=dict(operation="compressed_tower",data=sample("compressed_tower"),action="compose")
            answer=invoke(producer,q)
            self.assertEqual({o["obligation"] for o in answer["conclusion"]["outstanding"]},{"theorem_8_2"})
            review=dict(q,action="review",evidence=answer["evidence"])
            self.assertEqual(invoke(reviewer,review),answer)
            a=invoke(reviewer,dict(review,action="evaluate",objectives=[dict(formal_schedule=True)]))
            self.assertEqual(a["assessment"]["answers"][0]["pareto"],[0])
            ev=deepcopy(answer["evidence"])
            links=ev["links"]
            ev["children"][links["original_conditions"]]=ev["children"][links["reduced_conditions"]]
            with self.assertRaises(ToolFailure):
                api.shtuka(**dict(review,evidence=ev))


if __name__=="__main__":
    unittest.main()
