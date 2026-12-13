"""Raw-basis tests of the all-power map and negative cases."""
from solver import discover,initialize,query,load
from fractions import Fraction as F
from itertools import product
from math import prod
from sys import argv

def kron_rows(locals):
    return [prod(items) for items in product(*locals)]

def explicit(sites):
    rows=[z[4:6] for z in sites]
    T=[[prod(z[2*i+j] for z,i,j in zip(sites,a,b)) for b in product(range(2),repeat=len(sites))]
       for a in product(range(2),repeat=len(sites))]
    def advance(row):return [sum(v*w for v,w in zip(row,col)) for col in zip(*T)]
    h=kron_rows(rows)
    x=kron_rows([z[6:] for z in sites])
    for engine in ('enc','formula','python'):
        proof,rank=discover(sites,engine)
        for kind in ('poly','group','contract'):
            state=initialize(proof,kind)
            row=h
            for t in range(11):
                assert query(state,kind,t)==sum(v*w for v,w in zip(row,x))
                row=advance(row)
    # Build every minimal eigenrow and compare in the original basis.
    pairs=[]
    for (a,b,c,d,g,k,_,_),(p,e,_,_) in zip(sites,proof):
        r=p**e
        delta=[F(g*a+k*c-g,r-1),F(g*b+k*d-k,r-1)]
        pairs.append([(1,[g-delta[0],k-delta[1]]),(r,delta)])
    W={}
    for tup in product(*pairs):
        lam=prod(a for a,_ in tup)
        v=kron_rows([b for _,b in tup])
        W[lam]=[u+y for u,y in zip(v,W.get(lam,[0]*len(v)))]
    assert len(W)==rank and list(map(sum,zip(*W.values())))==h
    for lam,v in W.items():assert any(v) and advance(v)==[lam*y for y in v]

def tests(lib):
    load(lib)
    for profile in ((2,2,2,2),(2,4,2,4),(2,3,2,3),(2,3,5,7)):
        # Upper triangular similarity, hB=(1,2), B^-1 x=(1,1).
        explicit([[1,r-1,0,r,1,1,2,1] for r in profile])
    for engine in ('enc','formula','python'):
        for a in ((1,1,0,1),(0,1,-1,0),(1,0,0,6),(1,0,0,4),(2,0,0,3)):
            try:discover([[*a,1,1,1,1]],engine)
            except ValueError:pass
            else:raise ValueError('accepted unsupported matrix')
    print('4 explicit 16-dimensional tensors and 15 refusals passed')

if __name__=='__main__':tests(argv[1])
