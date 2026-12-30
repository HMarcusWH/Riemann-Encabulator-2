"""Independent finite transforms and principal-part checks over Q[i]."""
from fractions import Fraction as Q
from math import factorial

F, L, M = "exp(+izu)", "exp(-su)", "x^(s-1)"
ZERO = Q(0), Q(0)


def need(b):
    if not b:
        raise ValueError("transform, domain or germ mismatch")


def shape(v, keys):
    need(type(v) is dict and set(v) == set(keys.split()))


def seq(v, n=32):
    need(type(v) is list and 1 <= len(v) <= n)
    return v


def order(k, n=32, lo=1):
    need(type(k) is int and lo <= k <= n)
    return k


def comp(p, l):
    need(type(p) is list and len(p) == 2)
    return tuple(map(l.q, p))


def wire(c):
    return [str(x) for x in c]


def mul(x, y):
    (a,b), (c,d) = x, y
    return a*c-b*d, b*c+a*d


def sumc(values):
    re, im = ZERO
    for a,b in values:
        re += a
        im += b
    return re, im


def scale(v, t):
    return v[0]*t, v[1]*t


def phase(arg,x,l):
    shape(arg,"pi")
    r = l.q(arg["pi"])*x % 2
    need(r.denominator <= 2)
    return ((1,0),(0,1),(-1,0),(0,-1))[int(2*r)]


def real(v,l):
    a,b = v
    if a == b:
        return str(a), Q(0)
    w = l.dyadic(a,b,96)
    return w, Q(w[1])-Q(w[0])


def finish(v,e,fourier,w,l):
    if not fourier:
        val,err = real(v,l)
    elif not e:
        val,err = wire(v),0
    else:
        vals,errs = zip(*(real((x-e,x+e),l) for x in v))
        val,err = list(vals), max(errs)
    return dict(value=val,error=str(err)),w,"exact" if err == 0 else "enclosed"


def fourier_cell(cs,a,b,r,arg,l):
    # Evaluate the integrated Taylor polynomial by Horner's rule.
    shape(arg,"angular")
    freq = l.q(arg["angular"])
    t = max(abs(a),abs(b))
    z = (abs(r)+abs(freq))*t
    need(z<=16 and all(u.denominator.bit_length() <= 64 for u in (freq,r,a,b)))
    l.charge(145*len(cs)*8)
    s = ZERO
    for j in range(144 if z else 0,-1,-1):
        m = sum(c*(b**(j+i+1)-a**(j+i+1))/(j+i+1) for i,c in enumerate(cs))
        u,v = scale(mul(s,(r,freq)),Q(1,j+1))
        s = u+m,v
    mass = (b-a)*sum(abs(c)*t**i for i,c in enumerate(cs))
    return s,mass*z**145/(factorial(144)*(145-z))


def direct(g,l):
    op,f,arg = g["op"],g["function"],g["argument"]
    need(g["convention"] == {"fourier":F,"laplace":L,"mellin":M}[op])
    fourier,mellin = op=="fourier",op=="mellin"
    s = 0 if fourier else l.q(arg)
    if not fourier and g["tails"] == "integrated":
        shape(f,"kind terms")
        need((f["kind"],g["domain"]) == (("negative_log",["0","1"]) if mellin
                                          else ("exp_sum",["0","infinity"])))
        terms = seq(f["terms"],64)
        l.charge(128*len(terms))
        groups = {}
        for t in terms:
            shape(t,"rate degree weight")
            coeffs = groups.setdefault(l.q(t["rate"]), {})
            j = order(t["degree"],lo=0)
            coeffs[j] = coeffs.get(j,0) + l.q(t["weight"])
        total, contributions = Q(0), []
        for a, poly in sorted(groups.items()):
            for j, weight in sorted(poly.items()):
                if weight:
                    need(s>a)
                    coeff = weight*factorial(j)
                    value = coeff/(s-a)**(j+1)
                    total += value
                    contributions.append(dict(rate=str(a),order=j+1,coefficient=str(coeff),value=str(value)))
        w = dict(terms=contributions,jacobian="dx=-x dt" if mellin else "dt")
        return finish([total]*2,0,False,w,l)
    a,b = l.pair(g["domain"])
    need(g["tails"]=="compact" and (fourier or (a>0 if mellin else a>=0)))
    mm = l.helper("moment")
    terms,parts,err = [],[],Q(0)
    if f["kind"] == "atoms":
        shape(f,"kind atoms")
        atoms = seq(f["atoms"],256)
        l.charge(320*len(atoms))
        for t in atoms:
            shape(t,"x mass")
            x,c = l.q(t["x"]),l.q(t["mass"])
            need(a<=x<=b)
            if fourier:
                terms.append(scale(phase(arg,x,l),c))
                parts.append(wire(terms[-1]))
            else:
                y = [mm.power(x,s-1)]*2 if mellin else mm.exponential(-s*x)
                terms.append(mm.scaled(y,c))
                parts.append(real(sumc(terms),l)[0])
    else:
        shape(f,"kind pieces")
        need(f["kind"] == "piecewise")
        for t in seq(f["pieces"],64):
            shape(t,"domain coefficients rate")
            x,y = l.pair(t["domain"])
            need(a<=x<y<=b)
            a = y
            r = l.q(t["rate"])
            cs = list(map(l.q,seq(t["coefficients"],33)))
            l.charge(32*len(cs))
            if fourier:
                v,e = fourier_cell(cs,x,y,r,arg,l)
                terms.append(v)
                err += e
                parts.append(len(cs))
            else:
                r -= 0 if mellin else s
                for j,u in enumerate(cs):
                    power = Q(j)+(s-1 if mellin else 0)
                    v = mm.exp_integral(x,y,power,r,l) if r else mm.primitive(x,y,power,l)
                    terms.append(mm.scaled(v,u))
                parts.append(real(sumc(terms),l)[0])
    w = dict(pieces=parts,kernel=g["convention"],support=g["domain"])
    return finish(sumc(terms),err,fourier,w,l)


def shift(g,l):
    tr = g["transform"]
    shape(tr,"op function domain convention tails argument")
    need(g["convention"]==tr["convention"])
    h = l.q(g["shift"])
    before,_,state = direct(tr,l)
    before['assessment'] = state
    if tr["op"] == "laplace":
        need(tr["function"]["kind"]=="exp_sum" and g["domain"]==tr["domain"])
        arg = str(h+l.q(tr["argument"]))
        after,w,_ = direct(dict(tr,argument=arg),l)
        # Translation preserves pole orders. Reconstruct the surviving
        # polynomial degree from the original function at each shifted rate.
        weights = {}
        for t in tr["function"]["terms"]:
            key = l.q(t["rate"])-h, t["degree"]
            weights[key] = weights.get(key,0) + l.q(t["weight"])
        rates = sorted({a for (a,j),v in weights.items() if v})
        orders = [1+max(j for (b,j),v in weights.items() if v and b==a) for a in rates]
        return (dict(multiplier="exp(-bv)",value=after["value"],poles=list(map(str,rates)),pole_orders=orders),
                dict(before=before,shifted=w,argument=arg),"exact")
    a,b = l.pair(tr["domain"])
    u,v = l.pair(g["domain"])
    need(tr["op"]=="fourier" and before["error"]=="0" and u<=a+h<=b+h<=v)
    z = phase(tr["argument"],h,l)
    return dict(multiplier=wire(z),value=wire(mul(comp(before["value"],l),z))),dict(before=before),"exact"


def derivative(cs,k):
    return [cs[i]*factorial(i)/factorial(i-k) for i in range(k,len(cs))]


def at(cs,x):
    return sum((c*x**i for i,c in enumerate(cs)),Q(0))


def differentiate(g,l):
    need(g["convention"]==F and g["regularity"]=="classical")
    n,f,arg = order(g["order"],16),g["function"],g["argument"]
    shape(f,"kind coefficients")
    need(f["kind"]=="polynomial")
    shape(arg,"angular")
    a,b = l.pair(g["domain"])
    cs = list(map(l.q,seq(f["coefficients"],33)))
    l.charge(64*n)
    edges = [dict(left=str(at(d,a)),right=str(at(d,b))) for d in (derivative(cs,k) for k in range(n))]
    value,err = fourier_cell(derivative(cs,n),a,b,Q(0),arg,l)
    w = dict(multiplier=["0",str(-l.q(arg["angular"]))],order=n,endpoints=g["domain"])
    ans,w,state = finish(value,err,True,w,l)
    return dict(ans,boundary=edges),w,state


def series(s,l):
    shape(s,"radius principal")
    need(l.q(s["radius"])>0)
    cs = [comp(c,l) for c in seq(s["principal"])]
    need(cs[0]!=ZERO)
    return cs


def principal(cs,poly):
    # Index Laurent terms by their signed exponents, then extract the
    # surviving negative powers from the most singular through -1.
    terms = dict(enumerate(cs,-len(cs)))
    result = []
    for k in range(-len(cs),0):
        v = sumc(mul(terms.get(k-i,ZERO),z) for i,z in enumerate(poly))
        if v!=ZERO or result:
            result.append(wire(v))
    return result


def trial(g,l):
    t = g["trial"]
    if g["regularity"]=="local_germ":
        need(t=="local" and g["multiplier"]=="s^2-1/4")
        return dict(identity="local_only")
    need(g["regularity"]=="compact_C2" and g["multiplier"]=="-(z^2+1/4)")
    shape(t,"domain coefficients")
    a,b = l.pair(t["domain"])
    cs = list(map(l.q,seq(t["coefficients"],33)))
    need(all(at(derivative(cs,j),x)==0 for j in range(3) for x in (a,b)))
    primitive = [Q(0)]+[v/(i+1) for i,v in enumerate(cs)]
    mean = at(primitive,b)-at(primitive,a)
    need(mean)
    return dict(identity="compact_C2",mean=str(mean),filtered_zero=str(-mean/4))


def poles(g,l):
    op = g["op"]
    if op in ("residue","remove"):
        center = wire(comp(g["center"],l))
        p = series(g["series"],l)
        l.charge(64*len(p))
        if op=="residue":
            need(order(g["order"])==len(p))
            return dict(residue=wire(p[-1])), dict(center=center,principal=g["series"]["principal"]),"exact"
        ms = [comp(x,l) for x in seq(g["multiplier"],33)]
        need(g["orders"]==[len(p),len(ms)-1] and all(type(x) is int for x in g["orders"]))
        ps = principal(p,ms)
        return dict(principal_parts=ps,surviving=len(ps)),dict(center=center,removable=not ps),"exact"
    centers,inputs = seq(g["centers"]),seq(g["series"])
    n = len(centers)
    need(n==len(inputs))
    if op=="filter":
        w = trial(g,l)
    else:
        need(g["neighborhood"]=="disjoint_discs" and len(seq(g["orders"]))==n)
        w = dict(identity="finite_germs")
    l.charge(256*n+n*n)
    parts,discs = [],[]
    for i, t in enumerate(inputs):
        x,y = comp(centers[i],l)
        r = l.q(t["radius"])
        need(all((x-u)**2+(y-v)**2>(r+d)**2 for u,v,d in discs))
        discs.append((x,y,r))
        cs = series(t,l)
        if op=="filter":
            k = 1 if g["regularity"]=="local_germ" else -1
            poly = [(k*(x*x-y*y)-Q(1,4),2*k*x*y),(2*k*x,2*k*y),(k,0)]
            parts.append(principal(cs,poly))
        else:
            need(order(g["orders"][i])==len(cs))
            parts.append(list(map(wire,cs)))
    c = dict(principal_parts=parts,surviving=list(map(len,parts)),
             residues=[p[-1] if p else wire(ZERO) for p in parts])
    return c,dict(w,centers=centers),"exact"


def evaluate(g,l):
    if g["kind"]=="analytic.poles":
        return poles(g,l)
    return {"differentiate":differentiate,"shift":shift}.get(g["op"],direct)(g,l)
