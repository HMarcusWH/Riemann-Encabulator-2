"""New acceptance vectors for the unchanged kit. Independent source validation at the jet boundary."""
import argparse
from copy import deepcopy
from fractions import Fraction as Q
import json
from pathlib import Path
import sys

p = argparse.ArgumentParser(description=__doc__)
p.add_argument("--kit", required=True, type=Path)
sys.path.insert(0, str(p.parse_args().kit.resolve()))
from model import bind, fields, integer, columns, levels, rational, need, read
from jets import verify_lift, compile_jets
from review import check, rank
from solve import solve


def profile(g):
    return check(g, solve(g))


def rejects(fn,*args):
    try:
        fn(*args)
    except ValueError:
        return 1
    raise ValueError("control accepted")


def jet_boundary(source, expected_digest, bands):
    fields(source, "order dimension nodes")
    n=integer(source["dimension"],1,12)
    e=integer(source["order"],1,12//n)
    nodes=source["nodes"]
    need(type(nodes) is list and 1<=len(nodes)<=12,"node count")
    for node in nodes:
        fields(node,"at basis levels")
        if node["at"]!="infinity":
            rational(node["at"])
        need(rank(columns(node["basis"],n,n),n)==n,"singular")
        need(max(levels(node["levels"],n,0))+e-1<=16,"grade overflow")
    need(bind(source)==expected_digest,"unexpected raw goal")
    verify_lift(source,bands)


def move(g,c,b):
    # This constructor expects only essential cuts. Reviewer checks the actual legs separately.
    a=profile(g)
    leg=[Q(t["at"]) for t in a["legs"]]
    need(leg==list(map(Q,g["cuts"])) and c in leg and b>0,"invalid source or target")
    need(all(x<c and x<b or x>c and x>b or x==c for x in leg),"crossed another leg")
    j=leg.index(c)
    candidate=deepcopy(g)
    candidate["cuts"][j]=str(b)
    result=profile(candidate)
    delta=a["legs"][j]["degree"]
    need(Q(result["exp_rk"])==Q(a["exp_rk"])*(b/c)**(-delta),"rank law")
    need(Q(result["wt"])==Q(a["wt"])-(b-c)*delta,"weight law")
    need([v["joint"] for v in a["legs"]]==[v["joint"] for v in result["legs"]],"type changed")
    # Verify both endpoints and one point per open interval on the common refinement.
    def at(goal,u):
        k=sum(Q(x)<u for x in goal["cuts"])
        return goal["states"][k-1] if 0<k<len(goal["cuts"]) else None
    cuts=sorted(set(leg+[b]))
    for u in cuts+[cuts[0]/2,cuts[-1]+1]+[(x+y)/2 for x,y in zip(cuts,cuts[1:])]:
        wanted=at(g,c) if c<u<=b else at(g,(c+leg[j+1])/2 if j+1<len(leg) else c+1) if b<u<=c else at(g,u)
        need(at(candidate,u)==wanted,"endpoint mismatch")
    return candidate,result


g=dict(kind="bands",n=2,cuts=["1","2","4"],states=[
    dict(levels=v,basis=[["1","0"],["0","1"]]) for v in [[2,0],[0,1]]])
a=profile(g)
new,b=move(g,Q(2),Q(3))
need((a["exp_rk"],a["wt"],a["epsilon"])==("8","4","1"),"base")
need([l["pos"] for l in a["legs"]]==[[0,2],[-2,1],[-1,0]],"types")
need((b["exp_rk"],b["wt"],b["epsilon"])==("12","5","1/3"),"moved")
need(move(new,Q(3),Q(2))[0]==g and move(g,Q(2),Q(2))[0]==g,"inverse or identity")
move(g,Q(1),Q(1,2))
move(g,Q(4),Q(5))
negative=sum(rejects(move,g,Q(i),Q(j)) for i,j in [(2,0),(2,1),(2,4),(2,5),(3,3)])
dilated=deepcopy(new)
dilated["cuts"]=[str(Q(c)*Q(3,2)) for c in new["cuts"]]
z=profile(dilated)
need(z["exp_rk"]==b["exp_rk"] and Q(z["wt"])==Q(15,2),"dilation")
raw=dict(order=1,dimension=1,nodes=[dict(at="0",basis=[["1"]],levels=[1])])
lift=compile_jets(raw)
jet_boundary(raw,bind(raw),lift)
controls=0
for key,val in [("order",True),("dimension",True),("extra",1),("nodes",[])]:
    bad=dict(raw,**{key:val})
    controls+=rejects(jet_boundary,bad,bind(bad),lift)
for key,val in [("levels",[True]),("levels",[1.0]),("levels",[1,0]),("extra",1),("at","00")]:
    bad=deepcopy(raw)
    bad["nodes"][0][key]=val
    controls+=rejects(jet_boundary,bad,bind(bad),lift)
other=deepcopy(raw)
other["nodes"][0]["at"]="infinity"
need(compile_jets(other)==lift,"source collision fixture")
controls+=rejects(jet_boundary,other,bind(raw),lift)
print(json.dumps(dict(original=a,moved=b,scaled_weight=z["wt"],invalid_moves_rejected=negative,
                      strict_boundary_controls_rejected=controls),indent=2))
