"""Discovery by periodic sampling. The independent verifier works in the Boolean polynomial ring."""
import numpy as np
import json
from math import gcd
from time import perf_counter_ns
from fractions import Fraction as Q
def basis(A):
    # Small exact integer elimination, streaming least pivots.
    B=[]
    for v in A:
        y=list(map(int,v))
        for i,row in B:
            if y[i]:y=[b*row[i]-a*y[i] for a,b in zip(row,y)]
        d=gcd(*y)
        if d:
            j=next(i for i,b in enumerate(y) if b)
            B.append((j,[k//d for k in y]))
    return len(B)
def sample(n,crit):
    B=np.arange(1<<n)[:,None]>>np.arange(n)[None,:]&1
    if crit:
        B=B[4*(B*(1-np.roll(B,-1,axis=1))).sum(1)==n]
        x=B@(1<<np.arange(n))
        B=B[np.logical_and.reduce([x<=np.roll(B,i,axis=1)@(1<<np.arange(n)) for i in range(1,n)])]
    return B
def h(B):
    # Columns sorted by highest bit so prefixes cover all widths.
    Y=np.add.reduce([np.roll(B,j,axis=1)<<j for j in range(4)])
    return np.stack([((Y&m)==m).sum(1) for m in range(1,16,2)],axis=1)
def main():
    t=perf_counter_ns();B=[sample(n,i!=0) for i,n in enumerate((11,4,8,12))]
    lens=[len(b) for b in B]
    X=np.vstack([h(b) for b in B])
    blocks=[np.roll(b,1,axis=1)*4+b*2+np.roll(b,-1,axis=1) for b in B]
    edges=np.cumsum(lens);out=[]
    for k in range(256):
        D=np.vstack([h((k>>u)&1) for u in blocks])-X
        run=bool(np.all(D[:,0]==D[:,1]))
        for r in (2,3,4):
            width=1<<(r-1)
            C=D[:,:width]
            full=basis(np.unique(C[:lens[0]],axis=0))
            ranks=[basis(C[lens[0]:e]) for e in edges[1:]]
            cutoff=next((4*i for i,h1 in enumerate([0]+ranks) if h1==full),None)
            out.append(dict(rule=k,r=r,run=run,full=full,ranks=ranks,cutoff=cutoff))
    with open('classes.json','w') as f:json.dump(out,f,separators=(',',':'))
    print(json.dumps(dict(sets=lens,elapsed_ns=perf_counter_ns()-t)))
if __name__=='__main__':main()
