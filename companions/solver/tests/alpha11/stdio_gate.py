"""Exercise two installed wheels with a producer-free reviewer.
Invoke with the two installed Python interpreters. Never import code from a checkout.
"""
from pathlib import Path
import argparse, copy, hashlib, json, os, queue, subprocess, tempfile, threading

ROOT = Path(__file__).resolve().parent
def read(p):
    return json.loads((ROOT / p).read_bytes())
def wire(x):
    return (json.dumps(x, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False)+"\n").encode()
def digest(x):
    return hashlib.sha256(wire(x)).hexdigest()
def need(x,reason):
    if not x:
        raise AssertionError(str(reason)[:500])
def request(name):
    return read(name+".request.json")
SLOTS = {
  "contraction_to_couple_v1": [
    [
      "reduction",
      "source_reduction_v1",
      []
    ],
    [
      "couples",
      "contraction_to_couple_v1",
      [
        "reduction"
      ]
    ],
    [
      "target",
      "residual_target_compare_v1",
      [
        "reduction",
        "couples"
      ]
    ],
    [
      "premises",
      "boardman_premises_v1",
      [
        "couples",
        "target"
      ]
    ],
    [
      "root",
      "source_verdict_v1",
      [
        "reduction",
        "couples",
        "target",
        "premises"
      ]
    ]
  ],
  "projected_cokernel_v1": [
    [
      "projection",
      "polynomial_projection_v1",
      []
    ],
    [
      "cokernel",
      "repeated_cokernel_v1",
      [
        "projection"
      ]
    ],
    [
      "incomplete",
      "lifted_incompleteness_v1",
      [
        "projection",
        "cokernel"
      ]
    ],
    [
      "root",
      "projected_refutation_v1",
      [
        "projection",
        "cokernel",
        "incomplete"
      ]
    ]
  ]
}

def required_slots(q):
    return [dict(id=i,method=m,parents=p) for i,m,p in SLOTS[q["objective"]["required_rule"]]]
def verify(exp,q,out):
    need(out["request_sha256"]==digest(q), "request drift")
    need(out["objective_met"] is (exp["status"]=="certified"), "wrong objective")
    if exp["status"]=="unknown":
        need(out["status"]=="open" and not out.get("proof") and not out.get("verification")
             and exp["reason"] in out["missing"],"must explain open case")
        return
    need(out["status"]=="checked" and out["delivery"]["status"]=="inline", "need inline proof")
    v=out["verification"]
    need(v["status"]=="verified" and v["formal"] is True and v["assumptions"]==[],"formal scope")
    need(v["rule"]==q["objective"]["required_rule"] and v["scope"]==q["objective"]["scope"],"rule substitution")
    need(v["request_sha256"]==digest(q) and v["proof_sha256"]==digest(out["proof"]), "receipt binding")
    need(v["objective_met"] is out["objective_met"], "objective drift")
    c=v["conclusion"]
    for k,value in exp.items():
        if k!="id":
            need(k in c and wire(c[k])==wire(value),"expected "+k+"="+repr(value))
    problem=q["objects"][q["subject"]]
    need(c["source_sha256"]==digest(problem["source"]) and c["target"]==problem["target"], "subject or target")
    need(c["formal_scope"]==("source_strong" if out["objective_met"] else "source_refutation"), "weak theorem")
    proof=out["proof"]
    need(bool(proof["formal_receipt"]["declaration"]), "missing Lean declaration")
    pins={}
    for slot,node in zip(required_slots(q),proof["candidate"]["nodes"],strict=True):
        need((node["id"],node["method"])==(slot["id"],slot["method"]), "wrong slot")
        need(node["parents"]==[dict(id=p,role="inference",receipt_sha256=pins[p]) for p in slot["parents"]],"wrong edge")
        pins[slot["id"]]=digest(node)

class Server:
    def __init__(self,python,cwd,lean=None,native=None):
        env={k:v for k,v in os.environ.items() if not k.startswith("ENCABULATOR_")}
        if lean:
            env["ENCABULATOR_LEAN"]=str(lean)
        if native:
            env["ENCABULATOR_NATIVE"]=str(native)
        self.p=subprocess.Popen([python,"-IB","-m","encabulator_mcp","--profile","solver-composition"],
            env=env,cwd=cwd,stdin=subprocess.PIPE,stdout=subprocess.PIPE)
        self.lines=queue.Queue()
        self.n=0
        threading.Thread(target=self.pump,daemon=True).start()
    def pump(self):
        for line in self.p.stdout:
            self.lines.put(line)
        self.lines.put(None)
    def __enter__(self):
        try:
            self.rpc("initialize",dict(protocolVersion="2025-11-25",capabilities={},
                     clientInfo=dict(name="alpha11-probe",version="0.1")))
            self.rpc("notifications/initialized",{},True)
            tools={t["name"] for t in self.rpc("tools/list",{})["tools"]}
            need({"composition_plan","composition_solve","linked_review","engine_status"} <= tools,"wrong profile")
            return self
        except BaseException:
            self.__exit__()
            raise
    def __exit__(self,*args):
        self.p.stdin.close()
        try:
            self.p.wait(timeout=15)
        except subprocess.TimeoutExpired:
            self.p.kill()
            self.p.wait()
    def rpc(self,method,params,notify=False):
        self.n+=1
        msg=dict(jsonrpc="2.0",method=method,params=params)
        if not notify:
            msg["id"]=self.n
        self.p.stdin.write(wire(msg))
        self.p.stdin.flush()
        if not notify:
            line=self.lines.get(timeout=360)
            need(line is not None, "MCP process ended")
            result=json.loads(line)
            need(result.get("id")==self.n and "result" in result,result)
            return result["result"]
    def tool(self, tool, error=None, **args):
        reply=self.rpc("tools/call",dict(name=tool,arguments=args))
        result=reply["structuredContent"]
        need(reply.get("isError",False) is (error is not None), result)
        if error:
            need(result["code"]==error and result["mathematical_status"]=="undetermined",result)
        return result

    def call(self,q,proof=None,plan=False,error=None):
        args={"request":q}
        if proof is not None:
            args.update(action="check",proof=proof)
        tool="composition_plan" if plan else "composition_solve"
        packet=self.rpc("tools/call",dict(name=tool,arguments=args))
        value=packet["structuredContent"]
        need(packet.get("isError",False) is (error is not None), value)
        if error is not None:
            need(value["mathematical_status"]=="undetermined" and value["code"]==error,value)
        return value

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("producer","reviewer","lean","native"):
        parser.add_argument("--"+name,required=True,type=Path)
    parser.add_argument("--cases",nargs="+",help="subset by fixture ID")
    parser.add_argument("--out",type=Path,help="New directory for independent replay artifacts")
    a=parser.parse_args()
    if a.out:
        a.out.mkdir(parents=True,exist_ok=False)
    cases=read("expectations.json")
    cases.append(dict(id="IF2-P",status="obstructed",strong_convergence=False,reason="incomplete_target"))
    if a.cases:
        need(set(a.cases)<={c["id"] for c in cases},"bad case selector")
        cases=[c for c in cases if c["id"] in a.cases]
    # absolute() preserves venv symlinks.
    with tempfile.TemporaryDirectory() as cwd, Server(a.producer.absolute(),cwd,a.lean.absolute(),a.native.absolute()) as solve, \
         Server(a.reviewer.absolute(),cwd,a.lean.absolute()) as check:
        for server,producer in ((solve,True),(check,False)):
            info=server.tool("engine_status",guide="composition:contracted_convergence")
            need(info["formal"] and info["formal_translator"] and
                 info["request_actions"]=={"check":True,"solve":producer},info["request_actions"])
        check.call(request("F2"),plan=True,error="RUNTIME_UNAVAILABLE")
        with Server(a.reviewer.absolute(),cwd) as offline:
            info=offline.tool("engine_status",guide="composition:contracted_convergence")
            need(not any(info["request_actions"].values()),"no compiler")
            offline.call(request("F2"),{},error="RUNTIME_UNAVAILABLE")
        lp=json.loads((ROOT.parents[1]/"examples/linked/J07.json").read_bytes())
        feasible=check.tool("linked_review",**lp)
        need(feasible["conclusion"]["feasible"] and not feasible["conclusion"]["minimum_proved"],
             "LP point alone cannot establish this minimum")
        for exp in cases:
            name=exp["id"]
            q=request(name)
            plan=solve.call(q,plan=True)
            need(plan["request_sha256"]==digest(q) and "objective_met" not in plan,"wrong plan")
            need(plan["status"]=="planned","bad planning status")
            need(any(x["engine"]=="rust" and x["strategy"]==("projected_refutation" if name=="IF2-P" else "derived_source")
                     and x["rule"]==q["objective"]["required_rule"] and x["slots"]==required_slots(q)
                     for x in plan["alternatives"]), "missing graph")
            out=solve.call(q)
            verify(exp,q,out)
            saved=dict(request=q,plan=plan,result=out)
            if exp["status"]!="unknown":
                proof=out["proof"]
                need(wire(check.call(q,proof))==wire(out["verification"]),"independent replay drift")
                wrong=copy.deepcopy(proof)
                wrong["formal_receipt"]["declaration"]="RE2.Alpha11.Other"
                check.call(q,wrong,error="CERTIFICATE_REJECTED")
                audit=proof["formal_receipt"]
                need(audit["statement"] and audit["modules"] and audit["checked"]
                     and audit["candidate_sha256"]==digest(proof["candidate"]), "unsigned statement")
                altered=copy.deepcopy(proof)
                nodes=altered["candidate"]["nodes"]
                nodes[-1]["parents"][0]["role"]="hint"
                altered["formal_receipt"]["candidate_sha256"]=digest(altered["candidate"])
                check.call(q,altered,error="CERTIFICATE_REJECTED")
                if name=="F2":
                    question=read("J06-v2.question.json")
                    need(question["goals"]["source"]==q,"question drift")
                    stop=check.tool("linked_review",question=question,
                                    proof={"reduction":proof["candidate"]["nodes"][0]})
                    need(stop["status"]=="stopped" and len(stop["pending"])==4,stop)
                    linked=check.tool("linked_review",question=question,proof=proof,prefix=stop)
                    need(linked["verification"]==out["verification"],"different linked theorem")
                    reduced=solve.call(dict(q,limits=dict(q["limits"],max_attempts=1)))
                    need(reduced["status"]=="open" and reduced["missing"]==["max_attempts"],reduced)
                    resumed=solve.tool("composition_solve",request=q,action="resume",checkpoint=reduced["checkpoint"])
                    need(resumed["proof"]==proof,"restart drift")
                    solve.tool("composition_solve",error="CERTIFICATE_REJECTED",request=request("F3"),
                               action="resume",checkpoint=reduced["checkpoint"])
                    saved.update(prefix=stop,linked=linked,checkpoint=reduced["checkpoint"],resume=resumed)
                if name in ("F2","F3","P2","DS2","IF2-P"):
                    check.call(request({"F2":"F3","F3":"F2","P2":"DS2","DS2":"P2","IF2-P":"IF2"}[name]),proof,error="CERTIFICATE_REJECTED")
            if a.out:
                (a.out/(name+".json")).write_bytes(wire(saved))
            print(name,exp["status"],"OK",flush=True)

if __name__=="__main__":
    main()
