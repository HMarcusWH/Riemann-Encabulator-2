"""Plan, construct, review and resume with independent installed sessions."""
from copy import deepcopy
from pathlib import Path
import argparse
import json
import runpy
import tempfile

HERE=Path(__file__).resolve().parent
h=runpy.run_path(str(HERE/"stdio_gate.py"))
Server, need, wire = h["Server"],h["need"],h["wire"]


def cases():
    root=HERE.parents[1]/"examples"
    for name in ("joint_tensor_lift","tower_section","k0_comparison","variable_lag",
                 "countable_sweep","product_difference","finite_field_prediction","strict_augmentation",
                 "differential","graded_adapter","k_calculation"):
        sub="conditions" if name=="differential" else "composition"
        q=json.loads((root/sub/f"{name}.json").read_bytes())
        q["objective"]["formal"]=True
        yield name, q, True
        bad=deepcopy(q)
        s=bad["objects"][bad["subject"]]
        if name in ("differential","graded_adapter","k_calculation"):
            continue
        if name=="joint_tensor_lift":
            s["panels"][1]["rhs"]="0"
        if name=="tower_section":
            s["maps"][0][0][0]=["2","0"]
        if name=="k0_comparison":
            s["left"][0]="1"
        if name in ("variable_lag","countable_sweep"):
            s["diagonal"]="2"
        if name=="product_difference":
            s["transition"]="2"
        if name=="finite_field_prediction":
            s["order"]="7"
        if name=="strict_augmentation":
            s["products"][-1]="9"
        yield name+"-negative",bad,False
    for name in ("product_difference","variable_lag"):
        q=json.loads((root/"composition"/f"{name}.json").read_bytes())
        q["objective"]["formal"]=True
        obj=q["objects"][q["subject"]]
        if name=="product_difference":
            obj["transition"]=dict(law="square_reset",between="2",start=64)
        else:
            obj.update(head=["0","2","3"],square_sign=True)
        yield name+"-squares",q,True
    for diagonal in ("1","0"):
        q=json.loads((root/"composition"/"variable_lag.json").read_bytes())
        q["objects"][q["subject"]]=dict(kind="variable_lag",ring="Z",model="growing_cyclic_v1",
            rank="n+1",relation="2",assembly="product",diagonal=diagonal)
        yield "growing-cyclic-"+diagonal,q,diagonal=="1"
    q=h["request"]("CA5")
    q["objects"]["problem"]["source"]["bands"]=[
        [["1","1"],["1","1"]],[["17","0"],["0","0"]]]
    q["limits"]["max_attempts"]=6
    yield "second-pivot",q,True
    q=h["request"]("CM3")
    q["objects"]["problem"]["target"]="limit"
    yield "infinite-limit",q,False


def signed_comparison(args):
    record=json.loads((args.out/"joint_tensor_lift.json").read_bytes())
    proof=record["result"]["proof"]
    q=record["request"]
    r=json.loads((args.out/"k0_comparison.json").read_bytes())["request"]
    t=int(record["independent"]["conclusion"]["decision"]["numerators"][0])
    need(t==3,"graded sign")
    b=r["objects"][r["subject"]]
    b.update(left=[str(2*t),"0"],right=["0",str(t)])
    question=dict(format="encabulator/linked-question-v2",journey="J05",requested_link="tensor_to_split",
                  goals=dict(tensor=q,relation=r),max_evidence_bytes=1048576)
    with tempfile.TemporaryDirectory() as work:
        with Server(args.producer.absolute(),work,args.lean.absolute(),args.native.absolute()) as server:
            relation=server.call(r)["proof"]
        with Server(args.reviewer.absolute(),work,args.lean.absolute()) as server:
            ev=dict(tensor=proof)
            prefix=server.tool("linked_review",question=question,proof=ev)
            need(prefix["pending"]==["relation"],prefix)
            ev["relation"]=relation
            full=server.tool("linked_review",question=question,proof=ev,prefix=prefix)
            need(full["finite_comparison"] and full["status"]=="stopped" and
                 full["obligations"]==["quotient_comparison","overlap","global_vanishing"],full)
            changed=deepcopy(question)
            changed["goals"]["relation"]["objects"][r["subject"]].update(left=["2","0"],right=["0","1"])
            # This relation is true in its own right, but uses t=1.
            other=json.loads((args.out/"k0_comparison.json").read_bytes())["result"]["proof"]
            server.tool("linked_review",question=changed,proof=dict(tensor=proof,relation=other),
                        error="CERTIFICATE_REJECTED")
            (args.out/"tensor-to-split.json").write_bytes(wire(dict(question=question,evidence=ev,prefix=prefix,full=full)))
            print("J05 signed tensor -> split class OK",flush=True)


def run(args):
    args.out.mkdir(exist_ok=True,parents=True)
    for name,q,positive in cases():
        with tempfile.TemporaryDirectory() as work:
            def server(native):
                return Server(args.producer.absolute() if native else args.reviewer.absolute(),
                              work,args.lean.absolute(),args.native.absolute() if native else None)
            with server(True) as producer:
                if name.startswith("growing-cyclic-"):
                    info=producer.tool("engine_status",guide="composition:variable_lag")
                    guided=info["arguments"]["request"]
                    guided["objects"][guided["subject"]]=dict(info["alternate_subject"],diagonal=name[-1])
                    need(guided==q,"guide selected a different presentation")
                plan=producer.call(q,plan=True)
                need(plan["status"]=="planned" and not plan["alternatives"][0]["missing"],plan)
                out=producer.call(q)
                need(out["status"]=="checked" and out["objective_met"] is positive,out)
                if name.startswith("growing-cyclic-"):
                    consequence="three_term_elimination" if positive else "no_right_inverse_at_zero"
                    need(out["verification"]["conclusion"]["consequence"]==consequence,out)
                if name=="second-pivot":
                    transition=out["trace"][0]
                    need(transition["event"]=="backtrack" and transition["discarded"]==[0,0]
                         and transition["selected"]==[0,1] and out["work"]["attempts"]==6,transition)
                    need(out["verification"]["conclusion"]["torsion"]==["17"],out)
                proof=out["proof"]
                need(out["verification"]["formal"],out)
                stopped=None
                if len(proof["candidate"]["nodes"])>1:
                    tiny=deepcopy(q)
                    tiny["limits"]["max_attempts"]=1
                    stopped=producer.call(tiny)
                    need(stopped["status"]=="open" and not stopped.get("proof"),stopped)
            with server(False) as reviewer:
                reviewed=reviewer.call(q,proof)
                need(wire(reviewed)==wire(out["verification"]),"independent review mismatch")
                broken=deepcopy(proof)
                broken["formal_receipt"]["declaration"]="foreign"
                reviewer.call(q,broken,error="CERTIFICATE_REJECTED")
            with server(True) as fresh:
                if stopped and stopped.get("checkpoint"):
                    final=fresh.tool("composition_solve",request=q,action="resume",checkpoint=stopped["checkpoint"])
                else:
                    final=fresh.call(q)
                need(wire(final["proof"])==wire(proof),"restart mismatch")
                if name=="second-pivot":
                    need([t["event"] for t in final["trace"]]==["restored","backtrack","selected"],final)
                    need(final["work"]["attempts"]==6,"reset search budget")
            (args.out/(name+".json")).write_bytes(wire(dict(request=q,plan=plan,result=out,
                independent=reviewed,stop=stopped,restarted=final)))
            print(name,"OK",flush=True)
    signed_comparison(args)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    for field in ("producer","reviewer","lean","native","out"):
        p.add_argument("--"+field,type=Path,required=True)
    run(p.parse_args())
