"""Independent FLINT/Arb calculation using the prescribed ramp and primitive, no RE2 calls."""
import flint,json,math,sys
from flint import arb
if not __debug__:raise RuntimeError('Assertions required')
flint.ctx.prec=176
def scale():
    real=[];old=[];k={}
    for r in range(2,333):
        b=arb(r**3).log()**2
        if b<=r:real.append(r)
        else:assert b>r
        if 49*(r**3).bit_length()**2<=100*r:old.append(r)
        k[r]=int((arb(r**2).log()**4).ceil().unique_fmpz())
    return dict(first_true=min(real),first_legacy=min(old),legacy_accepts=old,
                cutoffs={i:k[i] for i in (5,289,307)},tested_levels=len(k))
def prime_powers(X):
    flags=bytearray(b'\1')*(X+1)
    flags[0:2]=b'\0\0'
    higher={}
    for p in range(2,math.isqrt(X)+1):
        if not flags[p]:continue
        flags[p*p::p]=b'\0'*((X-p*p)//p+1)
        n=p*p
        while n<=X:
            higher[n]=p
            n*=p
    for i in higher: flags[i]=1
    n=flags.find(1)
    while n!=-1:
        yield n,higher.get(n,n)
        n=flags.find(1,n+1)
def evaluate(r):
    y,x=r*r,r**3
    c=1+arb.const_euler()
    b=arb(0)
    full=arb(0);pos=arb(0)
    events=0;cells=0
    u=arb(y)
    def cell(l,h,depth=0):
        d=c-l.log();e=c-h.log()
        def f(z,w):return z*((w+1)**2+1)+b*w*w-b*b/z
        whole=f(h,e)-f(l,d)
        assert not whole<0
        # G is concave. Use the chord for positivity and endpoint tangents for negativity.
        gl=l*d-b;gh=h*e-b
        if gl>=0 and gh>=0:return whole,whole
        if gl<=0 and gh<=0 and (d<=1 or e>=1 or gl+(d-1)*(h-l)<=0 or gh+(1-e)*(h-l)<=0):
            return whole,arb(0)
        if depth==21:return whole,arb(0).union(whole)
        m=(l+h)/2
        _,p=cell(l,m,depth+1)
        _,q=cell(m,h,depth+1)
        return whole,p+q
    for i,p in prime_powers(x):
        if i>y:
            v=arb(i);f,g=cell(u,v)
            cells+=1;full+=f;pos+=g;u=v
        lp=arb(p).log()
        c+=lp/i;b+=lp;events+=1
    if u<x:
        f,g=cell(u,arb(x));full+=f;pos+=g;cells+=1
    assert pos>0 and full>pos
    def bounds(z):
        t=z*10**15
        return [int(t.lower().floor().unique_fmpz()),int(t.upper().ceil().unique_fmpz())]
    return dict(level=r,events=events,cells=cells,full_units=bounds(full),positive_units=bounds(pos),
        relative_reduction_percent=str(100*(1-pos/full)))
if __name__=='__main__':
    levels=[int(x) for x in sys.argv[1:]] or [28,307]
    print(json.dumps(dict(flint=flint.__version__,bits=flint.ctx.prec,scale=scale(),
        units='1e-15',windows=[evaluate(r) for r in levels]),indent=2))
