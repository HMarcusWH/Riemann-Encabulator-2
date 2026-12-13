"""Independent certificate replay. Uses NumPy for exact bounded-width max-plus DP only."""
from fractions import Fraction as Q
from itertools import combinations,product
from functools import lru_cache
from collections import Counter
from math import gcd,lcm
from pathlib import Path
import json,sys,time,resource,copy
import numpy as np
ROOT=Path(__file__).resolve().parent
def need(b):
    if not b:raise ValueError('certificate mismatch')
def read(name):return json.loads((ROOT/name).read_text())
def words(n):
    for bits in product('01',repeat=n):yield ''.join(bits)
def rule(k,x):
    y=x[-1:]+x+x[:1]
    return ''.join(str(k>>int(y[i:i+3],2)&1) for i in range(len(x)))
def S(x):return (x+x[:1]).count('10')
def cols(r):return range(1,2**r,2)
def masks(r):return [m for m in cols(r) if m!=3]
@lru_cache(None)
def V(r,x):
    y=x*(r//len(x)+2)
    ids=[int(y[i:i+r],2) for i in range(len(x))]
    return tuple(sum((j&m)==m for j in ids) for m in cols(r))
def diff(k,r,x):
    return [b-a for a,b in zip(V(r,x),V(r,rule(k,x)))]
def rank(rows):
    piv={}
    for row in rows:
        w=list(row)
        for j,q in enumerate(w):
            if q==0:continue
            if j not in piv:
                piv[j]=w
                break
            v=piv[j];w[:]=[u*v[j]-q*t for u,t in zip(w,v)]
            g=gcd(*w)
            if g>1:w[:]=[u//g for u in w]
    return len(piv)
def algebra(k,r):
    # Boolean polynomial of the change, then collect coefficients by cyclic translation
    n=r+2;result={}
    for x in words(n):
        out=int(rule(k,x)[1:-1],2);ox=int(x[1:-1],2)
        val=[int(m&out==m)-int(m&ox==m) for m in cols(r)]
        result[int(x,2)]=val
    for j in range(n):
        for a in range(2**n):
            if a>>j&1:result[a]=[u-v for u,v in zip(result[a],result[a^(1<<j)])]
    merged={}
    for a,row in result.items():
        b=a//(a&-a) if a else 0
        merged[b]=[u+v for u,v in zip(merged.get(b,[0]*len(row)),row)]
    return rank(merged.values()), all(v[0]==v[1] for v in merged.values())
@lru_cache(None)
def samples(n):
    return [x for x in words(n) if 4*S(x)==n and all(x<=x[i:]+x[:i] for i in range(1,n))]
def classification(k,r):
    full,pres=algebra(k,r)
    acc=[];ranks=[]
    for n in (4,8,12):
        acc.extend(diff(k,r,x) for x in samples(n))
        ranks.append(rank(acc))
    cutoff=next((4*i for i,w in enumerate([0]+ranks) if w==full),None)
    return dict(rule=k,r=r,run=pres,full=full,ranks=ranks,cutoff=cutoff)
def classes():
    rows=read('classes.json')
    need(len(rows)==3*256)
    for i,row in enumerate(rows):need(row==classification(i//3,i%3+2))
    return rows
def query(k,r):
    if type(k)!=int or not 0<=k<256 or type(r)!=int or not 2<=r<=4:raise ValueError('unsupported')
    rec=read('classes.json')[3*k+r-2]
    need(rec==classification(k,r))
    return rec
def fill(r,x):
    return tuple(Q(y,len(x)) for m,y in zip(cols(r),V(r,x)) if m!=3)
def combine(*pairs):
    return tuple(sum(a*y for (a,x),y in zip(pairs,l)) for l in zip(*(x for a,x in pairs)))
def key(x):
    s=next((z for z in x if z),None)
    if s is None:return ''
    return ','.join(str(t if s>0 else -t) for t in x)
def parse(s):return tuple(Q(x) for x in s.split(','))
def directions(r,mode):
    # Enumerate words and test for non-repeated (r−1)-vertices directly.
    pts=[]
    for n in range(1,2**(r-1)+1):
        for x in words(n):
            v=x*(r+1)
            if len({v[i:i+r-1] for i in range(n)})==n:
                pts.append((Q(S(x),n),fill(r,x)))
    pts=sorted(set(pts));a=fill(r,'0');b=fill(r,'01');D=set()
    if mode=='anchored':
        for t,p in pts:D.add(key(combine((1,p),(2*t-1,a),(-2*t,b))))
    elif mode=='best':
        for (s,p),(t,q) in combinations(pts,2):
            if s==t:D.add(key(combine((Q(1,2),p),(Q(-1,2),q))))
        for (s,p),(t,q),(u,v) in combinations(pts,3):
            if s<t<u:D.add(key(combine(((u-t)/(2*(u-s)),p),(-Q(1,2),q),((t-s)/(2*(u-s)),v))))
    else:raise ValueError('mode')
    D.discard('')
    return D
def primal(k,r,c,limit):
    # Every cyclic word corresponds to a closed walk. Compute the maximal signed
    # sum for each start vertex, current vertex and number of 10 transitions.
    m=2**(r+1);d=lcm(*(z.denominator for z in c))
    v=[int(z*d) for z in c]
    need((sum(map(abs,v))+d)*limit < 2**57)
    neg=-2**60;nc=limit//4
    def weight(e):
        x=format(e,'0%db'%(r+2))
        b=int(rule(k,x)[1:-1],2);a=int(x[1:-1],2)
        return sum(q*(int(b&j==j)-int(a&j==j)) for q,j in zip(v,masks(r)))
    W=np.array([weight(z) for z in range(m*2)],dtype=np.int64)
    vertex=np.arange(m)
    for sign in [1,-1]:
        A=np.full((m,m,nc+1),neg,dtype=np.int64)
        A[vertex,vertex,0]=0
        for l in range(1,limit+1):
            # Edge e ends at e modulo m. The transition 10 increment depends only on that target.
            B=np.maximum(A[:,vertex//2,:]+sign*W[None,:m,None],A[:,vertex//2+m//2,:]+sign*W[None,m:,None])
            B[:,2::4,1:]=B[:,2::4,:-1].copy()
            B[:,2::4,0]=neg
            A=B
            if l%4==0:need(int(A[vertex,vertex,l//4].max())<=d*l)
def accept(rec):
    k,r,mode,L=(rec[t] for t in ('rule','r','mode','limit'))
    need(k in range(256) and 2<=r<=4 and L==36*r and algebra(k,r)[1])
    D=directions(r,mode)
    need(D and set(rec['upper'])==D)
    C=Q(rec['constant']);need(C>0)
    c=tuple(map(Q,rec['witness']));need(len(c)==len(masks(r)))
    need(rec['tight'] in D and sum(x*y for x,y in zip(c,parse(rec['tight'])))==C)
    @lru_cache(None)
    def defect(x):
        need(set(x)<=set('01') and 1<=len(x)<=L and 4*S(x)==len(x))
        return combine((1,fill(r,rule(k,x))),(-1,fill(r,x)))
    for name,pairs in rec['upper'].items():
        need(pairs and sum(abs(Q(z)) for x,z in pairs)<=C)
        need(combine(*[(Q(z),defect(x)) for x,z in pairs])==parse(name))
    primal(k,r,c,L)
def countvec(r,x):
    z=x*(r+1)
    return Counter(z[i:i+r] for i in range(len(x)))
def pad(r,z):
    # Test shortened seams as vector equalities, valid for every density.
    a=r-1;l=len(z);p=z+'0'*a;k=S(p)
    t=max((a+1)//2,(l+2*a-4*k+1)//2)
    W=p+'01'*t+'0'*(2*t+4*k-l-a)
    V='01'*(t+k)+'0'*(2*(t+k))
    n=len(W);need(n==len(V)==4*S(V)==4*S(W))
    need(n<=2*(l+2*a+1))
    need(countvec(r,W)+countvec(r,'0'*(len(p)-2*k))+countvec(r,'01'*k)==countvec(r,V)+countvec(r,p))
    for x in (W,V):
        for _ in range(n//2):x=rule(14,x)
        need(x in {s*(n//4) for s in ('0011','0110','1001','1100')})
def padding():
    import random
    rng=random.Random(846123)
    tot=0
    for r in range(2,9):
        for l in (r-1,2*r-1,5*r-1):
            probes=list(words(l)) if l<=8 else [''.join(rng.choices('01',k=l)) for _ in range(32)]+['0'*l,'1'*l,('10'*l)[:l]]
            for z in probes:pad(r,z);tot+=1
    for n in [4,8,12]:
        for x in samples(n):
            for _ in range(4):
                x=rule(14,x)
                need(n//4<=x.count('1')<=n//2)
    return tot
def main():
    if len(sys.argv)==4 and sys.argv[1]=='query':
        print(json.dumps(query(*map(int,sys.argv[2:]))));return
    t=time.perf_counter_ns();rows=classes();a=time.perf_counter_ns()
    trials=read('certificates.json')
    need(len(trials)==len(set((z['rule'],z['r'],z['mode']) for z in trials)))
    rej=0
    for z in trials:
        accept(z)
        for i in range(3):
            x=copy.deepcopy(z);u=x['upper'];key0=next(iter(u))
            if i==0:x['witness'][0]=str(Q(x['witness'][0])+100000)
            elif i==1:u[key0][0][1]=str(Q(u[key0][0][1])+100000)
            else:del u[key0]
            try:accept(x)
            except ValueError:rej+=1
            else:raise ValueError('accepted corruption')
    b=time.perf_counter_ns()
    p=padding()
    print(json.dumps(dict(classes=len(rows),certificates=len(trials),rejected=rej,padding=p,classification_ns=a-t,lp_ns=b-a,padding_ns=time.perf_counter_ns()-b,peak_kib=resource.getrusage(0).ru_maxrss)))
if __name__=='__main__':main()
