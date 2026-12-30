"""Replay a finite exponential sum from its terms, never from a zero list."""
from fractions import Fraction as Q


def need(v):
    if not v:
        raise ValueError("unverified domain, isolation, residue or window")


def evaluate(g,l):
    def point(v):
        need(type(v) is list and len(v)==2)
        return tuple(map(l.q,v))

    def wire(p):
        return list(map(str,p))

    tr = g["transform"]
    need(set(tr)=={"terms","domain","shift","kernel"} and tr["kernel"]=="exp(-su)"
         and tr["domain"]==["0","infinity"])
    ts,b = tr["terms"],l.q(tr["shift"])
    n = len(ts)
    need(type(ts) is list and 1<=n<=64)
    l.charge(n*(96+n))
    table = {}
    for t in ts:
        need(set(t)=={"exponent","weight"})
        x,y = point(t["exponent"])
        z = x-b,y
        w = point(t["weight"])
        need(any(w) and z not in table)
        table[z] = w
    full = [dict(pole=wire(z),residue=wire(w)) for z,w in table.items()]
    proof = dict(partial_fractions=full,shift=str(b),domain="Re(s)>max(rate-shift)")
    if g["op"]=="landau":
        rule = g["window_rule"]
        need(set(rule)=={"theta","c","L","quantifiers","majorant"})
        t,c,end = l.q(rule["theta"])-b,l.q(rule["c"]),l.q(rule["L"])
        need(0<t<1 and 0<c<end and rule["quantifiers"]=="every_eta>0,every_U0,exists_U>=U0"
             and rule["majorant"]=="integrable_nonnegative_dominates")
        norm = sum(abs(a)+abs(d) for a,d in table.values())
        need(g["growth"]==dict(bound=str(norm),exponent="2"))
        for (x,y),(a,d) in table.items():
            need(x<=2 and table.get((x,-y))==(a,-d) and (y or x<=0 or (a>0 and not d)))
        need(g["pole_data"]==[p for p in full if Q(p["pole"][0])>0])
        conflict = [wire(z) for z in table if z[0]>t]
        need(conflict)
        proof.update(theta=str(t),delta=str((end-c)/c),measurable="finite_exponential_sum")
        ob = dict(name="WindowHypU",theta=str(t),delta=proof["delta"],source=tr,
                  bound="integral_R_exp(-theta*u)<=exp(eta*U)",rule=rule)
        return dict(implication="incompatible_with_window",conflicting_poles=conflict,obligations=[ob]),proof,"conditional"
    detect = g["op"]=="detect"
    disc = g["neighborhood" if detect else "region"]
    need(set(disc)=={"center","radius"})
    z = x,y = point(disc["center"])
    r = l.q(disc["radius"])
    need(r>0)
    if detect:
        w = wire(table.pop(z))
        need(g["isolation"]=="all_denominators" and g["series"]==dict(principal=[w],radius=str(r)))
        c = dict(witness=dict(pole=wire(z),residue=w,order=1))
    else:
        need(g["coverage"]==full and g["hypotheses"]=="rational_extension")
        c = dict(implication="holomorphic_on_closed_disc",region=disc,obligations=[])
    gaps = [(x-u)**2+(y-v)**2-r*r for u,v in table]
    need(all(gap>0 for gap in gaps))
    return c,dict(proof,squared_gaps=list(map(str,gaps))),"exact"
