"""Replay each supported finite K-calculation and reject changed comparisons."""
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
q=c["read"](HERE.parents[1]/"examples/composition/k_calculation.json")


def check(category,comparison,method,**fields):
    s=q["objects"]["problem"]
    g=c["read"](HERE.parents[1]/f"examples/homological/{method}.json")
    if fields.get("degree")==0:
        del g["matrix"]
    s.update(category=category,comparison=comparison,goal=dict(g,**fields))
    out=c["solve"](q,call,lean=lean)
    assert out["status"]=="checked" and out["objective_met"],out.get("missing")
    proof=out["proof"]
    got=v.check(q,proof,lean=lean)
    assert got==out["verification"] and got["formal"]
    assert got["conclusion"]["higher_comparison"] is False
    bad=deepcopy(q)
    bad["objects"]["problem"]["comparison"]="adams_eigenspace"
    reject(lambda:v.check(bad,proof,lean=lean))
    reject(lambda:call("composition","plan",bad))
    wrong=deepcopy(proof)
    wrong["candidate"]["nodes"][-1]["evidence"]["higher_comparison"]=True
    reject(lambda:v.check(q,wrong,lean=lean))
    print(comparison,got["conclusion"]["calculation"],flush=True)


check("split_Q","elementary_reduction","field_classes")
check("split_Q","elementary_reduction","field_classes",matrix=[["1/2","3"],["7","11"]])
check("split_Q","dimension","field_classes",degree=0,shape=[1,2,1],inclusion=[["1","1"]],projection=[["1"],["-1"]])
check("abelian_presentation","smith_coordinates","grothendieck_smith")
check("milnor_Q","relation_or_residue","symbol_derivation")
check("milnor_Q","relation_or_residue","symbol_derivation",symbols=[[1,"2","5"]],steps=[])
check("milnor_Q","relation_or_residue","symbol_derivation",
      symbols=[[1,"6","2"],[-1,"2","2"],[-1,"3","2"]],steps=[["left",1,"2","3","2"]])
check("split_Q","flag_only","higher_interface")
