"""Replay the full all-level conclusion and reject cyclic dependencies."""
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
count = 0

for name in ("variable_lag","countable_sweep","product_difference"):
    q = c["read"](HERE.parents[1]/f"examples/composition/{name}.json")
    tower = name == "product_difference"
    scalar = "transition" if tower else "diagonal"
    s = q["objects"]["problem"]
    for a in (-7,-2,-1,0,1,2,11):
        s[scalar] = str(a)
        if not tower:
            s["divisor"] = abs(a)+2
        expected = abs(a)==1 or (tower and a==0)
        out = c["solve"](q,call,lean=lean)
        assert out["status"]=="checked" and out["objective_met"] is expected,out.get("missing")
        proof = out["proof"]
        receipt = v.check(q,proof,lean=lean)
        assert receipt==out["verification"] and receipt["formal"]
        changed = deepcopy(q)
        changed["objects"]["problem"][scalar] = str(a+1)
        reject(lambda:v.check(changed,proof,lean=lean))
        count += 1
        print(name,a,expected,flush=True)
    if not tower:
        s["divisor"]=1
        reject(lambda:v.validate(q))
        reject(lambda:call("composition","plan",q))

assert count==21
# Nonperiodic changes, before and after the first 64 observations.
for start,m in [(0,2),(5,-7),(64,3),(65536,0)]:
    q=c["read"](HERE.parents[1]/"examples/composition/product_difference.json")
    s=q["objects"]["problem"]
    s["transition"]=dict(law="square_reset",between=str(m),start=start)
    out=c["solve"](q,call,lean=lean)
    assert out["status"]=="checked" and out["objective_met"]
    assert v.check(q,out["proof"],lean=lean)==out["verification"]
    s["transition"]["start"]=start+1
    reject(lambda:v.check(q,out["proof"],lean=lean))
    s["transition"]["law"]="observed_prefix"
    reject(lambda:v.validate(q))
    reject(lambda:call("composition","plan",q))
for name in ("variable_lag","countable_sweep"):
    for n in (1,64,128):
        q=c["read"](HERE.parents[1]/f"examples/composition/{name}.json")
        s=q["objects"]["problem"]
        s.update(head=[str(i%3-1) for i in range(n)],square_sign=name=="variable_lag")
        out=c["solve"](q,call,lean=lean)
        assert out["status"]=="checked" and out["objective_met"]
        assert v.check(q,out["proof"],lean=lean)==out["verification"]
        s["head"].append("5")
        reject(lambda:v.check(q,out["proof"],lean=lean))
print("four square-reset towers and six exceptional heads passed")

# A changing rank and a cyclic presentation are part of the mathematical source.
# The same integer scalar over free streams has different quotient obligations.
for diagonal in ("0", "1"):
    q=c["read"](HERE.parents[1]/"examples/composition/variable_lag.json")
    s=dict(kind="variable_lag",ring="Z",model="growing_cyclic_v1",rank="n+1",
           relation="2",assembly="product",diagonal=diagonal)
    q["objects"][q["subject"]]=s
    result=c["solve"](q,call,lean=lean)
    assert result["status"]=="checked" and result["objective_met"] is (diagonal=="1")
    proof=result["proof"]
    assert v.check(q,proof,lean=lean)==result["verification"]
    assert "TorsionLag" in proof["formal_receipt"]["modules"]
    assert len(proof["candidate"]["nodes"][0]["evidence"]["matrix"][0])==2
    for field,value in (("assembly","direct_sum"),("ring","Q"),("relation","3"),("rank","n"),
                        ("model","foreign"),("diagonal",False),("head",[])):
        bad=deepcopy(q)
        bad["objects"][q["subject"]][field]=value
        reject(lambda:call("composition","plan",bad))
        reject(lambda:v.validate(bad))
    changed=deepcopy(proof)
    changed["formal_receipt"]["modules"]["TorsionLag"]="0"*64
    reject(lambda:v.check(q,changed,lean=lean))
    print("growing cyclic",diagonal,result["verification"]["conclusion"]["consequence"],flush=True)
