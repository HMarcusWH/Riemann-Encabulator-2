"""Independent Bernoulli polynomial, finite sum and tail replay."""
from fractions import Fraction as Q
from math import ceil, floor, factorial, comb

# Classical Bernoulli numbers through B16, with B1=-1/2.
B = [1,Q(-1,2),Q(1,6),0,Q(-1,30),0,Q(1,42),0,Q(-1,30),0,Q(5,66),
     0,Q(-691,2730),0,Q(7,6),0,Q(-3617,510)]


def need(v):
    if not v:
        raise ValueError("invalid expansion or tail")


def nat(k,lo,hi):
    need(type(k) is int and lo<=k<=hi)
    return k


def shape(x,keys):
    need(type(x) is dict and set(x)==set(keys.split()))


def correction(x,j,left):
    t = x%1
    if left and not t:
        t = Q(1)
    return sum(comb(j,k)*B[k]*t**(j-k) for k in range(j+1))*(-1)**j/factorial(j)


def periodic(g):
    need(g["periodic"]=="B2k(frac(x))/(2k)!")


def type_i(g,l,n,r):
    periodic(g)
    u,t = l.q(g["u"]),nat(g["tail"],5,4096)
    need(n==1 and 1<=u<=4096)
    l.charge((floor(u)+t)*128)
    lu,lt = l.log(u,128),l.log(Q(t),128)

    def series(stop):
        return r.add(r.pt(0),*(r.scale(l.log(Q(i),128),u/i-1) for i in range(2,stop+1)))

    def area(x,h):
        return r.add(r.scale(r.mul(h,h),u/2),r.scale(h,-x),r.pt(x-1))

    s = series(floor(u))
    # Boundary value and outward derivative correction at the integer cut.
    end = r.scale(lt,(u/t-1)/2)
    slope = r.add(r.pt((u/t**2-Q(1,t)-u+1)/12),r.scale(lt,-u/(12*t*t)))
    trunc = r.sub(r.add(area(t,lt),end,slope),series(t))
    cost = r.hi((t+u*(lt[1]-1))/(12*t*t))
    bg = r.sub(r.add(area(u,lu),r.pt((1-u)/12)),r.add(trunc,r.sym(cost)))
    factor = correction(u,2,False)
    endpoint = r.scale(lu,-factor/u)
    eligible = lu[0]>=Q(3,2)
    err = r.hi((2*lu[1]+(0 if eligible else 3))/(12*u))
    need(s[0]-bg[1]<=err and s[1]-bg[0]>=-err)
    out = dict(sum=r.enc(s,l),background=r.enc(bg,l),remainder=[str(-err),str(err)],short_eligible=eligible)
    w = dict(periodic=str(factor),endpoint=r.enc(endpoint,l),truncated=r.enc(trunc,l),
             tail_cost=str(cost),lower_derivative=str(u-1))
    return out,w,"enclosed"


def em(g,l):
    r = l.helper("range")
    n = nat(g["order"],1,8)
    l.charge(128*n*n)
    if g["op"]=="type_i":
        return type_i(g,l,n,r)
    a,b = l.pair(g["bounds"])
    k = 2*n
    coefficient = (b-a)*abs(B[k])/factorial(k)
    if g["op"]=="remainder":
        periodic(g)
        d = l.q(g["derivative_bound"])
        need(d>=0)
        e = coefficient*d
        return (dict(remainder=[str(-e),str(e)]),dict(absolute=str(e),derivative_order=k),
                "enclosed" if e else "exact")
    need(g["derivatives"]=="symbolic")
    f = g["summand"]
    count = nat(floor(b)-ceil(a)+1,0,4096)
    l.charge(128*count+16*n**3)
    if f["kind"]=="polynomial":
        shape(f,"kind coefficients")
        need(type(f["coefficients"]) is list and 1<=len(f["coefficients"])<=33)
        cs = list(map(l.q,f["coefficients"]))
        derivatives = [cs]
        for j in range(k):
            derivatives.append([i*c for i,c in enumerate(derivatives[-1]) if i])

        def evaluate(cs,x):
            v = Q(0)
            for c in reversed(cs):
                v = v*x+c
            return v

        def primitive(x):
            return r.pt(evaluate([0]+[v/(i+1) for i,v in enumerate(cs)],x))

        def derivative(x,j):
            return r.pt(evaluate(derivatives[j],x))

        bound = evaluate(list(map(abs,derivatives[k])),max(abs(a),abs(b)))
    else:
        shape(f,"kind shift")
        h = l.q(f["shift"])
        need(f["kind"]=="shifted_log" and a+h>0)

        def primitive(x):
            return r.scale(r.add(l.log(x+h,128),r.pt(-1)),x+h)

        def derivative(x,j):
            return r.pt((-1)**(j-1)*factorial(j-1)/(x+h)**j) if j else l.log(x+h,128)

        bound = factorial(k-1)/(a+h)**k
    area = r.sub(primitive(b),primitive(a))
    terms = [r.sub(r.scale(derivative(b,j-1),correction(b,j,False)),
                   r.scale(derivative(a,j-1),correction(a,j,True))) for j in range(1,k+1)]
    direct = r.add(r.pt(0),*(derivative(Q(j),0) for j in range(ceil(a),floor(b)+1)))
    expansion = r.add(area,*terms)
    error = coefficient*bound
    residual = r.sub(direct,expansion)
    need(residual[0]<=error and residual[1]>=-error)
    out = dict(integral=r.enc(area,l),endpoint=r.enc(terms[0],l),sum=r.enc(direct,l),
               corrections=[r.enc(v,l) for v in terms[1:]],derivative_bound=str(bound),
               remainder=[str(-error),str(error)])
    w = dict(expansion=r.enc(expansion,l),count=count,residual=r.enc(residual,l),inclusion="both")
    return out,w,"exact" if direct[0]==direct[1] else "enclosed"


def merge(g,l):
    a,b = l.pair(g["domain"])
    ps,ms,cs = g["parts"],g["multiplicities"],g["coefficients"]
    n = len(ps)
    need(all(type(v) is list and len(v)==n for v in (ps,ms,cs)) and 1<=n<=256 and a<b)
    l.charge(128*n+n*n)
    groups,bounds = {},{}
    cost = Q(0)
    for p,m,c in zip(ps,ms,cs):
        shape(p,"domain upper quantity")
        x,y = l.pair(p["domain"])
        u = l.q(p["upper"])
        need(a<=x<y<=b and u>=0)
        coeff = nat(m,1,65536)*l.q(c)
        bounds[x,y] = bounds.get((x,y),0)+m
        if p["quantity"] is None:
            cost += abs(coeff)*u
        else:
            q = l.q(p["quantity"])
            need(abs(q)<=u)
            groups[x,y,u,q] = groups.get((x,y,u,q),0)+coeff
    coverage = []
    for (x,y),count in sorted(bounds.items()):
        need(x==a)
        coverage.append(dict(domain=[str(x),str(y)],count=count))
        a = y
    need(a==b)
    cost += sum(abs(c)*u for (_,_,u,_),c in groups.items())
    return dict(coverage=coverage,upper=str(cost)),dict(signed_groups=len(groups),partition="half_open"),"exact"


def evaluate(g,l):
    if g["kind"]=="series.euler_maclaurin":
        return em(g,l)
    op = g["op"]
    if op=="merge":
        return merge(g,l)
    n = nat(g["threshold"],0,4096)
    l.charge(64)
    if op=="geometric":
        a,r = l.q(g["first"]),l.q(g["ratio"])
        need(a>=0 and 0<=r<1)
        value = a/(1-r)
        w = dict(first_index=n,first=str(a))
    elif op=="factorial":
        z = abs(l.q(g["argument"]))
        need(z<=512 and z.denominator.bit_length()<=128)
        k = n
        while z>=k+1:
            k += 1
        l.charge(8*(k+1))
        r = z/(k+1)
        need(g["ratio"]=="advance" or (k==n and l.q(g["ratio"])==r))
        first = z**k/factorial(k)
        retained = sum((z**i/factorial(i) for i in range(n,k)),Q(0))
        w = dict(first=str(first),retained=str(retained),ratio=str(r),start=k)
        value = retained+first/(1-r)
    else:
        f = g["function"]
        shape(f,"kind exponent coefficient")
        p,c = nat(f["exponent"],2,128),l.q(f["coefficient"])
        need(f["kind"]=="inverse_power" and n and c>=0 and g["monotone"]=="decreasing"
             and g["inclusion"] in ("inclusive","exclusive"))
        area = c/(p-1)/n**(p-1)
        edge = c/n**p if g["inclusion"]=="inclusive" else Q(0)
        w = dict(endpoint=str(edge),integral=str(area))
        value = area+edge
    return dict(upper=str(value)),w,"exact"
