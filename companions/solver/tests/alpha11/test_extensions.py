"""Closed arithmetic and the all-arity specialization have different scopes."""
from copy import deepcopy
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
helpers = runpy.run_path(str(HERE/"test_sources.py"))
c, reject = helpers["c"], helpers["reject"]
call = c["backend"](Path(sys.argv[1]).resolve())
lean = sys.argv[2]
v = c["v"]


def case(name):
    return c["read"](HERE.parents[1]/f"examples/composition/{name}.json")


def verify(q, expected):
    out=c["solve"](q,call,lean=lean)
    assert out["status"]=="checked" and out["objective_met"] is expected,out.get("missing")
    proof=out["proof"]
    got=v.check(q,proof,lean=lean)
    assert got==out["verification"] and got["formal"]
    bad=deepcopy(proof)
    bad["formal_receipt"]["statement"]="True"
    reject(lambda:v.check(q,bad,lean=lean))
    print(q["objects"]["problem"], expected,flush=True)
    return got["conclusion"]


q=case("finite_field_prediction")
s=q["objects"]["problem"]
for p,e,n,k in [(3,1,3,8),(2,3,1,7),(7,1,6,1),(3,2,5,728)]:
    s.update(prime=p,exponent=e,degree=n,order=str(k))
    claim=verify(q,True)
    assert not claim["comparison_proved"] and claim["predicted_order"]==str(k)
    s["order"]=str(k+1)
    verify(q,False)
s["comparison"]="unconditional"
out=c["solve"](q,call,lean=lean)
assert out["status"]=="open" and not out.get("proof"),out
s["prime"]=9
reject(lambda:v.validate(q))
reject(lambda:call("composition","plan",q))

q=case("strict_augmentation")
s=q["objects"]["problem"]
for ring,a,w in [("Q",2,0),("Q",-3,-2),("F2",0,0),("F2",1,-1)]:
    s.update(scalars=ring,weight=w,products=[str(a**k) for k in range(1,5)])
    verify(q,True)
    s["products"][-1]=str(int(not a))
    verify(q,False)
s["weight"]=1
reject(lambda:v.validate(q))
reject(lambda:call("composition","plan",q))
