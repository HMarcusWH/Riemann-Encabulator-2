"""Finite-dimensional separation oracle. Floating proposals must pass exact checks."""
from fractions import Fraction as F
from itertools import combinations
from math import lcm
from time import perf_counter_ns as ns
from pathlib import Path
from functools import lru_cache
import os,json,sys,resource
os.environ['OPENBLAS_NUM_THREADS']='1'
import numpy as np
from scipy.optimize import linprog
def Q(x):return F(float(x)).limit_denominator(10**8)
def ds(x):return [str(z) for z in x]
def dot(x,y):return sum(a*b for a,b in zip(x,y))
def linear(rows):return tuple(sum(t*v[i] for t,v in rows) for i in range(len(rows[0][1])))
def point(x,r):
    n=len(x)
    def mono(m):
        return F(sum(all(x[(j-l)%n]=='1' for l in range(r) if m>>l&1) for j in range(n)),n)
    return tuple(mono(m) for m in range(1,2**r,2) if m!=3)
def site(k,l,c,r):return (k>>(4*l+2*c+r))&1
def advance(x,k):
    u=list(map(int,x));n=len(x)
    return ''.join(str(site(k,u[i-1],u[i],u[(i+1)%n])) for i in range(n))
def run(x):return (x+x[0]).count('10')
def defect(x,k,r):return tuple(v-u for v,u in zip(point(advance(x,k),r),point(x,r)))
def cycles(r):
    n=2**(r-1)
    def dfs(i,visited,x):
        for bit in (0,1):
            j=(2*i+bit)%n;y=x+str(bit)
            if j==start:yield y
            elif j>start and j not in visited:yield from dfs(j,visited|{j},y)
    for start in range(n):yield from dfs(start,{start},'')
def functionals(r,mode):
    vals=[(F(run(x),len(x)),point(x,r)) for x in cycles(r)]
    result=set()
    def save(v):
        for u in v:
            if u:
                result.add(v if u>0 else tuple(-t for t in v))
                return
    if mode=='anchored':
        a=point('0',r);b=point('01',r)
        for t,q in vals:save(linear([(1,q),(2*t-1,a),(-2*t,b)]))
    else:
        for (s,a),(t,b) in combinations(vals,2):
            if s==t:save(linear([(F(1,2),a),(-F(1,2),b)]))
        for (s,a),(t,b),(u,c) in combinations(vals,3):
            ds0=[t-u,u-s,s-t];l=sum(map(abs,ds0))
            if l:save(linear([(v/l,x) for v,x in zip(ds0,[a,b,c])]))
    return sorted(result)
def separate(k,r,v):
    den=lcm(*(a.denominator for a in v));c=[int(a*den) for a in v]
    n=1<<(r+1);L=36*r;q=1+L//4;bad=-2**61
    if (sum(map(abs,c))+den)*L>=2**57:raise ArithmeticError('capacity')
    # Count incoming 01 instead of outgoing 10. Store predecessor choices for one traceback.
    def score(e):
        x=format(e,'0%db'%(r+2));y=advance(x,k)
        A=int(x[1:-1],2);B=int(y[1:-1],2)
        return sum(z*(int(B&m==m)-int(A&m==m)) for z,m in zip(c,[m for m in range(1,2**r,2) if m!=3]))
    w=np.array([score(e) for e in range(2*n)],dtype=np.int64)
    ids=np.arange(n);rows=np.arange(n)
    best=F(0);record=None
    for s in [-1,1]:
        table=np.full((n,n,q),bad,dtype=np.int64);table[ids,ids,0]=0
        traces=[]
        for i in range(1,L+1):
            lo=table[:,ids//2,:]+s*w[None,:n,None];hi=table[:,ids//2+n//2,:]+s*w[None,n:,None]
            traces.append(hi>lo)
            table=np.maximum(lo,hi)
            table[:,1::4,1:]=table[:,1::4,:-1].copy();table[:,1::4,0]=bad
            if i%4:continue
            diag=table[ids,ids,i//4];j=int(diag.argmax());z=F(int(diag[j]),i*den)
            if z>best:
                best=z;start=j;b=i//4;x=''
                for path in reversed(traces):
                    if j%4==1:b-=1
                    x=str(j%2)+x;j=j//2+int(path[start,j,b])*n//2
                assert j==start and b==0 and 4*run(x)==i
                assert abs(dot(v,defect(x,k,r)))==best
                record=x
    return best,record
def initial(k,r):
    seen=set();D={}
    for n in (4,8,12):
        for i in range(1<<n):
            x=format(i,'0%db'%n)
            if run(x)*4!=n or x in seen:continue
            seen.update(x[j:]+x[:j] for j in range(n))
            row=defect(x,k,r)
            if any(row):D.setdefault(row,x)
    return D
def lp(row,A,real):
    obj=np.array(row,dtype=float)
    res=linprog(np.ones(2*len(A)),A_eq=np.hstack((real.T,-real.T)),b_eq=obj,method='highs-ds')
    if not res.success:raise ArithmeticError(res.message)
    coeff={j:Q(h) for j,h in enumerate(res.x[:len(A)]-res.x[len(A):]) if abs(h)>1e-11}
    vec=tuple(Q(a) for a in res.eqlin.marginals)
    val=sum(abs(t) for t in coeff.values())
    assert dot(vec,row)==val
    assert linear([(t,A[i]) for i,t in coeff.items()])==row
    return val,vec,coeff
def solve(k,r,mode):
    start=ns();D=initial(k,r)
    directions=functionals(r,mode);trace=[];n_lp=0
    for cycle in range(50):
        A=list(D);real=np.array(A,dtype=float)
        if cycle==0:pending=directions;solved={}
        for row in pending:solved[row]=lp(row,A,real);n_lp+=1
        row=max(solved,key=lambda i:solved[i][0]);value,primal,_=solved[row]
        t=ns();witness,word=separate(k,r,primal);checker=ns()-t
        trace.append(dict(v=str(value),max=str(witness),probe=word,elapsed_ns=checker,lp=n_lp))
        if witness==1:
            upper={','.join(ds(a)):[[D[A[j]],str(q)] for j,q in w.items()] for a,(u,b,w) in solved.items()}
            report=dict(rule=k,r=r,limit=36*r,mode=mode,elapsed_ns=ns()-start,trace=trace,directions=len(directions),cuts=len(D),lp=n_lp,peak_kib=resource.getrusage(0).ru_maxrss)
            return dict(rule=k,r=r,limit=36*r,mode=mode,constant=str(value),upper=upper,witness=ds(primal),tight=','.join(ds(row))),report
        z=defect(word,k,r)
        assert witness>1 and z not in D
        D[z]=word
        pending=[a for a,(u,b,w) in solved.items() if u==value and abs(dot(b,z))>1]
    raise ArithmeticError('iteration cap: '+str(trace))
def main():
    todo=[(14,r,m) for r in (2,3,4) for m in ('anchored','best')]+[(k,r,m) for k in (84,43) for r in (2,3) for m in ('anchored','best')]
    results=[];reports=[]
    for k,r,m in todo:
        try:
            z,log=solve(k,r,m);results.append(z);reports.append(log)
            print(k,r,m,z['constant'],log['lp'],len(log['trace']),flush=True)
        except Exception as ex:
            import traceback
            traceback.print_exc()
            reports.append(dict(rule=k,r=r,mode=m,failed=str(ex)))
        for n,data in (('certificates',results),('timings',reports)):
            Path(n+'.json').write_text(json.dumps(data,separators=(',',':'))+'\n')
if __name__=='__main__':main()
