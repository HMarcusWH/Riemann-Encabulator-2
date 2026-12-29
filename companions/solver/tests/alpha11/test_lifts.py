"""Run with SOLVER LEAN. Both failed and successful decisions must survive replay."""
from copy import deepcopy
from pathlib import Path
import runpy
import sys
import tempfile

common=runpy.run_path(str(Path(__file__).resolve().parents[1]/"test_composition.py"))
c,base,invoke,put,rejects=(common[k] for k in ("c","BASE","invoke","put","rejects"))


def ask(q,expected):
    with tempfile.TemporaryDirectory() as name:
        dest=Path(name)/"case"
        path=put(Path(name)/"request.json",q)
        args=["--request",path,"--lean",sys.argv[2]]
        receipt=invoke("solve",*args,"--solver",sys.argv[1],"--out",dest)
        assert receipt["formal"] and receipt["objective_met"] is expected,receipt
        proof=c.read(dest/"proof.json")
        assert invoke("check",*args,"--proof",dest/"proof.json")==receipt
        bad=deepcopy(proof)
        bad["candidate"]["nodes"][0]["evidence"]["rhs"][0]="10"
        rejects(lambda: c.v.check(q,bad,lean=sys.argv[2]))
        bad=deepcopy(proof)
        bad["formal_receipt"]["statement"]="True"
        rejects(lambda: c.v.check(q,bad,lean=sys.argv[2]))
        return receipt["conclusion"]["decision"]


def tensor():
    q=c.read(base/"composition/joint_tensor_lift.json")
    s=q["objects"]["problem"]
    assert ask(q,True)["numerators"]==["3"]
    a,b=s["panels"]
    b["rhs"]="0"
    ask(q,False)
    for p in (a,b):
        s["panels"]=[p]
        ask(q,True)
    s["panels"]=[a]
    a["rhs"]="1"
    assert ask(q,False)["separator"]["modulus"]=="2"
    s["ring"]="Q"
    assert ask(q,True)["denominator"]=="2"
    s.update(ring="Z",factors=dict(left=["2"],right=["3"]))
    a["rhs"]="12"
    ask(q,True)
    a["rhs"]="6"
    ask(q,False)
    s["factors"]=None
    s["right"][0]["order"]="2"
    a.update(modulus="2",rhs="1")
    ask(q,False)
    a["coefficients"]=["1"]
    ask(q,True)
    a["modulus"]="3"
    rejects(c.v.validate,q)
    s["right"][0]["order"]="0"
    s["left"][0]["order"]="2"
    rejects(c.v.validate,q)
    print("Signed tensor, joint contradiction, Q denominator, supplied factors and both relations passed")


def towers():
    q=c.read(base/"composition/tower_section.json")
    s=q["objects"]["problem"]
    d=ask(q,True)
    assert d["numerators"][-3]=="-1"
    s["section_degree"]=0
    ask(q,False)
    s.update(groups=[["2"]],maps=[[[["3"]]]])
    ask(q,True)
    s["maps"]=[[[["2"]]]]
    ask(q,False)
    s["groups"]=[["0"]]
    ask(q,False)
    s.update(groups=[["0"],["2"]],maps=[[[["1"]]],[[["1"]]]])
    rejects(c.v.validate,q)
    print("Rectangular head, nonperiodic shear tail, cyclic section and descent passed")


def classes():
    q=c.read(base/"composition/k0_comparison.json")
    s=q["objects"]["problem"]
    ask(q,True)
    s["objects"].append(dict(id="M",dimension=1))
    s.update(left=["1","0","0"],right=["0","0","1"])
    ask(q,False)
    s["comparison"]="dimension"
    ask(q,True)
    s["objects"][1]["dimension"]=3
    rejects(c.v.validate,q)
    print("Split classes, comparison change and invalid triple passed")


if __name__=="__main__":
    tensor()
    towers()
    classes()
