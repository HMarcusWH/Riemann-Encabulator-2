"""Causal kernel jets, endpoints, sign changes and common-level receipts."""
from pathlib import Path
import sys
from fractions import Fraction as Q
from decimal import Decimal as D, localcontext
from copy import deepcopy
sys.path.insert(0,str(Path(__file__).resolve().parent))
from calculus_analytic import Driver,encloses
from check_solver_calculus_green_identity import finite


def tests(d):
    assert finite()
    for j in range(1,17):
        c,_ = d("V44",order=j)
        assert c["right_derivatives"]==["0"]*(2*j-1)+["1"]
    assert d("V44",argument="-1")[0]["value"]=="0"
    with localcontext() as ctx:
        ctx.prec=80
        for s in ("1/2","1","2"):
            t = D(Q(s).numerator)/D(Q(s).denominator)
            upper,lower = (t/2).exp(),(-t/2).exp()
            encloses(d("V44",argument=s,order=1)[0]["value"],upper-lower)
            encloses(d("V44",argument=s)[0]["value"],(t-2)*upper+(t+2)*lower)
        for n in range(3,25):
            ds = [k for k in range(1,n+1) if n%k==0]
            c,_ = d("V46",source=dict(kind="von_mangoldt",at=n),divisors=ds)
            p,x = ds[1],n
            while x%p==0:
                x //= p
            encloses(c["local"],D(p).ln() if x==1 else 0)
    d("V46",horizon=["4","64"],fail=True)
    d("V46",divisors=[1,1,2,4],fail=True)
    bg = deepcopy(d.examples["V47"]["input"]["background"])
    bg["long"]["plus"]=["1"]
    d("V47",background=bg,fail=True)
    d("V47",costs=dict(local="1",short="3"),fail=True)
    c,_ = d("V58",predicates=[dict(variable="X",relation=">=",threshold=125)])
    assert c["hit"]==5
    c,_ = d("V59",thresholds=[dict(variable="X",relation=">",threshold=125),
                               dict(variable="Y",relation=">=",threshold=64)])
    assert c["hit"]==8
    g = deepcopy(d.examples["V62"]["input"])
    c,w = d("V62")
    assert c["qualified"] and c["open_obligations"]==["canonical_source"]
    assert w["s5"]["energy_start"]==5 and Q(w["s5"]["certified_upper"])<32
    s = g["s5"]
    d("V62",s5=dict(s,quotient=dict(s["quotient"],energy="positive_part")),fail=True)
    d("V62",s5=dict(s,scale=dict(level=6,Y=36,X=216)),fail=True)
    z = g["c1"]
    for field in ("even","odd"):
        c,_ = d("V62",c1=dict(z,pair=dict(z["pair"],**{field:None})))
        assert c["assessment"]=="unresolved" and not c["qualified"]
    c,_ = d("V62",c1=dict(z,pair=dict(z["pair"],kind="canonical_unproved")))
    assert not c["checks"]["c1"] and c["assessment"]=="unresolved"


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions for qualification")
    d = Driver(Path(sys.argv[1]).resolve())
    tests(d)
    print("PASS",d.runs,"Green, endpoint and join checks")
