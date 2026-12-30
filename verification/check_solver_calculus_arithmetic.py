"""Reconstruct the character, support, normalization and quantifier order."""
from fractions import Fraction as Q
from math import gcd,isqrt

WEIGHT = "Lambda(nu)*(1-Legendre(nu,d))"


def need(ok):
    if not ok:
        raise ValueError("arithmetic specialization or hypothesis mismatch")


def allowed(d):
    need(type(d) is int and 2<=d<=2_000_000 and d%18480==9239 and gcd(d,18480)==1 and
         d%8==7 and all(d%k for k in range(2,isqrt(d)+1)))
    return d


def stream(n):
    # Re-factor each small integer without the segmented producer sieve.
    if n <= 1024:
        for i in range(2,n+1):
            p = next((k for k in range(2,isqrt(i)+1) if i%k==0),i)
            t = i
            while t%p==0:
                t //= p
            if t==1:
                yield i,p
        return
    import heapq
    powers = []
    mark = bytearray(n+1)
    for p in range(2,n+1):
        if not mark[p]:
            while powers and powers[0][0]<p:
                yield heapq.heappop(powers)
            yield p,p
            k = p*p
            if k<=n:
                mark[k::p] = bytes([1])*((n-k)//p+1)
            while k<=n:
                heapq.heappush(powers,(k,p))
                k *= p
    yield from sorted(powers)


def summation(g,l,r):
    named = g["weight"]==WEIGHT
    ch = g["character"]
    if named:
        d = allowed(ch["d"])
        need(ch==dict(d=d,modulus=18480,**{"class":1}) and type(ch["class"]) is int and
             g["support"]=="prime_powers" and g["endpoints"]=="closed")
    else:
        need(ch=="trivial" and g["weight"]=="Lambda" and g["support"] in ("primes","prime_powers"))
    a,b = l.pair(g["domain"])
    need(1<=a<=b<=2_000_000 and (not named or a==1))
    e = g["endpoints"]
    need(e in ("open","closed","left_closed","right_closed"))
    l.charge(int(b)+256)
    total = ramp_sum = r.pt(0)
    terms = []
    for i,p in stream(int(b)):
        if (named and i%18480!=1) or (g["support"]=="primes" and p!=i):
            continue
        if i<a or (a==i and e in ("open","right_closed")) or (b==i and e in ("open","left_closed")):
            continue
        l.charge(96)
        w = 1
        if named:
            w = {0:1,1:0,d-1:2}[pow(i,(d-1)//2,d)]
        t = r.scale(l.log(Q(p),128),w)
        total = r.add(total,t)
        if named:
            ramp_sum = r.add(ramp_sum,r.scale(t,(b-i)/(i*b)))
        terms.append((i,p,w))
    c = dict(sum=r.enc(total,l),events=len(terms),support=g["support"])
    if named:
        c.update(weighted_difference=r.enc(ramp_sum,l),prime=d)
    w = dict(stream=l.digest(terms),weight=g["weight"],endpoints=e)
    return c,w,"enclosed" if total[0]!=total[1] else "exact"


def width(value):
    return str(Q(value[1])-Q(value[0])) if type(value) is list else "0"


def normalize(g,l,r):
    x,s = l.q(g["argument"]),l.q(g["scale"])
    need(x>0)
    src = g["sum"]
    if type(src) is dict:
        need(set(src)=={"weight","support","character","domain","endpoints"} and
             src["weight"]==WEIGHT and src["domain"]==["1",str(x)] and s==x and
             g["centering"]=="Re(logDerivMean(d,18480,1))")
        body,w,state = summation(src,l,r)
        body['assessment'] = state
        phi = sum(gcd(i,18480)==1 for i in range(18480))
        finite = r.scale(r.sub(r.parse(body["weighted_difference"],l),r.scale(l.log(x,128),Q(1,phi))),x)
        symbol = dict(modulus=18480,prime=body["prime"],s="1",phi=phi,
                      formula="Re((sum_xi(logDeriv(entireL(quadTwist(xi,d)))-logDeriv(entireL(xi)))-1)/phi)")
        value = dict(offset=r.enc(finite,l),coefficient=str(-x),symbol=symbol)
        c = dict(value=value,error=width(value["offset"]),normalization="xR_d(x)",numeric=False,
                 obligations=["independent_enclosure_of_logDerivMean"])
        return c,dict(source=body,stream=w),"conditional"
    v = r.scale(r.sub(r.parse(src,l),r.parse(g["centering"],l)),s)
    value = r.enc(v,l)
    c = dict(value=value,error=width(value))
    return c,dict(sign="subtract",argument=str(x)),"exact" if v[0]==v[1] else "enclosed"


def gamma(l,r):
    # Rebuild the signed harmonic approximation from independent coefficients.
    h = sum(Q(1,j) for j in range(1,129))-Q(1,256)
    cs = [Q(1,12),Q(-1,120),Q(1,252),Q(-1,240),Q(1,132),Q(-691,32760),Q(1,12)]
    h += sum(c*Q(1,128**(2*i+2)) for i,c in enumerate(cs))
    g = r.sub((h-Q(3617,8160*128**16),h),l.log(Q(128),128))
    need(g[0]<Q(577215664901532860606512090082402431042,10**39)<g[1])
    return g


def ramp(x,l,r):
    need(1<=x<=100_000)
    n = int(x)
    l.charge(1024+n)
    y = r.pt(0)
    for i,p in stream(n):
        l.charge(96)
        y = r.add(y,r.scale(l.log(Q(p),128),(x-i)/i))
    return y,r.scale(r.sub(l.log(x,128),r.add(r.pt(1),gamma(l,r))),x)


def rate(g,l,r):
    prime = allowed(g["prime"])
    eps,k = l.q(g["epsilon"]),l.q(g["rate_constant"])
    need(eps>0 and k>=0)
    exp = 3*(Q(1,2)+eps)
    s = g["supplier"]
    inequality = dict(lhs="abs(G(Y))^3",coefficient=str(k**3),exponent=str(exp),factor="1+E_weighted(d,Y)")
    if g["weight"]==WEIGHT:
        need(s=="exists_fixed_d_K_before_late_Y" and g["onset"]=="depends_on(d,epsilon,K)"
             and g["domain"]=="eventually")
        ob = dict(name="weighted_rate",epsilon=str(eps),d=prime,rate_constant=str(k),onset=g["onset"],
                  energy="positive_part_xR_d_dx/x^2",quantifiers=s)
        return dict(inequality=inequality,obligations=[ob]),dict(weight=WEIGHT,scope="eventual"),"conditional"
    need(set(s)=={"energy","prime"} and s["prime"]==prime and g["weight"]=="synthetic")
    x,e = l.q(g["domain"]),l.q(s["energy"])
    need(x>=l.q(g["onset"])>=1 and e>=0)
    rhs = k**3*l.helper("moment").power(x,exp)*(1+e)
    v = r.sub(*ramp(x,l,r))
    ends = [abs(z)**3 for z in v]
    if v[0]<=0<=v[1]:
        ends.append(Q(0))
    lo,hi = min(ends),max(ends)
    ok = True if hi<=rhs else False if lo>rhs else None
    inequality.update(rhs=str(rhs),lhs_enclosure=r.enc((lo,hi),l),holds=ok)
    w = dict(scope="single_synthetic",G=r.enc(v,l),prime=prime)
    return dict(inequality=inequality,rhs=str(rhs),obligations=[]),w,"unresolved" if ok is None else "enclosed"


def evaluate(g,l):
    op = g["op"]
    if op!="principal":
        return {"sum":summation,"normalize":normalize,"rate":rate}[op](g,l,l.helper("range"))
    b = l.q(g["beta"])
    need(Q(1,2)<b<1 and g["weight"]==WEIGHT and g["class"]==dict(modulus=18480,d=9239,nu=1)
         and type(g["class"]["nu"]) is int and g["primes"]=="all_admissible"
         and g["quantifiers"]=="forall_beta_forall_d_eventually_x")
    ob = dict(name="PrincipalWeightedUpper",beta=str(b),primes="all_admissible",weight=WEIGHT)
    c = dict(inequality=dict(lhs="R_d(x)",direction="<=",exponent=str(b-1)),
             onset="depends_on(d,beta)",obligations=[ob])
    w = dict(energy_exponent=str(3*b-Q(3,2)),energy_factor=str(1/(2*b-1)),**{"class":g["class"]})
    return c,w,"conditional"
