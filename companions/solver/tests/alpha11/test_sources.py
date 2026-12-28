"""Cross the assembly, target, delay and degree boundaries on the original input."""
from copy import deepcopy
from pathlib import Path
import runpy
import sys

HERE=Path(__file__).resolve().parent
c=runpy.run_path(str(HERE.parents[2]/"discovery/composition.py"))
v=c["v"]


def question(name):
    return c["read"](HERE/(name+".request.json"))


def finite():
    for source,acyclic in (
        ({}, False),
        (dict(weights=[[-3,-3],[-3,1,1]],differentials=[[["1","0"],["0","3"],["0","0"]]],rhs=["0","1","0"]),False),
        (dict(weights=[[-5],[-5,0,0],[0,1],[1]],differentials=[[["1"],["0"],["0"]],
              [["0","1","0"],["0","0","0"]],[["0","2"]]],degree=1,pivot=dict(rows=[0],columns=[1]),rhs=["1","0"]),False),
        (dict(weights=[[0],[0]],differentials=[[["1"]]],rhs=["1"]),True),
        (dict(weights=[[],[-1],[-1,0],[]],differentials=[[[]],[["1"],["1"]],[]],degree=1,rhs=["1","0"]),False),
        (dict(weights=[[],[]],differentials=[[]],rhs=[],pivot=None),True)):
        q=question("F2")
        s=q["objects"]["problem"]
        s["source"].update(source)
        yield deepcopy(q),True
        s["target"]="limit"
        yield q,acyclic


def matrix_cases():
    for assembly,m in (("product",[[2,4],[1,2]]),("completion",[[4,6,2],[2,3,1]]),
                       ("product",[[2],[3]]),("product",[[2,3]]),
                       ("completion",[[0,0],[0,0]])):
        q=question("P2")
        w,h=len(m[0]),len(m)
        a=[["1"]+["2"]*w]+[["0"]*(1+w) for _ in m]
        b=[["-1"]+["0"]*w]+[["0"]+list(map(str,r)) for r in m]
        q["objects"]["problem"]["source"].update(assembly=assembly,cells=[[1,w,h]],bands=[a,b])
        yield q, True


def questions():
    yield from matrix_cases()
    yield from finite()
    for k in (0,1,3,6):
        q=question("CM3")
        bands=[[["1","1"],["1","1"]],[["-1","0"],["-1","0"]]]+[
            [["0","0"],["0","0"]] for _ in range(max(k,3)-1)]
        bands[k][1][1]=str(3+int(bands[k][1][1]))
        q["objects"]["problem"]["source"]["bands"]=bands
        yield q,True
    for n,assembly in enumerate(("product","completion")):
        for i,k,a in ((0,0,1),(1,0,-1),(2,0,3),(3,2,1),(4,1,-2)):
            q=question("CA5")
            model=q["objects"]["problem"]
            model["target"]="limit"
            bands=[[["0","0"],["0","0"]] for _ in range(k+1)]
            bands[0][1][1]="1"
            bands[k][0][0]=str(a)
            model["source"].update(assembly=assembly,bands=bands)
            yield q,i<2
    for name in ("CB2","CP2"):
        q=question(name)
        q["objects"]["problem"]["target"]="limit"
        yield q,False
    for assembly in ("completion","direct_sum","product"):
        q=question("PIECE")
        q["objects"][q["subject"]]["index"]["assembly"]=assembly
        yield q,True


def reject(f):
    try:
        f()
    except (ValueError,RuntimeError,KeyError,TypeError):
        return
    raise AssertionError("invalid instance accepted")


def qualify(solver,lean):
    backend=c["backend"](solver)
    count=0
    for q,positive in questions():
        out=c["solve"](q,backend,lean=lean)
        assert out["status"]=="checked" and out["objective_met"] is positive,out["missing"]
        proof=out["proof"]
        got=v.check(q,proof,lean=lean)
        assert got["formal"] and got==out["verification"]
        changed=deepcopy(q)
        s=changed["objects"][q["subject"]]
        if "target" in s:
            s["target"]="limit" if s["target"]=="colimit" else "colimit"
        else:
            assert got["conclusion"]["reduced"]["index"]["positive"][-1]==[[0],[1]]
            s["index"]["positive"][2][1][1]=-1
            reject(lambda:v.validate(changed))
            reject(lambda:backend("composition","plan",changed))
        reject(lambda:v.check(changed,proof,lean=lean))
        count+=1
        print(count,q["subject"],positive,flush=True)
    assert count==36


if __name__=="__main__":
    qualify(Path(sys.argv[1]).resolve(),sys.argv[2])
