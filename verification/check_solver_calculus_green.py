"""Independent differential kernels, divisor lists and finite field bounds."""
from fractions import Fraction as Q
from math import comb,factorial,isqrt


def need(v):
    if not v:
        raise ValueError("unverified Green quotient or divisor split")


def shape(x,keys):
    need(type(x) is dict and set(x)==set(keys.split()))


def product(a,b):
    v = [Q(0)]*(len(a)+len(b)-1)
    for i,x in enumerate(a):
        for j,y in enumerate(b):
            v[i+j] += x*y
    return v


def kernel(g,l,j,r):
    s,p = l.q(g["argument"]),g["precision_bits"]
    need(type(p) is int and 1<=p<=512)
    l.charge(512+j*j*64)
    rows = l.witness["polynomials"]
    need(type(rows) is list and len(rows)==2)
    num = [Q(0)]*(2*j)
    jet = [Q(0)]*(2*j)
    v = r.pt(0)
    for row,h in zip(rows,[Q(1,2),Q(-1,2)]):
        need(type(row) is list and len(row)==j)
        cs = list(map(l.q,row))
        # Clear (p-1/2)^j(p+1/2)^j in the Laplace transform.
        for k,a in enumerate(cs):
            term = [factorial(k)*a]
            for _ in range(j-k-1):
                term = product(term,[-h,1])
            for _ in range(j):
                term = product(term,[h,1])
            for i,b in enumerate(term):
                num[i] += b
            for i in range(k,2*j):
                jet[i] += comb(i,k)*factorial(k)*a*h**(i-k)
        if s>=0:
            ex = l.helper("moment").exponential(h*s)
            v = r.add(v,r.scale(ex,sum(a*s**i for i,a in enumerate(cs))))
    need(num==[1]+[0]*(2*j-1) and jet==[0]*(2*j-1)+[1])
    out = l.dyadic(*v,p) if v[0]!=v[1] else str(v[0])
    a,b = r.parse(out,l)
    return (dict(value=out,error=str(b-a),right_derivatives=list(map(str,jet))),
            dict(causal=True,polynomials=rows,denominator="(p^2-1/4)^j"),"exact" if a==b else "enclosed")


def difference(source,bg,j,l):
    for x in (source,bg):
        shape(x,"plus minus")
    out = {}
    for key in ("plus","minus"):
        a,b = source[key],bg[key]
        need(type(a) is list and type(b) is list and 1<=len(a)<=33 and 1<=len(b)<=j+2)
        cs = [(l.q(a[i]) if i<len(a) else 0)-(l.q(b[i]) if i<len(b) else 0)
              for i in range(max(len(a),len(b)))]
        while len(cs)>1 and not cs[-1]:
            cs.pop()
        out[key] = list(map(str,cs))
    return out


def project(s,bg,j,h,l,r):
    l.charge(1024)
    d = difference(s,bg,j,l)
    a,b = l.pair(h)
    t = max(abs(a),abs(b))
    cost = Q(0)
    for key,x in [("minus",-a),("plus",b)]:
        v = sum(abs(Q(u))*t**k for k,u in enumerate(d[key]))
        if v:
            cost += v*l.helper("moment").exponential(x/2)[1]
    return r.hi(cost*(b-a)),d


def mobius(n):
    v = 1
    k = 2
    while k*k<=n:
        if n%k==0:
            n //= k
            if n%k==0:
                return 0
            v *= -1
        k += 1
    return -v if n>1 else v


def cutoff(a,j):
    t = a**(4*j-1)
    low,high = 0,int(a)+1
    while high-low>1:
        k = (high+low)//2
        if k**(4*j)>t:
            high = k
        else:
            low = k
    return low


def split(g,j,l,r):
    src = g["source"]
    shape(src,"kind at")
    n = src["at"]
    a,x = l.pair(g["horizon"])
    need(type(n) is int and 2<=n<=100000 and src["kind"]=="von_mangoldt" and
         2<=a<n<=x and l.log(x,128)[0]>=4)
    cap = cutoff(a,j)
    l.charge(128+n*16)
    ds = sorted({i for k in range(1,isqrt(n)+1) if n%k==0 for i in (k,n//k)})
    need(g["cutoff"]==cap and type(g["cutoff"]) is int and g["divisors"]==ds and
         all(type(k) is int for k in g["divisors"]))
    w = [[d,mobius(d),n//d] for d in ds]
    short = long = r.pt(0)
    for d,mu,k in w:
        term = r.scale(l.log(Q(k),128),mu)
        if d<=cap:
            short = r.add(short,term)
        else:
            long = r.add(long,term)
    # Lambda is nonzero exactly when a single prime divides n.
    primes = [d for d in ds if d>1 and not any(d%k==0 for k in ds if 1<k<d)]
    local = l.log(Q(primes[0]),128) if len(primes)==1 else r.pt(0)
    a,b = r.sub(local,r.add(short,long))
    need(a<=0<=b)
    c = dict(local=r.enc(local,l),short=r.enc(short,l),long=r.enc(long,l))
    projected = [r.parse(value,l) for value in c.values()]
    c["error"] = str(sum(hi-lo for lo,hi in projected))
    return c,dict(terms=w,left="strict",short_end="inclusive",alpha=str(Q(1,4*j))),"enclosed"


def evaluate(g,l):
    j,op = g["order"],g["op"]
    need(type(j) is int and 1<=j<=16)
    r = l.helper("range")
    if g.get("source",{}).get("kind")=="literalG-v1":
        return cubic(g,l,j,r)
    if op=="kernel":
        return kernel(g,l,j,r)
    if op=="split":
        return split(g,j,l,r)
    s,b,h = g["source"],g["background"],g["horizon"]
    if op=="project":
        need(g["residual"]=="reconstruct")
        v,d = project(s,b,j,h,l,r)
        c = dict(upper=str(v),error="0",optimal=not v)
        return c,dict(residual=d,measure="dt",degree_cap=j+1),"enclosed" if v else "exact"
    for t in (s,g["costs"]):
        shape(t,"local short")
    shape(b,"local short long")
    need(g["split"]==dict(horizon=h,order=j,identity="long=local-short") and type(g["split"]["order"]) is int)
    total,w = Q(0),{}
    for k in ("short","local"):
        cost = l.q(g["costs"][k])
        v,d = project(s[k],b[k],j,h,l,r)
        need(cost>=v)
        total += cost
        w[k] = dict(upper=str(v),residual=d)
    need(b["long"]==difference(b["local"],b["short"],j,l))
    w["long"] = difference(s["local"],s["short"],32,l)
    return dict(long_upper=str(total),obligations=[],optimal=not total),w,"enclosed"


def root(x,up):
    h = 2**96
    d = isqrt(int(x*h*h))
    need(Q(d*d,h*h)<=x<Q((d+1)**2,h*h))
    return Q(d+int(up and Q(d*d,h*h)<x),h)


def direct(lo,x,cap,l,r):
    need(x<=4096)
    l.charge(x*(256+cap))
    # Enumerate k at fixed m, then collect each signed coefficient at m*k.
    bins = [r.pt(0)]*x
    terms = 0
    for d in range(1,cap+1):
        mu = mobius(d)
        if not mu:
            continue
        for n in range((lo//d+1)*d,x,d):
            bins[n] = r.add(bins[n],r.scale(l.log(Q(n,d),128),mu))
            terms += 1
    a = b = r.pt(0)
    upper = Q(0)
    for n in range(lo,x):
        a,b = r.add(a,r.scale(bins[n],Q(1,n))),r.add(b,bins[n])
        peak = max(abs(u) for z in (n,n+1) for u in r.sub(r.scale(a,z),b))
        upper += r.hi(peak*l.log(Q(n+1,n),128)[1]/root(Q(n),False))
    return upper,dict(method="direct_cells",cells=x-lo,terms=terms,background="0")


def finite_tail(y,x,lo,cap,l,r):
    need(l.helper("green_identity").finite())
    need(y<=lo and l.log(Q(y,cap),128)[0]>Q(3,2))
    l.charge(128*cap)
    mu = [mobius(d) for d in range(1,cap+1)]
    active = [d for d,z in enumerate(mu,1) if z]
    num = sum(d*(3*l.log(Q(y,d),128)[1]+2) for d in active)
    upper = r.hi(num/(27*y*root(Q(y),False)))
    return upper,dict(method="finite_bernoulli",squarefree=len(active),T=x,
        affine="I_T(u)+f_u(T)/2+(f'_u(T)-f'_u(1))/12-sum_{k<=T}f_u(k)",
        short_background="sum_mu*(I_u(u)-(u-1)/12-affine-history)/sqrt(x)",
        history_through=lo,endpoint="-B2(frac(u))*log(u)/(2u)",
        tail="integral[u,T](B2(frac(v))*f''_u(v)/2)",factor_bound="1/12",
        integrated=["1/9","2/3"],mu=l.digest(mu))


def quotient(window,full,method,l):
    r = l.helper("range")
    y,x = window["Y"],window["X"]
    low,high = l.log(Q(x),128)
    a,b = x/high**2,x/low**2
    need(low>=4 and a>=2 and int(a)==int(b))
    lo,cap = int(a),cutoff(a,1)
    need(cap**4<=a**3<=b**3<(cap+1)**4)
    if method=="projected_cells":
        return l.helper("projection").project(window,full,a,b,low,high,lo,cap,l)
    if method=="direct_cells":
        short,proof = direct(lo,x,cap,l,r)
    else:
        need(method=="finite_bernoulli")
        short,proof = finite_tail(y,x,lo,cap,l,r)
    if lo<y:
        full = l.helper("energy").integrate_on(lo,x,l)[0]["full"]
    fl,fh = l.pair(full)
    need(fl>=0)
    local = root(2*l.log(high,128)[1]*fh,True)
    w = dict(local=str(local),short=str(short),proof=proof,full=full,energy_start=min(lo,y),M=cap,
             floor_A=lo,A=l.dyadic(a,b,96),local_background="(x*(log(x)-1-gamma)-H_A(x))/sqrt(x)",
             H_through=lo,order=1,degree_cap=2,strict_left=True,long_background="local-short")
    return local+short,w


def divisor_identity(y,x,lo,cap,l):
    """Check all possible prime counts and valuations, then factor the prefix."""
    need(y<=lo and l.log(Q(y,cap),128)[0]>Q(3,2))
    stop = x.bit_length()
    need(2**(stop-1)<=x<2**stop)
    l.charge(256+16*cap+stop*stop)
    parity, valuations = [], []
    for k in range(stop):
        # Independently sum the binomial coefficients by subset size.
        even, odd = (sum(comb(k,i) for i in range(j,k+1,2)) for j in (0,1))
        need(even-odd==int(k==0) and even+odd==2**k)
        parity.append([even,odd])
        # Each prime power dividing n contributes log(p) once.
        valuations.append(sum(1 for j in range(1,stop) if j<=k))
    mu = [mobius(d) for d in range(1,cap+1)]
    return dict(identity="mu*1=unit",through=x,left="strict",construction="squarefree_subsets_v1",
                even_odd=parity, log_identity="1*Lambda=log",prime_power_counts=valuations,
                prefix_end=cap,mu=l.digest(mu))


def cubic(g,l,j,r):
    s = g["source"]
    shape(s,"kind window")
    window = s["window"]
    n,x = window["level"],window["X"]
    need(type(n) is int and 2<=n<=400 and window==dict(level=n,Y=n*n,X=n**3)
         and j==1 and g["horizon"]==window)
    if g["op"]=="split":
        low,high = l.log(Q(x),128)
        a,b = x/high**2,x/low**2
        cap = cutoff(a,1)
        need(low>=4 and a>=2 and int(a)==int(b) and cap**4<=a**3<=b**3<(cap+1)**4)
        need(type(g["cutoff"]) is int and g["cutoff"]==cap)
        c = dict(local="Lambda",short="m<=M",long="m>M",error="0",M=cap,floor_A=int(a))
        if g["divisors"]=="squarefree_subsets_v1":
            return c,divisor_identity(n*n,x,int(a),cap,l),"exact"
        need(g["divisors"]=="all" and x<=100000)
        l.charge(x*16)
        # Factoring the individual integers is independent of the forward
        # Dirichlet inverse sieve. Inclusion-exclusion gives sum(mu)=0 on
        # every non-empty set of primes.
        mu = [mobius(i) for i in range(1,x+1)]
        return c,dict(mu=l.digest(mu),through=x,left="strict",identity="mu*1=unit"),"exact"
    project_mode = g["op"]=="project"
    args = g["residual" if project_mode else "split"]
    shape(args,"method energy full")
    need(args["energy"]=="full" and g["background"]==("local_centered" if project_mode else "local-short"))
    full = l.helper("energy").integrate(window,l)[0]["full"]
    need(full==args["full"])
    total,w = quotient(window,full,args["method"],l)
    if project_mode:
        return dict(upper=w["local"],error="0",short=w["short"],complete=str(total),optimal=False),w,"enclosed"
    need(g["costs"]==dict(local=w["local"],short=w["short"]))
    return dict(long_upper=str(total),obligations=[],optimal=False),w,"enclosed"
