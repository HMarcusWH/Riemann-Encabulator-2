"""The earlier Lean family is imported through a fixed, versioned adapter."""
from copy import deepcopy
from pathlib import Path
import runpy
import sys

HERE=Path(__file__).resolve().parent
helpers=runpy.run_path(str(HERE/"test_sources.py"))
c, reject=helpers["c"],helpers["reject"]
call=c["backend"](Path(sys.argv[1]).resolve())
lean=sys.argv[2]
v=c["v"]
q=c["read"](HERE.parents[1]/"examples/composition/graded_adapter.json")
for law in [dict(law="exponential",base=2),dict(law="exponential",base=7),dict(law="diagonal")]:
    s=q["objects"]["problem"]
    s["radius"]=law
    r=c["solve"](q,call,lean=lean)
    assert r["status"]=="checked" and r["objective_met"],r.get("missing")
    proof=r["proof"]
    got=v.check(q,proof,lean=lean)
    assert got==r["verification"] and got["formal"]
    assert got["conclusion"]["W_zero"] is (False if law["law"]=="diagonal" else None)
    for k,data in (("adapter","unknown"),("target",None),("target","colimit"),("coefficients","Q"),
                   ("radius",{"prefix":[0]*64}),("declaration","RE2.Boardman.External.strong")):
        bad=deepcopy(q)
        bad["objects"]["problem"][k]=data
        reject(lambda:v.check(bad,proof,lean=lean))
        reject(lambda:call("composition","plan",bad))
    wrong=deepcopy(proof)
    wrong["candidate"]["nodes"][0]["evidence"]["source_pin"]="0"*64
    reject(lambda:v.check(q,wrong,lean=lean))
    print(law,got["conclusion"],flush=True)
