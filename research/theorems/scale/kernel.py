"""Certificate builder for additive conservation, distinct algorithm from Rust."""
import itertools as it, json
from fractions import Fraction as Q
from functools import lru_cache
def words(n):return it.product((0,1),repeat=n)
def gate(r,x):return (r>>(4*x[0]+2*x[1]+x[2]))&1
def act(r,x):
    w=x[-1:]+x+x[:1]
    return tuple(gate(r,w[i:i+3]) for i in range(len(x)))
def phi(x):
    a,b,c=x[:3];return a,a*b,a*c,a*b*c
def score(x,v):
    s=x*3
    return sum(dot(v,phi(s[i:i+3])) for i in range(len(x)))
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def build(r,k,v):
    d=k+1
    def f(x):return dot(phi(x+(0,0)),v)
    def flux(z):
        s=(0,)*d+z
        ans=0
        for j in range(d):
            w=s[j:j+d+1]
            y=tuple(gate(r,w[t:t+3]) for t in range(k))
            ans+=f(y)-f(w[1:k+1])
        return ans
    return [flux(z) for z in words(d)]
def affine(r):
    return all(((r>>i)&1)==(((r&1)+sum((((r>>j)&1)^(r&1)) for j in (1,2,4) if i&j))&1) for i in range(8))
def choose(K):
    valid=[i for i in range(256) if not affine(i) and not K[i,1] and len(K[i,2])==1]
    for a,b in it.combinations(valid,2):
        if K[a,2]!=K[b,2]:continue
        for x in words(5):
            y=act(b,act(a,x));z=act(a,act(b,x))
            if y!=z:return dict(a=a,b=b,v=K[a,2][0],x=x,ab=y,ba=z)
    raise ValueError("no noncommuting pair")
