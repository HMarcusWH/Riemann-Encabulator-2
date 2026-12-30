"""Negative real residue, arithmetic classes and corrected Perron controls."""
from decimal import Decimal as D,localcontext
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from calculus_analytic import Driver,encloses


def test(d):
    def item(k):
        return d.examples[k]["input"]
    rule = item("V37")
    tr = rule["transform"]
    negative = dict(tr,terms=[dict(tr["terms"][0],weight=["-1","0"])])
    pole = dict(rule["pole_data"][0],residue=["-1","0"])
    d("V37",transform=negative,pole_data=[pole],fail=True)
    d("V37",pole_data=[],fail=True)
    d("V37",window_rule=dict(rule["window_rule"],L="1"),fail=True)
    f = dict(kind="exp_sum",terms=[dict(rate="7/8",weight="1",degree=0)])
    transform = dict(function=f,op="laplace",argument="3",domain=["0","infinity"],tails="integrated",
                     convention="exp(-su)")
    c,_ = d("V31",transform=transform,convention=transform["convention"],shift="1/8",domain=transform["domain"])
    assert c["poles"]==["3/4"] and c["value"]=="4/9"
    updated = dict(tr,shift="1/8",terms=[dict(exponent=["7/8","0"],weight=["1","0"])])
    c,w = d("V37",transform=updated,window_rule=dict(rule["window_rule"],theta="5/8"))
    assert w["theta"]=="1/2" and c["assessment"]=="conditional"
    d("V37",transform=updated,window_rule=dict(rule["window_rule"],theta="1/8"),fail=True)
    d("V38",series=dict(radius="1/8",principal=[["0","0"]]),fail=True)
    d("V39",coverage=[],fail=True)
    d("V39",region=dict(center=["0","0"],radius="3/4"),fail=True)
    with localcontext() as ctx:
        ctx.prec=80
        encloses(d("V40")[0]["sum"],D(12).ln())
        encloses(d("V40",support="primes")[0]["sum"],D(6).ln())
        encloses(d("V40",endpoints="left_closed")[0]["sum"],D(6).ln())
        c,w = d("V48")
        encloses(c["ramp"],D(2).ln()/2)
        assert w["kernel"]=="s(s-1)" and c["double"]=="3"
        gamma = D("0.57721566490153286060651209008240243104215933593992")
        encloses(c["residue"],3*(D(3).ln()-1-gamma))
    named = dict(item("V40"),weight=item("V43")["weight"],domain=["1","75000"],
                 character={"modulus":18480,"class":1,"d":9239})
    c,w = d("V40",**named)
    assert c["events"]>0
    d("V40",**dict(named,character=dict(named["character"],d=1)),fail=True)
    d("V40",**dict(named,character=dict(named["character"],**{"class":9239})),fail=True)
    c,_ = d("V41",sum=named,argument="75000",scale="75000",centering="Re(logDerivMean(d,18480,1))")
    assert not c["numeric"] and c["assessment"]=="conditional" and c["value"]["symbol"]["phi"]==3840
    d("V42",supplier=dict(prime=46199,energy="0"),fail=True)
    assert d("V42")[0]["inequality"]["holds"]
    d("V43",**{"class":dict(d=1,nu=9239,modulus=18480)},fail=True)
    d("V48",integrand=dict(item("V48")["integrand"],kernel="s(s+1)"),fail=True)
    rect = item("V49")["contour"]
    d("V49",contour=dict(rect,edges=["right_up","top_right","minus_left_up","bottom_right"]),fail=True)
    c,_ = d("V49",contour=dict(rect,real=["1","2"]))
    assert c["residues"] is None and c["assessment"]=="unresolved"
    assert d("V49",contour=dict(rect,real=["2","3"]))[0]["residues"]=="0"
    d("V50",zero_free=dict(item("V50")["zero_free"],source="target"),fail=True)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions for qualification")
    driver = Driver(Path(sys.argv[1]).resolve())
    test(driver)
    print("PASS",driver.runs,"obstruction, arithmetic and contour checks")
