"""Finite equal-characteristic Rees examples, tested against the supplied flag kit.

A flag is on forms. The coefficients in a lattice are primal vectors.
The inverse test uses Q[u]/(u^H) and interpreted full preimages containing u^H.
All ranks in the length check can be sent to RE2 with --re2.
"""
import argparse
from fractions import Fraction as Q
from functools import lru_cache
from itertools import product
import json
from pathlib import Path
import sys


def need(p,message):
    if not p:
        raise ValueError(message)


def rref(rows,n):
    a=[list(map(Q,v)) for v in rows]
    need(all(len(v)==n for v in a),'coordinate count')
    piv=[]
    for j in range(n):
        k=len(piv)
        h=next((i for i in range(k,len(a)) if a[i][j]),None)
        if h is None:
            continue
        a[k],a[h]=a[h],a[k]
        a[k]=[x/a[k][j] for x in a[k]]
        for i in range(len(a)):
            if i!=k and a[i][j]:
                a[i]=[x-a[i][j]*y for x,y in zip(a[i],a[k],strict=True)]
        piv.append(j)
    return tuple(tuple(r) for r in a[:len(piv)]),piv


def annihilator(rows,n):
    a,piv=rref(rows,n)
    out=[]
    for j in range(n):
        if j in piv:
            continue
        x=[Q(i==j) for i in range(n)]
        for row,k in zip(a,piv,strict=True):
            x[k]=-row[j]
        out.append(tuple(x))
    return tuple(out)


def embed(w,r,H,n):
    return (Q(0),)*(r*n)+tuple(w)+(Q(0),)*((H-r-1)*n)


def stable(cols,H,n,t):
    # t=None means multiplication by u. Otherwise substitute u -> t*u.
    original=rref(cols,H*n)[0]
    if t is None:
        moved=[(Q(0),)*n+v[:-n] for v in original]
    else:
        moved=[tuple(x*Q(t)**(k//n) for k,x in enumerate(v)) for v in original]
    return rref(original+tuple(moved),H*n)[0]==original


def recognize(cols,H,n):
    if not stable(cols,H,n,None) or not stable(cols,H,n,2):
        return None
    # Distinct coefficient eigenvalues give the homogeneous projections.
    groups=[rref([v[n*r:n*(r+1)] for v in cols],n)[0] for r in range(H)]
    recovered=[annihilator(gr,n) for gr in groups]
    rebuilt=[embed(w,r,H,n) for r,forms in enumerate(recovered) for w in annihilator(forms,n)]
    need(rref(rebuilt,H*n)[0]==rref(cols,H*n)[0],'reconstruction')
    return recovered


def flags(H):
    for high in range(H+1):
        for low in range(high+1):
            # Complete list for this three-line menu. The ambient field is infinite.
            for f,g in [([1,0],[0,1]),([0,1],[1,0]),([1,1],[0,1])][:(1 if low==high else 3)]:
                yield dict(levels=[high,low],basis=[list(map(str,f)),list(map(str,g))])


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--kit',type=Path,required=True)
    parser.add_argument('--re2',type=Path)
    opt=parser.parse_args()
    sys.path.insert(0,str(opt.kit.resolve()))
    from solve import solve
    from review import check
    from bridge import Audit
    audit=Audit(opt.re2) if opt.re2 else None
    H,n=3,2
    forms=list(flags(H))
    spaces=[]
    for flag in forms:
        Ws=[rref([f for f,d in zip(flag['basis'],flag['levels']) if d>r],n)[0] for r in range(H)]
        U=[annihilator(W,n) for W in Ws]
        cols=[embed(v,r,H,n) for r,layer in enumerate(U) for v in layer]
        # Mix spanning vectors before trying to reconstruct the flag.
        mixed=[tuple(x+y for x,y in zip(a,b)) for a,b in zip(cols,cols[1:])]+cols[-1:]
        actual=recognize(mixed,H,n)
        need(actual is not None and [rref(x,n)[0] for x in actual]==Ws,'Rees round trip')
        need(H*n-len(cols)==sum(flag['levels']),'colength')
        spaces.append(U)
    eye=tuple(tuple(Q(i==j) for i in range(n)) for j in range(n))
    def layer(k,r):
        return () if r<0 else eye if r>=H else spaces[k][r]
    @lru_cache(None)
    def rank(cols):
        r=len(rref(cols,n)[0])
        if audit:
            need(r==audit.rank([list(v) for v in cols],n),'native layer rank')
        return r
    def length(a,b,s):
        # L_B / (L_B intersect u^s L_A). No power-series arithmetic.
        v=0
        for r in range(max(0,H+s)):
            A,B=layer(a,r-s),layer(b,r)
            v+=rank(A+B)-rank(A)
        return v
    count=0
    for a,b in product(range(len(forms)),repeat=2):
        q=dict(kind='bands',cuts=['1','2','3'],n=n,states=[forms[a],forms[b]])
        profile=check(q,solve(q))
        middle=next((x for x in profile['legs'] if x['at']=='2'),None)
        shifts=middle['pos'] if middle else [0]*n
        losses={s:length(a,b,s) for s in range(-H-1,H+2)}
        reconstructed=[]
        for s in range(-H,H+1):
            f=losses[s-1]+losses[s+1]-2*losses[s]
            need(f>=0,'negative elementary-divisor multiplicity')
            reconstructed.extend([s]*f)
        need(reconstructed==shifts,'signed exponent mismatch')
        need(all(v==sum(max(0,s-d) for d in shifts) for s,v in losses.items()),'length mismatch')
        count+=1
    # This u-closed subspace is invariant under u -> -u but mixes even degrees.
    a=embed([1,0],0,H,n)
    b=embed([0,1],2,H,n)
    mixed=[tuple(x+y for x,y in zip(a,b)),embed([1,0],1,H,n),embed([1,0],2,H,n)]
    need(stable(mixed,H,n,None) and stable(mixed,H,n,-1),'resonance example')
    need(not stable(mixed,H,n,2) and recognize(mixed,H,n) is None,'resonance guard')
    need(stable([a],H,n,2) and not stable([a],H,n,None),'u-closure essential')
    need(recognize([a],H,n) is None,'non-module accepted')
    if audit:
        print('RE2 accepted %d distinct layer rank certificates.' % audit.summary()['rank_certificates'],file=sys.stderr)
    print(json.dumps(dict(H=H,rank=n,flags=len(forms),ordered_pairs=count,shifted_lengths=count*(2*H+3),
                          stable_round_trips=len(forms),rejected_resonant=True,rejected_nonmodule=True),indent=2))


if __name__=='__main__':
    main()
