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


def questions():
    yield from finite()
    for k in (0,1,3,6):
        q=question("CM3")
        bands=[[["1","1"],["1","1"]],[["-1","0"],["-1","0"]]]+[
            [["0","0"],["0","0"]] for _ in range(max(k,3)-1)]
        bands[k][1][1]=str(3+int(bands[k][1][1]))
        q["objects"]["problem"]["source"]["bands"]=bands
        yield q,True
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
    assert count==19


if __name__=="__main__":
    qualify(Path(sys.argv[1]).resolve(),sys.argv[2])
