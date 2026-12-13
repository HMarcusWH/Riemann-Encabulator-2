"""Independent finite-rank reconstruction and exact local current checker."""
import sys,time,resource,math,json,csv,hashlib,copy,itertools,os
from collections import Counter
from pathlib import Path
from fractions import Fraction
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from components import test
if not __debug__:raise RuntimeError('Checks require enabled assertions')
directory=Path(sys.argv[1]) if len(sys.argv)>1 else HERE/'evidence'
def load(n):return json.loads((directory/(n+'.json')).read_text())
def rows(n):return list(csv.DictReader((directory/(n+'.csv')).open()))
def same(a,b):return json.dumps(a,sort_keys=True)==json.dumps(b,sort_keys=True)
def act(r,x):return ''.join(str((r>>int(x[i-1]+x[i]+x[(i+1)%len(x)],2))&1) for i in range(len(x)))
def values(x):
    y=x*3
    return (x.count('1'), sum(y[j:j+2]=='11' for j in range(len(x))),sum(y[j]==y[j+2]=='1' for j in range(len(x))),sum(y[j:j+3]=='111' for j in range(len(x))))
def diff(r,x):return tuple(a-b for a,b in zip(values(act(r,x)),values(x)))
def dot(x,y):return sum(a*b for a,b in zip(x,y))
def rank(v,d):
    # Independent pivoting in Q.
    basis={}
    for row in set(tuple(q[:d]) for q in v):
        z=list(map(Fraction,row))
        for i in range(d):
            if z[i]:
                if i in basis:z=[a-z[i]*b for a,b in zip(z,basis[i])]
                else:
                    basis[i]=[c/z[i] for c in z]
                    break
        if len(basis)==d:return d
    return len(basis)
def basis_ok(V,d,R):
    assert all(len(v)==4 and not any(v[d:]) and all(type(a)==int for a in v) for v in V)
    assert len(V)==rank(V,d)==d-R
def flux_ok(r,k,v,F):
    assert len(F)==2**(k+1) and F[0]==0 and all(type(x)==int for x in F)
    for x in itertools.product('01',repeat=k+2):
        w=''.join(x)
        y=act(r,w)[1:-1]
        def f(z):
            a,b,c=map(int,(z+'00')[:3])
            return a*(v[0]+b*v[1]+c*v[2]+b*c*v[3])
        assert F[int(w[1:],2)]-F[int(w[:-1],2)]==f(y)-f(w[1:-1])
def period(n):return [format(j,f'0{n}b') for j in range(1<<n)]
def certs():
    K=load('frozen');pot=load('potentials')
    assert len(K)==len(pot)==768
    total=[Counter() for _ in range(3)]
    false=[];prefix=0;accepted=0;mut=0
    for r in range(256):
        p9=[diff(r,x) for x in period(9)]
        p3=[diff(r,x) for x in period(3)]
        for w in (1,2,3):
            idx=r*3+w-1;C=K[idx];d=1<<(w-1)
            assert C['rule']==r and C['width']==w
            V=C['kernel'];F=pot[idx];P=C['prefix']
            assert len(F)==len(V)
            R=rank(p9,d)
            basis_ok(V,d,R);basis_ok(P,d,rank(p3,d))
            total[w-1][len(V)]+=1
            for v,J in zip(V,F):
                flux_ok(r,w,v,J);accepted+=1
                bad=J.copy();bad[-1]+=1
                try:flux_ok(r,w,v,bad)
                except AssertionError:mut+=1
                else:raise ValueError('corrupt current accepted')
            try:basis_ok(V+[[0]*4],d,R)
            except AssertionError:mut+=1
            else:raise ValueError('zero row accepted')
            for v in P:
                prefix+=1
                assert all(dot(v,z)==0 for z in p3)
                if any(dot(v,z) for z in p9):
                    x=next(x for n in range(1,10) for x in period(n) if dot(v,diff(r,x)))
                    false.append(dict(rule=r,width=w,v=v,first=x,output=act(r,x),change=dot(v,diff(r,x))))
    pair=load('pair')
    assert pair['frozen_sha256']==hashlib.sha256((directory/'frozen.json').read_bytes()).hexdigest()
    assert [pair[k] for k in ('a','b','v')]==[12,14,[1,-1,0,0]]
    x=''.join(map(str,pair['x']))
    ab=act(14,act(12,x));ba=act(12,act(14,x))
    assert ab!=ba and list(map(int,ab))==pair['ab'] and list(map(int,ba))==pair['ba']
    for r in (12,14):assert K[3*r+2]['kernel']==[pair['v']]
    held=0
    for n in (10,11,12):
        for x in period(n):
            for a,b in [(12,14),(14,12)]:
                assert dot(values(x),pair['v'])==dot(values(act(b,act(a,x))),pair['v'])
                held+=1
    return dict(nullity_histograms=[dict(t) for t in total],currents=accepted,
        rejected=mut,prefix_candidates=prefix,prefix_refuted=len(false),pair_tests=held),false

def weight(i,x,y):
    j=0
    while i%2==0:i//=2;j+=1
    return [[2+j%2,1+(2*j+1)%4],[1+(j+1)%4,2+(j+1)%3]][x][y]
def enumerate_sum(n):
    Z=S=0
    for bits in itertools.product((0,1),repeat=n):
        W=math.prod(weight(i+1,bits[i-1],bits[i]) for i in range(n))
        Z+=W;S+=W*sum(bits[i-1]>bits[i] for i in range(n))
    return Z,S
def dp(n):
    Z=S=T=0
    weights={(x,y):[weight(i,x,y) for i in range(1,n+1)] for x in (0,1) for y in (0,1)}
    for start in [0,1]:
        u,v=int(start==0),int(start==1)
        g=h=0
        for j in range(n-1):
            a,b,c,d=[weights[x,y][j] for x in (0,1) for y in (0,1)]
            u,v,g,h=u*a+v*c,u*b+v*d,g*a+(h+v)*c,g*b+h*d
        T+=u+v
        Z+=u*weight(n,0,start)+v*weight(n,1,start)
        S+=g*weight(n,0,start)+(h+(1-start)*v)*weight(n,1,start)
    return Z,S,T
def transfer():
    q=load('weighted')
    assert set(map(int,q))=={2,3,4,8,10,11,12,13,14,15}
    bad=0;read=[]
    for m in sorted(map(int,q)):
        t=time.perf_counter_ns()
        z,s,u=dp(1<<m)
        assert u<=z<=4*u
        claim=list(map(hex,[z,s,u]))
        assert same(q[str(m)],claim)
        elapsed=time.perf_counter_ns()-t
        for i,y in enumerate((z,s,u)):
            x=claim.copy();x[i]=hex(y+1)
            assert not same(q[str(m)],x)
            bad+=1
        if m<=4:assert (z,s)==enumerate_sum(1<<m)
        read.append(dict(m=m,verify_ns=elapsed,density=s/z/(1<<m),z_bits=z.bit_length(),
            s_bits=s.bit_length(),record_bytes=len(json.dumps(claim,separators=(',',':')))))
    return dict(transfer=read,bad_totals=bad)
def check():
    for f in ('PROTOCOL.sha256','ACQUIRE.sha256','EXTENSION.sha256'):
        for line in (HERE/f).read_text().splitlines():
            h,n=line.split('  ');assert hashlib.sha256((HERE/n).read_bytes()).hexdigest()==h
    t=time.perf_counter_ns()
    summary,false=certs()
    summary['local_recheck_ns']=time.perf_counter_ns()-t
    summary.update(transfer())
    c=load('components')['cases']
    assert len(c)==18
    for n,d in enumerate(c,1):
        new=test(n)
        for key in ('n','states','components','counts','uncorrected','moves'):assert same(new[key],d[key])
    summary['component_states']=sum(x['states'] for x in c)
    summary['component_moves']=sum(x['moves'] or 0 for x in c)
    e=rows('explicit')
    assert len(e)==48
    for p in range(8,29,4):
        assert len({x['value'] for x in e if x['p']==str(p) and x['method']!='generate'})==1
    summary['verify_peak_kib']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    if '--write' in sys.argv:
        for n,d in [('summary',summary),('refuted',false)]:
            (directory/(n+'.json')).write_text(json.dumps(d,separators=(',',':'))+'\n')
    else:
        assert same(load('refuted'),false)
        def clean(d):
            return {k:v for k,v in d.items() if not k.endswith(('_ns','_kib')) and k!='transfer'}
        assert same(clean(summary),clean(load('summary')))
        assert same([clean(x) for x in summary['transfer']],[clean(x) for x in load('summary')['transfer']])
    print(json.dumps(summary))
if __name__=='__main__':check()
