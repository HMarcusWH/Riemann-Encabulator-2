"""Exhaust both authorized routes, rule subsets, order hints and tiny budgets."""
from copy import deepcopy
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
c = runpy.run_path(str(HERE/"test_sources.py"))
q, other = (c["question"](name) for name in ("IF2","IF2-P"))
call = c["c"]["backend"](Path(sys.argv[1]).resolve())
v = c["v"]
assert q["objects"] == other["objects"]
auth = [r["policy"]["allowed_operations"] for r in (q,other)]
q["objective"]["required_rule"] = None
q["objective"]["formal"] = False
pruned = shared = checked = 0

for mask in range(1,4):
    q["policy"]["allowed_operations"] = sum((a for i,a in enumerate(auth) if mask & (1<<i)), [])
    for hint in ([],["derived_source"],["projected_refutation"]):
        q["policy"]["preferred_strategies"] = hint
        for n in range(1,8):
            q["limits"]["max_attempts"] = n
            got = call("composition","solve",q)
            feasible = bool(mask & 2) and n >= 4
            assert (got["status"]=="constructed")==feasible,(mask,hint,n,got["trace"])
            assert got["work"]["attempts"]<=n
            if feasible:
                assert got["candidate"]["strategy"]=="projected_refutation"
                assert got["work"]["attempts"] == 4
                if any(step["event"]=="shared" for step in got["trace"]):
                    shared+=1
                    assert got["trace"][0]["missing"]==["infinite_inverse"]
                checked+=1
            else:
                pruned+=1
assert shared>0
print("checked", checked, "shared", shared, "open", pruned)

# Rechecking the chosen minor must not invoke automatic pivot discovery.
automatic=c["question"]("CA5")
got=call("composition","solve",automatic)
cert=got["candidate"]["nodes"][0]["evidence"]
ic=v.load("check_ic")
ic.automatic_pivot=lambda *a: (_ for _ in ()).throw(AssertionError("unexpected search"))
source=automatic["objects"]["problem"]["source"]
ic.check(source,cert,chosen=True)
for selection in [[-1,0],[0,True],[0,99],dict(rows=[0,0],columns=[0,1]),None]:
    wrong=deepcopy(cert)
    wrong["witness"]["selected"]=selection
    c["reject"](lambda:ic.check(source,wrong,chosen=True))
print("chosen pivot replay OK")
