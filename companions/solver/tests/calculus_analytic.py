"""Independent values, identities and singular endpoint controls beyond the examples."""
from decimal import Decimal as D, localcontext
from fractions import Fraction as Q
import csv
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from calculus import QA, invoke, read, request, reviewer


class Driver:
    def __init__(self, path):
        self.binary = path
        with (QA/"variants.csv").open(encoding="utf-8",newline="") as s:
            self.variants = {x["id"]:x for x in csv.DictReader(s)}
        self.examples = read(QA/"examples.json")
        self.runs = 0

    def __call__(self,key,*,fail=False,want=None,budget=100000,**changes):
        item = self.examples[key]
        body = request(self.variants[key],item)
        body["goal"].update(changes)
        body["limits"].update(replay_work=budget,construct_work=max(budget,1000000))
        if want:
            body["objective"]["conclusion"] = want
        r = invoke(self.binary,"solve",body,fail=fail)
        self.runs += 1
        if not fail:
            assert r["status"]=="checked", r
            if want:
                assert r["objective_met"]
            claim,_ = reviewer.check(body["goal"],r["evidence"],max_work=budget)
            assert claim==r["conclusion"]
            return claim,r["evidence"]["result"]["proof"]["witness"]


def encloses(v,t):
    lo,hi = map(Q,v) if isinstance(v,list) else [Q(v)]*2
    assert lo <= Q(t) <= hi, (v,t)


def transform(d):
    assert d("V28",argument=dict(pi="-1/2"))[0]["value"]==["0","-1"]
    d("V28",convention="exp(-izu)",fail=True)
    d("V29",convention="x^s",fail=True)
    with localcontext() as ctx:
        ctx.prec=80
        encloses(d("V30")[0]["value"],1-(-D(1)).exp())
    terms = [dict(rate=x,weight=w,degree=0) for x,w in zip(["-1/2","-1","-2"],["1","2","1"])]
    terms.append(dict(rate="-1/2",weight="1",degree=1))
    for k,kind,domain in [("V30","exp_sum",["0","infinity"]),("V29","negative_log",["0","1"])]:
        c,w = d(k,function=dict(kind=kind,terms=terms),domain=domain,tails="integrated",argument="2")
        assert c["value"]=="443/300"
        assert w["jacobian"]==("dt" if k=="V30" else "dx=-x dt")
    c,w = d("V32",order=2)
    assert c["boundary"][1]=={"left":"1","right":"1"} and c["value"]==["0","0"]
    c,w = d("V36")
    assert w["mean"]=="1/140" and w["filtered_zero"]=="-1/560"
    c,_ = d("V36",trial="local",regularity="local_germ",multiplier="s^2-1/4",centers=[["-1/2","0"]],
            series=[dict(radius="1/8",principal=[["1","0"],["1","0"]])])
    assert c["residues"]==[["-1","0"]] and c["surviving"]==[1]
    c,_ = d("V35",multiplier=[["0","0"],["1","0"]],orders=[2,1])
    assert c["surviving"]==1


def sums(d):
    with localcontext() as ctx:
        ctx.prec=80
        for x,hi in [("2999/1000",2),("3",3),("3001/1000",3)]:
            c,w = d("V51",bounds=["1",x],order=3,summand={"kind":"shifted_log","shift":"1/2"})
            encloses(c["sum"],sum((D(i)+D("0.5")).ln() for i in range(1,hi+1)))
            assert w["count"]==hi
            c,w = d("V53",u=x)
            encloses(c["sum"],sum(D(i).ln()*(D(Q(x).numerator)/D(Q(x).denominator)/i-1)
                                   for i in range(1,hi+1)))
            t = Q(x)%1
            assert Q(w["periodic"])==(t*t-t+Q(1,6))/2
    assert d("V51",bounds=["3","3"])[0]["sum"]=="9"
    assert d("V51",bounds=["5/2","11/4"])[0]["sum"]=="0"
    c,w = d("V56",argument="3",ratio="advance")
    assert w["retained"]=="9/2" and w["start"]==3 and c["upper"]=="45/2"
    assert d("V55",inclusion="exclusive")[0]["upper"]=="1/2"
    p = dict(domain=["1","3"],upper="1",quantity="1")
    for v,target in [("1","0"),(None,"2")]:
        parts = [dict(p,quantity=v)]*2
        assert d("V57",parts=parts,multiplicities=[1,1],coefficients=["1","-1"])[0]["upper"]==target
    d("V57",parts=[p,dict(p,domain=["1","2"])],multiplicities=[1,1],coefficients=["1","1"],fail=True)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions for qualification")
    driver = Driver(Path(sys.argv[1]).resolve())
    transform(driver)
    sums(driver)
    print("PASS",driver.runs,"transform, pole, Euler and tail checks")
