"""Finite difference Gram experiment. Python 3.11+, standard library only."""
from itertools import combinations, permutations
from math import comb, prod, isqrt
from pathlib import Path
import csv, hashlib, json, sys, time, resource, statistics

HERE = Path(__file__).resolve().parent
ZERO, ONE = (0,0), (1,0)
# Each site is given by numerator of lambda and complex weight. One common denominator.
MODELS = {
    'unit': (5,[((3,4),(2,1)),((3,-4),(2,-1)),((4,3),(1,0)),((4,-3),(1,0))]),
    'equal_growth': (5,[((6,8),(2,1)),((6,-8),(2,-1)),((8,6),(1,0)),((8,-6),(1,0))]),
    'split': (5,[((6,8),(2,1)),((6,-8),(2,-1)),((8,7),(1,0)),((8,-7),(1,0))]),
    'cluster': (1000,[((1000,1),(1,0)),((1000,-1),(1,0)),((999,0),(1,0))]),
    'cancel': (1,[((0,2),(1,0)),((0,-2),(1,0))]),
}
def need(b):
    if not b:
        raise ValueError("spectral check failed")
def add(*v):
    return sum(x for x,y in v),sum(y for x,y in v)
def scale(n,z):
    return z[0]*n,z[1]*n
def conj(z):
    return z[0],-z[1]
def norm(z):
    return z[0]**2+z[1]**2
def mul(*v):
    a,b=1,0
    for c,d in v:
        a,b = a*c-b*d,a*d+b*c
    return a,b
def power(v,n):
    w=ONE
    while n:
        if n%2:
            w=mul(v,w)
        n//=2
        if n:
            v=mul(v,v)
    return w
def q(z,d):
    return mul((d-z[0],-z[1]),(d-z[1],z[0]))
def determinant(g):
    if len(g)==1:
        return g[0][0]
    return add(*(scale((-1)**i,mul(z,determinant([r[:i]+r[i+1:] for r in g[1:]])))
                 for i,z in enumerate(g[0])))

def gram(model,n,m,L,k):
    """Measure in units d^(2k(n+L+k-1)) * (4d²)^(2km)."""
    d,sites=MODELS[model]
    count=L+k
    vals=[ZERO]*count
    for z,w in sites:
        u=mul(w,power(z,n),power(q(z,d),m))
        for t in range(count):
            vals[t]=add(vals[t],scale(d**(count-1-t),u))
            u=mul(u,z)
    h=[[ZERO]*k for _ in range(k)]
    for i in range(L+1):
        for a in range(k):
            for b in range(k):
                h[a][b]=add(h[a][b],scale(comb(L,i),mul(vals[a],conj(vals[b]))))
        vals=[add(x,scale(-1,y)) for x,y in zip(vals,vals[1:])]
    a,b=determinant(h)
    need(b==0 and a>=0)
    return a

def kernel(model,n,m,L,k):
    """Separate replay from site pairs and Leibniz determinant."""
    d,sites=MODELS[model]
    cols=[]
    diag=[]
    for (x,y),(wr,wi) in sites:
        # Expanded Q numerator and direct column powers, no forward differences.
        beta=(d*d-d*x-d*y+2*x*y,d*x-d*y-x*x+y*y)
        cols.append([scale(d**(k-1-j),mul((wr,wi),power((x,y),n+j),power(beta,m))) for j in range(k)])
        diag.append((wr*wr+wi*wi)*(x*x+y*y)**n*norm(beta)**m*(d*d+(d-x)**2+y*y)**L)
    h=[[ZERO]*k for _ in range(k)]
    for i,((x,y),_) in enumerate(sites):
        for j,((a,b),_) in enumerate(sites):
            K=power((d*d+(d-x)*(d-a)+y*b,b*(d-x)-y*(d-a)),L)
            for r in range(k):
                for s in range(k):
                    h[r][s]=add(h[r][s],mul(K,cols[i][r],conj(cols[j][s])))
    xv=[]
    for perm in permutations(range(k)):
        inv=sum(perm[i]>perm[j] for i,j in combinations(range(k),2))
        xv.append(scale((-1)**inv,mul(*(h[i][perm[i]] for i in range(k)))))
    a,b=add(*xv)
    need(a>=0 and b==0)
    Z=0
    for subset in combinations(range(len(sites)),k):
        v=prod(norm(add(sites[i][0],scale(-1,sites[j][0]))) for i,j in combinations(subset,2))
        Z+=v*prod(diag[i] for i in subset)
    return a,Z*d**(k*(k-1))

def finite(model,n,m,L,k,test):
    start=time.perf_counter_ns()
    f=gram(model,n,m,L,k) if test else None
    mid=time.perf_counter_ns()
    a,z=kernel(model,n,m,L,k)
    stop=time.perf_counter_ns()
    need(z>0 and (not test or f==a))
    digest=hashlib.sha256(f'{a:x},{z:x}'.encode()).hexdigest()
    return [model,n,m,L,k,digest,a.bit_length(),(a>z)-(a<z),(a-z)*10**9//z], [mid-start,stop-mid]
def real(bounds,n,L,direct):
    # All intervals are in units of 10^-90 and the square in 10^-180.
    v=bounds[n-1:n+L]
    lo=hi=0
    for i in range(L+1):
        if direct:
            x,y=[sum((-1)**t*comb(i,t)*v[t][end^(t%2)] for t in range(i+1)) for end in (0,1)]
        else:
            x,y=v[0]
            v=[(a-d,b-c) for (a,b),(c,d) in zip(v,v[1:])]
        need(x<=y)
        lo+=comb(L,i)*(0 if x<=0<=y else min(x*x,y*y))
        hi+=comb(L,i)*max(x*x,y*y)
    return lo,hi
def actual(bounds,n,L,direct):
    a,b=real(bounds,n,L,direct)
    c,d=real(bounds,n+1,L,direct)
    low=(L+1)*a-L*d
    high=(L+1)*b-L*c
    flag='pass' if low>=0 else ('fail' if high<0 else 'unknown')
    return [n,L,flag,low,high]
def dump(data):
    return json.dumps(data,separators=(',',':'),sort_keys=True).encode()
def validate(got,want):
    need(dump(got)==dump(want))
def run(out=None):
    need(hashlib.sha256((HERE/'PROTOCOL.md').read_bytes()).hexdigest()=='4907b0ec5feab192f82069aabb3ee9bbfd250b5d286e09e56396925628010de0')
    src=(HERE/'bounds.json').read_bytes()
    need(hashlib.sha256(src).hexdigest()=='b1400f0eff6a3ef29e540d232f37f68cc6b5b04d1fc3f5ae22ff218691aad92a')
    bounds=json.loads(src)['bounds']
    data={'finite':[],'real':[]}
    times=[]
    for model in MODELS:
        for n in (1,9,64,512):
            for m in (0,3):
                for L in (2,4,8,16,32,64):
                    for k in range(1,min(3,len(MODELS[model][1]))+1):
                        row,t=finite(model,n,m,L,k,out is not None)
                        data['finite'].append(row)
                        times.append(row[:5]+t)
    for n in range(1,257):
        L=isqrt(n)
        if n+L+1>256:
            break
        record=actual(bounds,n,L,True)
        if out is not None:
            need(record==actual(bounds,n,L,False))
        data['real'].append(record)
    if out is not None:
        out.mkdir(parents=True)
        (out/'cert.json').write_bytes(dump(data))
        with (out/'timing.csv').open('w') as f:
            w=csv.writer(f,lineterminator='\n')
            w.writerow('model n m L k gram_ns site_ns'.split())
            w.writerows(times)
        (out/'usage.json').write_bytes(dump(dict(peak_rss_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)))
    else:
        stored=(HERE/'evidence/cert.json').read_bytes()
        need(stored==dump(data))
        validate(json.loads(stored),data)
        rejects=0
        for member in ('finite','real'):
            for i in (0,len(data[member])//2,-1):
                bad=json.loads(stored)
                bad[member][i][-1]+=1
                try:
                    validate(bad,data)
                except ValueError:
                    rejects+=1
                else:
                    raise ValueError('accepted mutation')
        print('replayed from kernel & Pascal expansion, mutations rejected',rejects)
    print('finite signs for −/0/+', [sum(row[-2]==i for row in data['finite']) for i in (-1,0,1)])
    print('real pass/fail/unknown', [sum(row[2]==s for row in data['real']) for s in ('pass','fail','unknown')])
    print('last real n,L',data['real'][-1][:2])
if __name__=='__main__':
    run(Path(sys.argv[1]) if len(sys.argv)>1 else None)
