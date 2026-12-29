"""Cross the Shtuka kit with physical bases from RE2's joint_terminal_flags fixture."""
import argparse
from collections import Counter
import itertools
from fractions import Fraction as Q
import json
from pathlib import Path
import subprocess
import sys

p=argparse.ArgumentParser(description=__doc__)
p.add_argument("--re2",type=Path,required=True)
root=p.parse_args().re2.resolve()
kit=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(root),str(kit)]
from verification import check_solver_elliptic as E, check_solver as S
from model import read,need,linear
from solve import solve
from review import check
from bridge import Audit
sys.path.insert(0,str(root/"companions/solver/tests"))
from test_flag_ranks import flag_example

def projector():
    ref=subprocess.check_output([sys.executable,"-IBS",str(root/"verification/kernel_projection_reference.py")])
    need(b"PASS" in ref,"RE2 projection control")
    goal=read(kit/"examples/cancellation.json")
    f,_,cols,_,_=linear(goal)
    # Restrict to source degree zero. Rows are target levels 1,3.
    d=[cols[0][2],cols[1][2]]
    high=[cols[0][3],cols[1][3]]
    b=[Q(0),Q(1)]
    matrix=[[Q(1),Q(0)],[-Q(1),Q(0)]]
    def valid(P):
        return all(sum(d[i]*P[i][j] for i in range(2))==0 for j in range(2)) and all(
            P[i][j]+b[i]*d[j]==int(i==j) for i in range(2) for j in range(2))
    need(valid(matrix) and not valid([[0,0],[0,0]]) and not valid([[1,0],[0,1]]),"projector")
    score=sum(high[i]*matrix[i][0] for i in range(2))
    facts=check(goal,solve(goal))
    need(score==-1 and f[-1]-f[0]==3 and facts["pages"][3]==[3,2,1],"residual")
    return dict(reference_passed=True,low_row=list(map(str,d)),image_x0=["1","-1"],
                residual_at_y3=str(score),delayed_rank=1,negative_controls=2)

def stems(source):
    # Observe the four-vectors at the full determinant test. The original reviewer
    # computes all signed terms. Restore the function immediately after each fixture.
    saved=E.det
    frames=[]
    def record(rows,cols):
        if len(rows)==4 and tuple(cols)==(0,1,2,3):
            frames.append(tuple(tuple(map(int,v)) for v in rows))
        return saved(rows,cols)
    E.det=record
    try:
        signed=E.flags(source)
    finally:
        E.det=saved
    need(len(frames)==150 and len(signed)==3600,"elliptic frame count")
    result={}
    keys=iter(signed)
    for frame in frames:
        spans={}
        for perm in itertools.permutations(range(4)):
            key=next(keys)
            labels=[]
            for j in (1,2,3):
                subset=tuple(sorted(perm[:j]))
                if subset not in spans:
                    vectors=[frame[i] for i in subset]
                    spans[subset]=E.primitive([saved(vectors,indices) for indices in itertools.combinations(range(4),j)])
                labels.append(spans[subset])
            need(tuple(labels)==key[1],"flag key mismatch")
            result[key]=dict(basis=[list(map(str,frame[i])) for i in perm],levels=[3,2,1,0])
    return signed,result

def compare(audit,states):
    goal=dict(kind="bands",n=4,cuts=[str(i+1) for i in range(len(states)+1)],states=states)
    result=audit.verify(goal,solve(goal))
    legs={int(r["at"]): r for r in result["legs"]}
    for index,(left,right) in enumerate(zip(states,states[1:]),start=2):
        question=dict(format="encabulator/solver-goal-v1",kind="flag.joint",method="flag_joint",
                      ring="Q",n=4,left=left,right=right)
        claim,_=S.check(question,flag_example(question))
        need(claim["pos"]==legs.get(index,{"pos":[0]*4})["pos"],"flag route drift")
    return result

def main():
    g=read(root/"companions/solver/examples/elliptic/joint_terminal_flags.json")
    cols,maps=zip(*(stems(raw) for raw in g["sources"]))
    freq=Counter(key for col in cols for key in col)
    shared=[k for k,m in freq.items() if m==3]
    need(Counter(freq.values())=={1:9000,3:600},"unexpected support")
    audit=Audit(root)
    for key in shared:
        # Same actual flag in all sources. No internal jump may remain.
        result=compare(audit,[m[key] for m in maps])
        need([v["at"] for v in result["legs"]]==["1","4"],"shared row drift")
    repeated=0
    for m in maps:
        items=list(m.items())
        for j in range(0,len(items),24):
            (k,a),(l,b)=items[j:j+2]
            need(k!=l,"expected distinct flags")
            leg=compare(audit,[a,b])["legs"][1]
            need(leg["at"]=="2" and leg["pos"]==[-1,0,0,1],"adjacent transposition")
            repeated+=1
    # The unmodified outer checker separately re-derives all rows, signs and weights.
    vector=[[i,str(v)] for i,v in enumerate(g["weights"]) if v]
    fact,proof=E.replay(g,dict(initial=dict(member=True,vector=vector)))
    result=dict(scope="finite_dictionary",route=g["method"],proof=proof,conclusion=dict(type=g["kind"],**fact))
    ev=dict(format="encabulator/solver-evidence-v1",goal_sha256=S.digest(g),result=result)
    need(S.check(g,ev)[0]["member"] and proof["initial"]["rows"]==len(freq),"outer authority")
    return dict(sources=len(cols),frames=150*len(cols),signed_terms=sum(map(len,cols)),distinct_labels=len(freq),
                shared_triples=len(shared),different_pairs_with_same_shift=repeated,
                rank_certificates=audit.summary()["rank_certificates"],outer_member=True,projection=projector())

print(json.dumps(main(),indent=2))
