"""Independent stress test for the follow-up single-period criterion."""
import json,itertools,sys,time,math
from pathlib import Path
import numpy as np
def check(b):
    if not b:raise ArithmeticError('mismatch')
def rotation_class(n):
    for bits in itertools.product([0,1],repeat=n):
        d=sum(bits[j-1]!=bits[j] for j in range(n))
        if d*2==n and min(bits[i:]+bits[:i] for i in range(n))==bits:yield bits
def rank_mod(x,p=65521):
    m,n=x.shape
    x=x.copy()
    k=0
    for j in range(n):
        v=np.flatnonzero(x[k:,j])
        if len(v)==0:continue
        i=k+v[0]
        x[[i,k]]=x[[k,i]]
        x[k,j:]=(x[k,j:]*pow(int(x[k,j]),-1,p))%p
        u=np.flatnonzero(x[k+1:,j])+k+1
        x[u,j:]=(x[u,j:]-x[u,j,None]*x[k,j:])%p
        k+=1
    return k
def census(r,n):
    pts=np.array(list(rotation_class(n)),np.int64)
    codes=sum(np.roll(pts,j,axis=1)<<j for j in range(r))
    block_rows=np.array([np.bincount(row,minlength=1<<r) for row in codes],np.int64)
    # There are 2^(r−1)+1 independent cyclic observables including the constant.
    rank=rank_mod(block_rows)
    if n>=2*r:check(rank==2**(r-1))
    if n<2*r:
        check(rank<2**(r-1))
        if n<2*r-2:check(not np.any(block_rows[:,-1]))
        else:
            p=r-1
            changes=pts!=np.roll(pts,-1,axis=1)
            val=pts*(p-sum(np.roll(changes,j,axis=1) for j in range(-p+1,p+1)))
            check(not np.any(val))
    return dict(width=r,n=n,rank_lower=rank,necklaces=len(pts))
def hist(a,r):
    mask=(1<<r)-1
    return np.bincount([(a>>i)&mask for i in range(r)],minlength=mask+1)
def local_flip(r):
    p=r-1;k=4*((r+1)//2)
    complete=0;mixed=0
    def defect(a):return hist(a,r)-hist(a^(1<<p),r)
    # LSB is the leftmost site. A flip of either tail toggles one transition.
    for a in range(1<<(2*p+1)):
        d=(a^(a>>1))&((1<<(2*p))-1)
        if ((d>>(p-1))&3) not in (1,2):continue
        t=d.bit_count();need=k//2-t
        if 0<=need<=k-2*p:
            check(need%2==((a&1)^(a>>(2*p))))
            complete+=1
            continue
        b=0 if need>0 else 1
        indices=[i for i in range(2*p) if (d>>i)&1==b and i not in (p-1,p)]
        i,j=indices[0],indices[-1]
        check(i<p-1 and j>p and j-i+1>p)
        l=(1<<(i+1))-1;u=((1<<(2*p-j))-1)<<(j+1)
        check(np.array_equal(defect(a)+defect(a^l^u),defect(a^l)+defect(a^u)))
        mixed+=1
    return dict(width=r,filled=complete,interpolated=mixed)
def run():
    return dict(census=[census(r,n) for r in range(2,9) for n in (4,8,12,16)],flip=[local_flip(r) for r in range(2,9)])
if __name__=='__main__':
    t=time.perf_counter_ns();q=run()
    if len(sys.argv)>1:Path(sys.argv[1]).write_text(json.dumps(q,indent=1)+'\n')
    else:check(q==json.loads(Path('one.json').read_text()))
    print('one-period comparisons',len(q['census']),'contexts',sum(i['filled']+i['interpolated'] for i in q['flip']),'ns',time.perf_counter_ns()-t)
