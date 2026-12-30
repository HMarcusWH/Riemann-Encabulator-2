"""Replay moments and bound implications using independent rational algebra."""
from fractions import Fraction as Q
from math import comb, factorial


def need(ok):
    if not ok:
        raise ValueError("unsupported moment or inequality")


def root(n, k):
    need(n >= 0)
    if k == 1 or n <= 1:
        return n
    a, b = 0, 1 << ((n.bit_length()+k-1)//k)
    while a+1 < b:
        m = (a+b)//2
        if m**k <= n:
            a = m
        else:
            b = m
    need(a**k == n)
    return a


def power(x, exponent):
    j, k = exponent.numerator, exponent.denominator
    need(k <= 128 and abs(j) <= 256 and (x >= 0 or k%2) and (x or j >= 0))
    num = root(abs(x.numerator),k)
    return Q(-num if x < 0 else num,root(x.denominator,k))**j


def primitive(a, b, e, ledger):
    if e == -1:
        need(a > 0)
        return ledger.log(b/a,96)
    need((e >= 0 or a > 0) and (e.denominator == 1 or a >= 0))
    n = e+1
    v = (power(b,n)-power(a,n))/n
    return v,v


def exponential(x):
    need(abs(x) <= 16)
    z = abs(x)
    s = Q(1)
    for k in range(144,0,-1):
        s = 1+s*z/k
    high = s + z**145/(factorial(144)*(145-z))
    return (s,high) if x >= 0 else (1/high,1/s)


def scaled(pair, c):
    x,y = pair
    return (c*x,c*y) if c >= 0 else (c*y,c*x)


def exp_integral(a,b,e,rate,ledger):
    need(0 <= e <= 32 and e.denominator==1 and rate)
    ledger.charge(512)
    n = int(e)

    def endpoint(x,sign):
        k = sum((-1)**i * factorial(n) * x**(n-i) / (factorial(n-i)*rate**(i+1))
                for i in range(n+1))
        return scaled(exponential(rate*x), sign*k)

    lo, hi = endpoint(a,-1)
    u, v = endpoint(b,1)
    return lo+u, hi+v


def adjust(x, p, g):
    need(0 <= p <= 64)
    if g["op"] == "absolute":
        x = abs(x)
    if g["op"] == "positive":
        x = max(Q(0),x)
    if g.get("convention") == "signed_power":
        return ((x>0)-(x<0))*power(abs(x),p)
    return power(x,p)


def vector(items, lo, hi):
    need(type(items) is list and lo <= len(items) <= hi)
    return items


def factors(g, q):
    if g["op"] == "mixed":
        left,right = map(q,vector(g["powers"],2,2))
        return [(g["left"],left),(g["right"],right)]
    p = q(g["p"])
    if g["op"] == "signed":
        need((g["convention"] == "signed_power" and p>0) or (g["convention"]=="integer" and p.denominator==1))
    if g["op"] == "positive":
        need(p>=1)
    return [(g["function"],p)]


def monomial(v,q):
    need(type(v) is dict and set(v)=={"kind","coefficient","exponent"} and v["kind"]=="power")
    return q(v["coefficient"]),q(v["exponent"])


def atomic(g,a,b,ledger):
    measure, q = g["measure"], ledger.q
    need(set(measure)=={"kind","atoms","normalization"} and measure["normalization"]=="mass")
    atoms = measure["atoms"]
    need(type(atoms) is list and 0<len(atoms)<=1024)
    ledger.charge(len(atoms)*64)
    labels = set()
    terms = []
    fs = factors(g,q)
    for i, t in enumerate(atoms):
        need(type(t) is dict and set(t)=={"label","weight","x"})
        label, x = t["label"], q(t["x"])
        need(a<=x<=b and type(label) is str and 0<len(label.encode())<=64 and label not in labels)
        labels.add(label)
        y = q(t["weight"])*q(g["weight"])
        for v,p in fs:
            need(type(v) is dict)
            if v["kind"]=="observations":
                need(set(v)=={"kind","values"})
                values = vector(v["values"],len(atoms),len(atoms))
                c,e = q(values[i]),Q(0)
            else:
                c,e = monomial(v,q)
            if g["op"]=="positive":
                need(x>0 and 1<=p<=64)
                # (f_+^2 / x)^(p/2), with no separate irrational sqrt(x).
                if c<=0:
                    y = Q(0)
                elif (2*e).denominator==1:
                    y *= power(c*c*power(x,2*e-1),p/2)
                else:
                    y *= power(c,p)*power(x,e*p-p/2)
            else:
                y *= adjust(c*power(x,e),p,g)
        terms.append(y)
    return dict(moment=str(sum(terms)),measure="atomic_v1",remainder="0"),dict(terms=list(map(str,terms))),"exact"


def sign(cs,a,b):
    for u,s in ((a,1),(b,-1)):
        shifted = [sum(cs[j]*comb(j,i)*u**(j-i)*s**i for j in range(i,len(cs))) for i in range(len(cs))]
        if min(shifted)>=0:
            return 1
        if max(shifted)<=0:
            return -1
    raise ValueError("sign change needs a split")


def moment(g,ledger):
    ledger.charge(128)
    q, measure = ledger.q, g["measure"]
    if g.get("function")=={"kind":"literalG-v1"}:
        need(g["op"]=="positive" and g["p"]=="2" and measure=="dx/x" and g["weight"]=="1")
        z,_ = ledger.helper("energy").integrate(g["window"],ledger)
        a,b = ledger.pair(z["positive"])
        return (dict(moment=z["positive"],measure=measure,remainder=str(b-a)),
                dict(normalization="divide_by_sqrt_x",cells=z["cell_counts"]["cells"]),"enclosed")
    a,b = ledger.pair(g["window"])
    if type(measure) is dict and measure["kind"]=="atomic_v1":
        return atomic(g,a,b,ledger)
    e = Q({"dx":0,"dx/x":-1,"dx/x^2":-2}[measure])
    need(e==0 or a>0)
    coeff = q(g["weight"])
    rate, poly = Q(0), [Q(1)]
    for v,p in factors(g,q):
        need(type(v) is dict)
        if v["kind"] in ("polynomial","exp_poly"):
            keys = {"kind","coefficients"}
            if v["kind"]=="exp_poly":
                keys.add("rate")
                rate += q(v["rate"])*p
            need(set(v)==keys and p.denominator==1 and 0<=p<=16)
            row = list(map(q,vector(v["coefficients"],1,17)))
            if (g["op"] in ("absolute","positive") or g.get("convention")=="signed_power") and sign(row,a,b)<0:
                row = [Q(0)] if g["op"]=="positive" else [-x for x in row]
                if g.get("convention")=="signed_power":
                    coeff = -coeff
            for _ in range(int(p)):
                ledger.charge(len(row)*len(poly))
                poly = [sum(poly[i]*row[k-i] for i in range(len(poly)) if 0<=k-i<len(row))
                        for k in range(len(poly)+len(row)-1)]
        else:
            c,j = monomial(v,q)
            need(a>=0 or j==0 or (j.denominator==p.denominator==1 and
                 (g["op"]=="mixed" or g.get("convention")=="integer")))
            coeff *= adjust(c,p,g)
            e += j*p
    if g["op"]=="positive":
        need(a>0)
        e -= q(g["p"])/2
    lo = hi = Q(0)
    terms = []
    for i, k in enumerate(poly):
        if k:
            ledger.charge(64)
            pair = exp_integral(a,b,e+i,rate,ledger) if rate else primitive(a,b,e+i,ledger)
            u,v = scaled(pair,coeff*k)
            lo += u
            hi += v
            terms.append([str(coeff*k),str(e+i)])
    w = dict(terms=terms,rate=str(rate))
    if lo==hi:
        return dict(moment=str(lo),measure=measure,remainder="0"), w, "exact"
    pair = ledger.dyadic(lo,hi,96)
    return dict(moment=pair,measure=measure,remainder=str(Q(pair[1])-Q(pair[0]))), w, "enclosed"


def evaluate(g,ledger):
    if g["kind"]=="energy.moment":
        return moment(g,ledger)
    ledger.charge(96)
    q, op = ledger.q, g["op"]
    if op=="holder":
        need(g["measure"]=="unit_mass")
        a,b = map(q,vector(g["functions"],2,2))
        c,d = map(q,vector(g["bounds"],2,2))
        p = q(g["p"])
        need(c>=abs(a) and d>=abs(b) and ((p==1 and g["dual"]=="supremum") or
             (p>1 and 1/p + 1/q(g["dual"]) == 1)))
        return dict(upper=str(c*d)), dict(dual=g["dual"]), "exact"
    if op=="envelope":
        a,b = ledger.pair(g["window"])
        t = q(g["exponents"])
        if g["model"] == "strip_envelope":
            need(2 <= a < b and Q(1,2) < t < 1 and g["side"] == "positive"
                 and g["bounds"] == "exists_C(beta,sigma)")
            exponent = 2*(t-1)
            p = 1+exponent
            need(p > 0)
            ob = dict(name="absolute_strip_envelope", sigma=str(t), constant=g["bounds"], onset="2")
            upper = dict(quantity="integral_positive_G_squared_dx/x^2", coefficient="C(beta,sigma)^2",
                         primitive="x^p/p", p=str(p), endpoints=[str(a),str(b)])
            return (dict(side="positive", upper=upper, obligations=[ob]),
                    dict(integrand_power=str(exponent), numeric_constant=False), "conditional")
        c = q(g["bounds"])
        need(a>0 and t>=0 and c>=0 and (g["model"],g["side"]) in
             (("absolute_power","absolute"),("positive_power","positive")))
        lo,hi = primitive(a,b,2*t-1,ledger)
        return dict(upper=ledger.dyadic(c*c*lo,c*c*hi,96),side=g["side"]),dict(coefficient=str(c)),"enclosed"
    if op=="displacement":
        k = q(g["kappa"])
        need(g["model"]=="literal" and k>=0 and q(g["coefficient"])>0 and
             g["quantifiers"]==["fixed_coefficient","all_late_windows"] and
             g["suppliers"]==["cofinal_upper","eventual_lower"])
        return dict(implication={"displacement_at_most":str(k/3)},obligations=g["suppliers"]),dict(fixed=g["coefficient"]),"conditional"
    a,b = map(q,vector(g["bounds"],2,2))
    rel = g["relation"]
    need(op=="compare" and rel in ("lt","le") and g["quantifiers"]=="finite" and g["exponents"]==["0","0"])
    return dict(margin=str(b-a),verdict=a<b if rel=="lt" else a<=b),dict(relation=rel),"exact"
