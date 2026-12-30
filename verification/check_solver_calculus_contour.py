"""Independent finite line budgets and normalized winding calculations."""
from fractions import Fraction as Q


def need(v):
    if not v:
        raise ValueError("unverified contour, orientation or strip hypothesis")


def literal(f,l):
    x = l.q(f["x"])
    need(f==dict(kind="-zeta'/zeta",kernel="s(s-1)",x=str(x),normalization="1/(2*pi*i)") and 2<=x<=100000)
    return x


def power(x,e):
    d,j = e.denominator,e.numerator
    need(d<=128 and abs(j)<=256)
    t = 2**128
    y = (x**j)*(t**d)
    # Independent adjacent-power bracket.
    lo,hi = 0,1<<((y.numerator.bit_length()+d-1)//d)
    while hi-lo>1:
        k = (lo+hi)//2
        if k**d<=y:
            lo=k
        else:
            hi=k
    return Q(lo,t),Q(lo+(lo**d<y),t)


def truncate(g,l,r,arith):
    x = literal(g["integrand"],l)
    c,t,major = l.q(g["c"]),l.q(g["height"]),g["majorant"]
    n = major["through"]
    need(type(n) is int and 3<=n<=100000 and major==dict(through=n,beyond="log_integral") and
         1<c<=16 and t>0 and g["orientation"]=="up")
    l.charge(n+256)
    head = r.pt(0)
    for i,p in arith.stream(n):
        l.charge(192)
        head = r.add(head,r.mul(power(Q(i),-c),l.log(Q(p),128)))
    diff = c-1
    tail = r.mul(power(Q(n),-diff),r.scale(r.add(l.log(Q(n),128),r.pt(1/diff)),1/diff))
    dc = r.hi(head[1]+tail[1])
    cost = r.hi(dc*power(x,c)[1]/(3*t))
    p,res = arith.ramp(x,l,r)
    segments = dict(original_up=r.enc(r.add(p,r.sym(cost)),l))
    c = dict(ramp=r.enc(p,l),residue=r.enc(res,l),centered=r.enc(r.sub(p,res),l),
             double=str(x),segments=segments,tail=str(cost))
    w = dict(head=r.enc(head,l),omitted=str(r.hi(tail[1])),D_c=str(dc),kernel="s(s-1)",pi_lower="3",sides=2)
    return c,w,"enclosed"


def shift(g,l,r,arith):
    rec,f,amounts = g["contour"],g["integrand"],g["tails"]
    a,b = l.pair(rec["real"])
    u,v = l.pair(rec["imag"])
    need(set(rec)=={"real","imag","edges"} and a<b and u<v and
         rec["edges"]==["right_up","top_left","minus_left_up","bottom_right"])
    need(set(amounts)=={"right","top","left","bottom"})
    costs = list(map(l.q,amounts.values()))
    need(min(costs)>=0)
    if f["kind"]=="simple":
        need(set(f)=={"kind","pole","residue","normalization"} and f["normalization"]=="1/(2*pi*i)" and
             g["regularity"]=="rational_complete")
        pole,k = f["pole"],1
        need(type(pole) is list and len(pole)==2 and l.q(f["residue"]))
        w = r.pt(l.q(f["residue"]))
    else:
        x = literal(f,l)
        need(0<a<1<b and u<0<v and g["regularity"]=="conditional_zeta_nonzero_on_rectangle_except_1")
        pole,k = ["1","0"],2
        w = arith.ramp(x,l,r)[1]
    need(g["singularities"]==[dict(pole=pole,order=k)] and type(g["singularities"][0]["order"]) is int)
    x,y = map(l.q,pole)
    margin = min(x-a,b-x,y-u,v-y)
    if margin==0:
        return dict(residues=None,errors=None,reason="singularity_on_boundary"),dict(pole=pole),"unresolved"
    inside = margin>0
    proof = dict(inside=inside,orientation=rec["edges"],order=k,local_residue=r.enc(w,l))
    claim = dict(residues=r.enc(w,l) if inside else "0",errors=amounts,total=str(sum(costs)),
                 identity="right+top-left+bottom")
    if k==1:
        need(not any(costs))
        return claim,dict(proof,winding=int(inside)),"exact"
    claim["obligations"] = [dict(name="nonvanishing_away_from_one",rectangle=rec),
                            dict(name="proved_segment_budgets",integrand=f,contour=rec,amounts=amounts)]
    return claim,proof,"conditional"


def evaluate(g,l):
    l.charge(128)
    if g["op"]!="strip":
        fn = truncate if g["op"]=="truncate" else shift
        return fn(g,l,l.helper("range"),l.helper("arithmetic"))
    literal(g["integrand"],l)
    b,s = l.q(g["beta"]),l.q(g["sigma"])
    premise = dict(region="Re(s)>beta_except_1",beta=str(b),source="hypothesis")
    need(Q(1,2)<=b<s<1 and g["zero_free"]==premise and g["growth"]=="fixed_strip_log_derivative")
    ob = [dict(name="zeta_nonzero",premise=premise),dict(name="fixed_strip_log_derivative",sigma=str(s),beta=str(b))]
    envelope = dict(lhs="abs(G(x))",direction="<=",exponent=str(s),constant="exists_C(beta,sigma)",onset="2")
    w = dict(kernel="s(s-1)",gap=str(s-b),coefficient="existential")
    return dict(obligations=ob,envelope=envelope),w,"conditional"
