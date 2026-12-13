from pathlib import Path
import os,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import one,verify
import numpy as np
import json
from itertools import product
def check(b):
    if not b:raise ValueError('check failed')
def verify_sectors():
    rows=[]
    for n in range(4,13):
        for t in range(2,n-1,2):
            words=np.array([x for x in product([0,1],repeat=n) if sum(x[i]!=x[i-1] for i in range(n))==t],np.int64)
            for r in range(2,min(t,n-t,6)+1):
                w=sum(np.roll(words,j,axis=1)<<j for j in range(r))
                a=np.array([np.bincount(v,minlength=1<<r) for v in w])
                rank=one.rank_mod(a)
                check(rank==2**(r-1))
                rows.append(dict(r=r,n=n,t=t,words=len(w),rank=rank))
    return rows
def negative():
    # Width 4 defect for rule 54. Find explicit exact nullvector by row reduction.
    from fractions import Fraction as Q
    r=4;k=54
    eq=[list(map(Q,verify.diff(k,r,x))) for n in [4,8] for x in verify.samples(n)]
    d=len(eq[0]);piv=[]
    for j in range(d):
        i=len(piv);v=next((m for m in range(i,len(eq)) if eq[m][j]),None)
        if v is None:continue
        eq[i],eq[v]=eq[v],eq[i];eq[i]=[w/eq[i][j] for w in eq[i]]
        for z in range(len(eq)):
            if z!=i:eq[z]=[a-b*eq[z][j] for a,b in zip(eq[z],eq[i])]
        piv.append(j)
    for j in range(d):
        if j in piv:continue
        v=[0]*d;v[j]=1
        for i,h in enumerate(piv):v[h]=-eq[i][j]
        err=lambda x:sum(a*b for a,b in zip(v,verify.diff(k,r,x)))
        check(all(not err(x) for n in [4,8] for x in verify.samples(n)))
        for x in verify.samples(12):
            if err(x):return dict(rule=k,width=r,coefficients=list(map(str,v)),input=x,output=verify.rule(k,x),sum_change=str(err(x)))
    raise ArithmeticError('missing negative')
def run():
    rows=[verify.query(k,r) for k in [14,43,54,204] for r in [2,3,4]]
    invalid=[(-1,3),(2,5),(3,0),(256,3),(14.0,4),(False,2)]
    for k,r in invalid:
        try:verify.query(k,r)
        except ValueError:continue
        raise ValueError('accepted invalid request')
    return dict(sectors=verify_sectors(),negative=negative(),queries=rows,invalid=len(invalid))
if __name__=='__main__':
    x=run()
    if len(sys.argv)>1:Path(sys.argv[1]).write_text(json.dumps(x)+'\n')
    else:check(x==verify.read('extra.json'))
    print('Tested', len(x['sectors']),'sectors.',x['negative'])
