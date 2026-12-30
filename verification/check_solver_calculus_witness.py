"""Verify first-hit minimality, both parity kernels and a common arithmetic window."""
from fractions import Fraction as Q


def need(v):
    if not v:
        raise ValueError("unverified common window or supplier")


def shape(x,keys):
    need(type(x) is dict and set(x)==set(keys.split()))


def nat(x,a=0,b=2_000_000):
    need(type(x) is int and a<=x<=b)
    return x


def finite(g,l):
    if g["op"]=="progression":
        low,step,high = nat(g["origin"]),nat(g["stride"],1),None
        suppliers = g["suppliers"]
        need(type(suppliers) is list and 1<=len(suppliers)<=64)
        for t in suppliers:
            shape(t,"origin stride")
            a,d = nat(t["origin"],0,low),nat(t["stride"],1,step)
            need((low-a)%d==0 and (low+step-a)%d==0)
        tests = g["thresholds"]
    else:
        sel = g["selection"]
        shape(sel,"start end")
        low = nat(sel["start"],2)
        step,high = 1,nat(sel["end"],low)
        need(g["scale"]=="cubic" and g["parents"]==dict(Y="r^2",X="r^3"))
        tests = g["predicates"]
    need(type(tests) is list and 1<=len(tests)<=64)
    l.charge(64*len(tests))
    onsets = []
    for t in tests:
        shape(t,"variable relation threshold")
        k = {"r":1,"Y":2,"X":3}[t["variable"]]
        b = nat(t["threshold"],0,2**64-1)
        need(t["relation"] in (">",">="))
        target = b+(t["relation"]==">")
        a,z = -1,target
        while z-a>1:
            m = (a+z)//2
            if m**k<target:
                a = m
            else:
                z = m
        onsets.append(z)
    lower = max([low]+onsets)
    hit = lower+(low-lower)%step
    need(hit-step<lower<=hit)
    found = high is None or hit<=high
    c = dict(hit=hit if found else None,checks=onsets,found=found)
    return c,dict(lower=lower,stride=step,origin=low),"exact"


def small(x):
    need(x>0 and max(x.numerator,x.denominator)<256)
    return x.numerator,x.denominator


def ratio(v,y,a,b,up):
    h = 2**96
    z = (v*h)**b/y**a
    lo,hi = 0,int(v*h)+1
    while hi-lo>1:
        k = (lo+hi)//2
        if k**b>z:
            hi = k
        else:
            lo = k
    return Q(hi if up and lo**b!=z else lo,h)


def c1(g,window,e,p,l):
    n = nat(g["n"],1,1_000_000)
    d = l.q(g["delta"])
    a,b = small(d)
    need(g["energy"]=="positive_part" and g["scale"]==window)
    y,z = window["Y"],g["pair"]
    low,high = l.log(Q(y),128)
    k = -((-low**4)//1)
    need(k-1<low**4<=high**4<=k and (low>=n+2)==(high>=n+2))
    pl,ph = l.pair(p)
    fl,fh = l.pair(e)
    need(0<=pl<=fl and ph<=fh)
    l.charge(16*(a+b)+128)
    tol = ratio(pl,y,a,b,False),ratio(ph,y,a,b,True)
    t = min(d/12,Q(1,8))
    extra = z["kind"]=="synthetic_rank_one"
    shape(z,"level cutoff kind even odd metric"+(" shift rho" if extra else ""))
    shift = l.q(z["shift"]) if extra else Q(1)
    need(not extra or l.q(z["rho"])>=0)
    need(nat(z["level"])==window["level"] and nat(z["cutoff"])==k and z["metric"]=="euclidean")
    supplied = extra or z["kind"]=="synthetic_identity"
    need(supplied or z["kind"]=="canonical_unproved")
    checks = dict(aperture=low>=n+2,ratio=ph**b<=Q(y**a,n**b))
    margin = dict(common=None)
    # Restricting I to any vector preserves its squared norm. The even
    # constraint has a nonzero 1^4 pivot, and the odd pivot is a 2x2 minor.
    rank = 1**3*2**5-1**5*2**3
    for side,name in [("even","moment_4"),("odd","moments_3_5")]:
        need(z[side] in (name,None))
        checks[side] = supplied and z[side]==name and k>2 and shift>=-tol[0]
        margin[side] = str(shift+tol[0]) if checks[side] else None
    opened = []
    if checks["even"] and checks["odd"]:
        margin["common"] = str(shift+tol[0])
    else:
        opened.append("complete_physical_slices")
    if supplied:
        opened.append("canonical_source")
    w = dict(Y=y,cutoff=k,t=str(t),delta_minus_3t=str(d-3*t),tolerance=list(map(str,tol)),positive=p,full=e,
             physical_dimensions=[k,max(0,k-2)])
    if k>=2:
        w.update(odd_minor=rank)
    return dict(checks=checks,margins=margin,open_obligations=opened,qualified=all(checks.values()),
                source_kind=z["kind"]),w


def s5(g,window,e,l):
    a,b = small(l.q(g["epsilon"]))
    proof = g["quotient"]
    shape(proof,"method order energy upper")
    u = l.q(proof["upper"])
    need(g["scale"]==window and u>=0 and nat(proof["order"])==1 and proof["energy"]=="full"
         and g["predicates"]==["q","1+q"])
    bound,w = l.helper("green").quotient(window,e,proof["method"],l)
    need(bound<=u)
    l.charge(16*(a+b))
    x = window["X"]
    ordinary,plus = [z.numerator**b<=x**a*z.denominator**b for z in (u,u+1)]
    w.update(epsilon_num=a,epsilon_den=b,certified_upper=str(bound))
    return dict(qualified=plus,upper=str(u),checks=dict(q=ordinary,one_plus_q=plus),
                open_obligations=[] if plus else ["sharper_quotient_upper"]),w


def evaluate(g,l):
    op = g["op"]
    if op in ("finite","progression"):
        return finite(g,l)
    window = g["scale"]
    shape(window,"level X Y")
    r = nat(window["level"],2,400)
    need(window==dict(level=r,X=r**3,Y=r**2))
    need(g["parents"]==dict(window=window,formula="literalG-v1",measure="dx/x^2",mode="reconstruct"))
    if op=="combined":
        sel = g["selection"]
        shape(sel,"origin stride thresholds suppliers")
        need(finite(dict(sel,op="progression"),l)[0]["hit"]==r)
        shape(g["c1"],"scale energy pair delta n")
        shape(g["s5"],"scale quotient epsilon predicates")
        need(g["c1"]["scale"]==g["s5"]["scale"]==window)
    energy,_ = l.helper("energy").integrate(window,l)
    e,p = energy["full"],energy["positive"]
    w = dict(window=window,full=e,positive=p,cells=energy["cell_counts"]["cells"])
    if op=="combined":
        ac,aw = c1(g["c1"],window,e,p,l)
        bc,bw = s5(g["s5"],window,e,l)
        eta = min(Q(aw["t"]),l.q(g["s5"]["epsilon"]))
        num,den = small(eta)
        energy_ok = Q(e[1])**den<=window["Y"]**num
        checks = dict(c1=ac["qualified"],s5=bc["qualified"],common_energy=energy_ok)
        opened = ac["open_obligations"]+bc["open_obligations"]
        if not energy_ok:
            opened.append("common_energy_bound")
        out = dict(hit=r,X=window["X"],checks=checks,qualified=all(checks.values()),
                   open_obligations=opened,source_kind=ac["source_kind"])
        w.update(c1=aw,s5=bw,eta=str(eta))
    elif op=="c1":
        out,w["c1"] = c1(g,window,e,p,l)
    else:
        out,w["s5"] = s5(g,window,e,l)
    return out,w,"enclosed" if op=="s5" or out["qualified"] else "unresolved"
