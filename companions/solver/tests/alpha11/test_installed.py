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
                 "differential"):
        sub="conditions" if name=="differential" else "composition"
        q=json.loads((root/sub/f"{name}.json").read_bytes())
        q["objective"]["formal"]=True
        yield name, q, True
        bad=deepcopy(q)
        s=bad["objects"][bad["subject"]]
        if name=="differential":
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
    q=h["request"]("CM3")
    q["objects"]["problem"]["target"]="limit"
    yield "infinite-limit",q,False


def run(args):
    args.out.mkdir(exist_ok=True,parents=True)
    for name,q,positive in cases():
        with tempfile.TemporaryDirectory() as work:
            def server(native):
                return Server(args.producer.absolute() if native else args.reviewer.absolute(),
                              work,args.lean.absolute(),args.native.absolute() if native else None)
            with server(True) as producer:
                plan=producer.call(q,plan=True)
                need(plan["status"]=="planned" and not plan["alternatives"][0]["missing"],plan)
                out=producer.call(q)
                need(out["status"]=="checked" and out["objective_met"] is positive,out)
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
            (args.out/(name+".json")).write_bytes(wire(dict(request=q,plan=plan,result=out,
                independent=reviewed,stop=stopped,restarted=final)))
            print(name,"OK",flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    for field in ("producer","reviewer","lean","native","out"):
        p.add_argument("--"+field,type=Path,required=True)
    run(p.parse_args())
