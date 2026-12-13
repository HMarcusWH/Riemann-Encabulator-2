"""Separate generator process, independent of solver and checker."""
from common import write,Path,sys
from random import Random
from math import prod

def primes(n=30000):
    mask=[True]*n
    for p in range(2,n):
        if mask[p]:
            yield p
            for j in range(p*p,n,p):mask[j]=False

def local(rng,r):
    # Conjugate diag(1,r) by two random elementary shears in GL(2,Z).
    u,v=[rng.choice([-1,1])*rng.randint(2,97) for _ in range(2)]
    a,b,c,d=1+u*v,u,v,1
    if rng.randrange(2):a,b,c,d=c,d,a,b
    s=a*d-b*c
    alpha,beta=rng.randint(1,3),rng.randint(1,3)
    z=[s*(a*d-r*b*c),s*a*b*(r-1),s*c*d*(1-r),s*(r*a*d-b*c),
       s*(alpha*d-beta*c),s*(beta*a-alpha*b),a+b,c+d]
    return z,alpha+beta*r**31

def generate(seed):
    rng=Random(seed)
    public={}; held={}
    pool=list(primes())
    for m in (32,64,96,128,256,512,1024,2048):
        p,q=rng.sample(pool[:5],2)
        recipes=[
          ('shared',[p]*m,m+1),
          ('changed',[p]*(m-1)+[q],2*m),
          ('balanced',[p,q]*(m//2),(m//2+1)**2),
          ('resonant',[p,p*p]*(m//2),1+3*m//2),
          ('distinct',rng.sample(pool,m),2**m)]
        for name,rs,rank in recipes:
            rng.shuffle(rs)
            cid=f'{rng.getrandbits(64):016x}'
            records,contributions=zip(*(local(rng,r) for r in rs))
            public[cid]=records
            held[cid]=dict(label=name,m=m,rank=rank,value=hex(prod(contributions)))
    assert len(public)==40
    return public,held

if __name__=='__main__':
    dest=Path(sys.argv[1])
    x,y=generate(int(sys.argv[2],16))
    write(dest/'public.json.gz',x)
    write(dest/'sealed.json.gz',y)
