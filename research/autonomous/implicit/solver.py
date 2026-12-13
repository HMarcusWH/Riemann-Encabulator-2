"""Public data only. No family selection, size table or generator imports."""
from collections import Counter,defaultdict
from math import isqrt,prod
from ctypes import CDLL,POINTER,c_size_t,c_int64,c_uint8,c_int
from array import array
from time import perf_counter_ns as now
import check

def load(lib):
    global native
    native=CDLL(str(lib)).local
    native.argtypes=[c_size_t,POINTER(c_int64),POINTER(c_int64),c_uint8]
    native.restype=c_int

def extract(records,engine):
    n=len(records)
    if engine=='python':
        return [(a+d,a*d-b*c,h*x+j*y,h*(a*x+b*y)+j*(c*x+d*y)) for a,b,c,d,h,j,x,y in records]
    src=array('q',(v for z in records for v in z))
    if len(src)!=n*8:raise ValueError
    out=(c_int64*(4*n))()
    if native(n,(c_int64*(8*n)).from_buffer(src),out,int(engine=='enc')): raise OverflowError
    return list(zip(*[iter(out)]*4))

def signature(r):
    p=2
    while p*p<=r and r%p:p+=1 if p==2 else 2
    if p*p>r:return r,1
    e=0
    while r%p==0:e+=1;r//=p
    if r!=1:raise ValueError('mixed prime support')
    return p,e

def discover(records,engine):
    cache={};support={};proof=[]
    for t,d,s0,s1 in extract(records,engine):
        disc=t*t-4*d
        if disc<=0:raise ValueError('non-simple or complex roots')
        gap=isqrt(disc)
        if gap*gap!=disc or t-gap!=2:raise ValueError('requires roots 1 and integer r>1')
        r=1+gap
        if r not in cache:cache[r]=signature(r)
        p,e=cache[r]
        v,rem=divmod(s1-s0,gap)
        u=s0-v
        if rem or min(u,v)<=0:raise ValueError('unsupported local response')
        proof.append((p,e,u,v))
        mask=support.get(p,1)
        support[p]=mask|(mask<<e)
    if any(bits&(bits+1) for bits in support.values()):raise ValueError('gapped support')
    return proof,prod(bits.bit_count() for bits in support.values())

def mul(x,y):
    a=[0]*(len(x)+len(y)-1)
    for i,v in enumerate(x):
        for j,w in enumerate(y):a[i+j]+=v*w
    return a

def poly(counts):
    # P = product f_i^n_i. Build the short polynomials D,N with D P' = N P.
    D,N=[1],[]
    degree=0;constant=1
    for (e,u,v),n in counts.items():
        f=[u]+[0]*(e-1)+[v]
        add=[0]*(e-1)+[d*n*e*v for d in D]
        N=[a+b for a,b in zip(mul(N,f),add)]
        D=mul(D,f)
        degree+=e*n
        constant*=u**n
    coeff=[constant]
    for j in range(1,degree+1):
        num=sum((N[i]-(j-1-i)*D[i+1])*coeff[j-1-i] for i in range(min(j,len(N))))
        z,r=divmod(num,j*D[0])
        if r:raise ArithmeticError
        coeff.append(z)
    return coeff

def initialize(proof,kind):
    if kind=='contract':return proof
    if kind=='group':return Counter(proof)
    groups=defaultdict(Counter)
    for p,e,u,v in proof:groups[p][e,u,v]+=1
    return {p:poly(counts) for p,counts in groups.items()}

def horner(c,x):
    acc=0
    for a in reversed(c):acc=acc*x+a
    return acc

def balanced(values):
    a=list(values)
    while len(a)>1:
        a=[a[i]*a[i+1] for i in range(0,len(a)-1,2)]+(a[-1:] if len(a)%2 else [])
    return a[0]

def query(state,kind,t=31):
    if kind=='contract':return balanced(u+v*p**(e*t) for p,e,u,v in state)
    if kind=='group':return balanced((u+v*p**(e*t))**n for (p,e,u,v),n in state.items())
    return balanced(horner(c,p**t) for p,c in state.items())

def solve(records,engine,kind):
    t0=now()
    proof,rank=discover(records,engine)
    t1=now()
    state=initialize(proof,kind)
    t2=now()
    answer=query(state,kind)
    t3=now()
    if not check.verify(records,proof,rank,answer):raise ArithmeticError('check failed')
    t4=now()
    return proof,rank,answer,(t1-t0,t2-t1,t3-t2,t4-t3,t4-t0)
