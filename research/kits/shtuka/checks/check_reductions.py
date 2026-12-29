"""Exercise ordinary RE2 reduce and relation.batch on the prior flag and weighted-jet fixtures."""
import argparse
from collections import Counter
from copy import deepcopy
from fractions import Fraction as Q
from functools import lru_cache
import itertools
import json
from pathlib import Path
import sys

cli=argparse.ArgumentParser(description=__doc__)
cli.add_argument("--re2",type=Path,required=True)
root=cli.parse_args().re2.resolve()
here=Path(__file__).resolve().parent
kit=here.parent
sys.path[:0]=[str(root),str(here),str(kit)]
from verification import check_linear as L, check_solver as S
from verification import check_solver_homological as H
from model import read,need,eye,bands
from solve import solve,inverse,null
from review import check
from jets import compile_jets,verify_lift
from check_rees import flags,rref,annihilator,embed

def sparse(A,m):
    return dict(format=L.MATRIX_FORMAT,rows=m,columns=len(A),
                entries=sorted([i,j,str(x)] for j,col in enumerate(A)
                               for i,x in enumerate(col) if x))

def rejected(fun,*args):
    try:
        fun(*args)
    except ValueError:
        return 1
    raise RuntimeError("mutation accepted")

def reduce(S,T,n):
    # Propose witnesses via dense rational solves. The independent sparse
    # reviewer has to accept the full matrix identities over Q.
    S,T=([[Q(x) for x in v] for v in group] for group in (S,T))
    need(all(len(v)==n for v in S+T),"input rows")
    rel=len(S)
    indices=[j-rel for j in H.reduced(S+T)[1] if j>=rel]
    U=[T[j] for j in indices]
    g=len(U)
    B=S+U
    coords=[H.lift(B,v) for v in T]
    X=[a[:rel] for a in coords]
    C=[a[rel:] for a in coords]
    Y=[H.lift([list(a) for a in zip(*B)],H.unit(len(B),rel+i)) for i in range(g)]
    dual=[[y[i] for y in Y] for i in range(n)]
    s,t=sparse(S,n),sparse(T,n)
    body=dict(I=indices,X=sparse(X,rel),C=sparse(C,g),Y=sparse(dual,g))
    cert=dict(format=L.CERTIFICATE_FORMAT,kind="reduce",S_sha256=L.Matrix(s).digest(),
              T_sha256=L.Matrix(t).digest(),certificate=body)
    out=L.check(cert,s,t)
    need(out["residual_dimension"]==g and g==H.rank(S+T)-H.rank(S),"quotient dimension")
    return out,cert,s,t

def intervals(g):
    n,c,states=bands(g)
    annih=[[row for level,row in zip(levels,inverse(frame)) if level==0] for levels,frame in states]
    cells={}
    selected=[]
    for length in range(len(c)-1,0,-1):
        for l in range(1,len(c)-length+1):
            r=l+length-1
            X=null([v for part in annih[l:r+1] for v in part],n)
            cells[l,r]=X
            old=cells.get((l-1,r),[])+cells.get((l,r+1),[])
            out,*_=reduce(old,X,n)
            for i in out["representatives"]:
                selected.append([str(c[l-1]),str(c[r]),list(map(str,X[i]))])
    proof=solve(g)
    proof["result"]["bars"]=selected
    check(g,proof)
    return dict(intervals=len(cells),bars=[v[:2] for v in selected])

def rees():
    n,h=2,3
    forms=list(flags(h))
    lattices=[]
    closures=0
    for f in forms:
        layers=[annihilator([v for v,w in zip(f["basis"],f["levels"]) if w>j],n)
                for j in range(h)]
        lattices.append(layers)
        cols=[embed(v,j,h,n) for j,layer in enumerate(layers) for v in layer]
        for images in [[(Q(),)*n+v[:-n] for v in cols],
                       [tuple(x*2**(i//n) for i,x in enumerate(v)) for v in cols]]:
            need(reduce(cols,images,n*h)[0]["residual_dimension"]==0,"closure")
            closures+=1
    unit=tuple(map(tuple,eye(n)))
    def layer(k,r):
        return () if r<0 else unit if r>=h else lattices[k][r]
    @lru_cache(None)
    def residual(a,b):
        return reduce(a,b,n)[0]["residual_dimension"]
    total=0
    for i,j in itertools.product(range(len(forms)),repeat=2):
        goal=dict(kind="bands",n=n,cuts=["1","2","3"],states=[forms[i],forms[j]])
        answer=check(goal,solve(goal))
        exp=next((x["pos"] for x in answer["legs"] if x["at"]=="2"),[0]*n)
        for s in range(-h-1,h+2):
            length=sum(residual(layer(i,r-s),layer(j,r)) for r in range(max(0,h+s)))
            need(length==sum(max(0,s-a) for a in exp),"length")
            total+=1
    # A subspace stable by multiplication but not by substitution.
    a=embed([1,0],0,h,n)
    b=embed([0,1],2,h,n)
    mixed=[tuple(x+y for x,y in zip(a,b)),embed([1,0],1,h,n),embed([1,0],2,h,n)]
    sigma=[tuple(x*2**(i//n) for i,x in enumerate(v)) for v in mixed]
    out,cert,Sdoc,Tdoc=reduce(mixed,sigma,n*h)
    need(out["residual_dimension"]==1,"failed closure")
    bad=deepcopy(cert)
    bad["certificate"]["Y"]["entries"]=[]
    controls=rejected(L.check,bad,Sdoc,Tdoc)
    controls+=rejected(L.check,cert,Tdoc,Sdoc)
    return dict(ordered_pairs=len(forms)**2,lengths=total,layer_queries=residual.cache_info().misses,
                closure_checks=closures,failed_stability_residual=1,rejected_controls=controls)

def batch(sources,targets):
    # A relation.batch target is a whole RHS. Keep the candidate measurements
    # as columns and the coefficient coordinates as labeled equation rows.
    def terms(col):
        return [["r"+str(i),str(v)] for i,v in enumerate(col) if v]
    goal=dict(format="encabulator/solver-goal-v1",kind="relation.batch",ring="Q",
              method="shared_reduction",variables=["m"+str(i) for i in range(len(sources))],
              blocks=[dict(id="jet",columns=list(map(terms,sources)),targets=list(map(terms,targets)))])
    keys,doc,rhs,_=S.compile_rows(goal)
    A=L.Matrix(doc)
    cols=[A.apply(e) for e in eye(A.columns)]
    targets=[list(map(Q,v)) for v in rhs]
    out,cert,_,_=reduce(cols,targets,A.rows)
    X,C,Y=(L.Matrix(cert["certificate"][name]) for name in ("X","C","Y"))
    leaves=[]
    for j,b in enumerate(targets):
        v=H.unit(len(targets),j)
        remainder=C.apply(v)
        if any(remainder):
            i=next(i for i,x in enumerate(remainder) if x)
            body=dict(solution=None,witness=L.sparse_text(Y.apply_left(H.unit(Y.rows,i))))
        else:
            body=dict(solution=L.sparse_text(X.apply(v)),witness=None)
        leaves.append(dict(format=L.CERTIFICATE_FORMAT,kind="solve",certificate=body,
                           matrix_sha256=A.digest(),rhs_sha256=L.sha256(L.sparse_text(b))))
    ev=dict(format="encabulator/relation-batch-v1",goal_sha256=S.digest(goal),
            row_keys_sha256=S.digest(keys),leaf=leaves)
    verified,_=S.check(goal,ev)
    members=verified["members"]
    need([i for i,v in enumerate(members) if v]==out["reducible_targets"],"batch membership")
    bad=deepcopy(ev)
    bad["leaf"].pop()
    rejected(S.check,goal,bad)
    return members

def jets(name):
    raw=read(kit/"inputs"/(name+".json"))
    g=compile_jets(raw)
    verify_lift(raw,g)
    n,c,states=bands(g)
    rows=[row for weights,frame in states[1:-1] for w,row in zip(weights,inverse(frame)) if w<2]
    all_losses=[rows[:i]+rows[i+1:] for i in range(len(rows))]
    robust=null([q for group in all_losses for q in null(group,n)],n)
    brief=check(g,solve(g))
    common=sum(min(a,b)>=2 for a,b in brief["legs"][1]["joint"])
    need(common==n-H.rank(rows),"vanishing vs observable")
    decisions=[batch(x,rows) for x in all_losses]
    need(all(H.rank(x)==3 for x in all_losses),"surviving rank")
    need(all(all(row) for row in decisions)==(name=="aligned"),"jet example")
    need(len(robust)==(3 if name=="aligned" else 0),"common intersection")
    return dict(vanishing=common,measured=H.rank(rows),all_erasure_common=len(robust),
                reconstructible=decisions,missing_leaf_rejected=4)

def main():
    bars={x:intervals(read(kit/"examples"/(x+".json"))) for x in ["through","relay","turn"]}
    return dict(bars=bars,rees=rees(),jets={k:jets(k) for k in ("aligned","crossed")})

print(json.dumps(main(),indent=2))
