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
