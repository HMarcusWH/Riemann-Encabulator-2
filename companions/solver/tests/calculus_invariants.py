"""Independent mathematical counterexamples and identities for Alpha 13.

Values here follow from small exact integrals, rational partial fractions,
scalar polynomials and integer inequalities. Agreement alone is insufficient.
"""
from copy import deepcopy
from decimal import Decimal as D, localcontext
from fractions import Fraction as Q
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from calculus import ROOT, invoke, read, request, reviewer, refused
from calculus_analytic import Driver
from calculus_composition import api, v, object_of, expect_error, repin
from calculus_domains import reconstruct
from calculus_outputs import bounds, inspect, width, applications
import check_solver_calculus as calc
import check_case_contract as cases
import calculus_roles as roles


def power(c, exponent="0"):
    return dict(kind="power",coefficient=str(c),exponent=exponent)


def atoms(xs, values, weights=None):
    weights = weights if weights is not None else ["1"]*len(xs)
    rows = [dict(x=str(x),weight=str(w),label=f"a{i}") for i,(x,w) in
            enumerate(zip(xs,weights,strict=True))]
    model = values if type(values) is dict else dict(kind="observations",values=values)
    return dict(measure=dict(kind="atomic_v1",normalization="mass",atoms=rows),
                window=[str(min(xs)),str(max(xs))],function=model)


def query(d, key, changes, want):
    req = request(d.variants[key],d.examples[key])
    req["goal"].update(changes)
    req["objective"]["conclusion"] = want
    return req


def reject(d, key, **changes):
    req = query(d,key,changes,{"op":d.variants[key]["op"]})
    invoke(d.binary,"solve",req,fail=True)
    # A missing hash, stale receipt or malformed witness must not be the
    # reason the independent evaluator rejects the original input.
    assert reconstruct(req["goal"],dict(proof=dict(witness={}),conclusion={})) is None,(key,changes)


def moments(d):
    for c in (-2,0,2):
        models = [power(c),dict(kind="polynomial",coefficients=[str(c)]),
                  dict(kind="exp_poly",coefficients=[str(c),"0"],rate="0")]
        for f in models:
            reject(d,"V09",function=f,convention="signed_power",p="0")
            for p in (1,2,3):
                value = ((c>0)-(c<0))*abs(c)**p
                z,_ = d("V09",function=f,convention="signed_power",p=str(p))
                assert z["moment"]==str(value)
                assert d("V10",function=f,p=str(p))[0]["moment"]==str(abs(c)**p)
            assert d("V09",function=f,convention="integer",p="0")[0]["moment"]=="1"
        for f in (power(c),[str(c)]):
            reject(d,"V09",**atoms([4],f),convention="signed_power",p="0")
            assert d("V09",**atoms([4],f),convention="integer",p="0")[0]["moment"]=="1"
            for p in (1,2,3,4):
                z,w = d("V11",**atoms([4],f),p=str(p))
                assert z["moment"]==str((max(c,0)//2)**p) and w["terms"]==[z["moment"]]
    for x in (-1,0):
        for f in (["2"],power(2)):
            for weight in ("1","0"):
                reject(d,"V11",**atoms([x],f,[weight]))
    for x,c,p,result in ((2,2,"2","2"),(2,-1,"3","0"),(4,8,"3/2","8"),(9,1,"3","1/27")):
        assert d("V11",**atoms([x],[str(c)]),p=p)[0]["moment"]==result
    reject(d,"V11",**atoms([2],["1"]),p="1")  # non-rational output
    z,w = d("V11",**atoms([4,4,9],["2","-1","6"],["2","3","1/2"]),weight="3/2")
    assert z["moment"]=="6" and w["terms"]==["3","0","3"]
    # Each example integrates the constant 1 on [1,2] after including
    # the measure. A one-point rule at 2 must agree with the integral.
    for measure,e,p,mass in (("dx","1/2","3","1"),("dx/x","1","2","1/2"),
                             ("dx/x^2","1","4","1/4")):
        f = power(1,e)
        continuous = d("V11",window=["1","2"],function=f,p=p,measure=measure)[0]
        discrete = d("V11",**atoms([2],f,[mass]),p=p)[0]
        assert continuous["moment"]==discrete["moment"]=="1"
    # Mixed moment and its two equal representations on [1,2].
    p = power(1,"1")
    poly = dict(kind="polynomial",coefficients=["0","1"])
    for f in (p,poly):
        assert d("V12",left=f,right=p)[0]["moment"]=="7/3"
        assert d("V09",function=f,p="2")[0]["moment"]=="7/3"


def poles(d):
    def term(a,j,w):
        return dict(rate=str(a),degree=j,weight=str(w))

    def shift(terms, h="1", s="2"):
        tr = dict(op="laplace",argument=s,convention="exp(-su)",tails="integrated",
                  domain=["0","infinity"],function=dict(kind="exp_sum",terms=terms))
        return dict(transform=tr,shift=h,convention=tr["convention"],domain=tr["domain"])
    zero = [term(1,0,1),term(1,0,-1)]
    for arg in ("2","1","0"):
        z,w = d("V31",**shift(zero,s=arg))
        assert z["poles"]==z["pole_orders"]==w["shifted"]["terms"]==[] and z["value"]=="0"
    terms = [term(1,3,1),term(1,0,1),term(1,3,-1),term(-1,1,-3),
             term(1,2,1),term(1,2,2),term(3,0,0)]
    # At s=2 the shifted rational function is 1/s + 6/s^3 - 3/(s+2)^2.
    for sequence in (terms,terms[::-1],terms+zero):
        z,w = d("V31",**shift(sequence))
        assert z["poles"]==["-2","0"] and z["pole_orders"]==[2,3] and z["value"]=="17/16"
        assert [x["coefficient"] for x in w["shifted"]["terms"]]==["-3","1","6"]
    reject(d,"V31",**shift([term(1,1,1),term(1,0,-1)],s="1"))
    reject(d,"V31",**shift([term(1,0,1)],h="-1"))
    cancelled = dict(kind="atoms",atoms=[dict(x="1",mass=m) for m in ("2","-2")])
    assert d("V28",function=cancelled)[0]["value"]==["0","0"]
    for k in ("V29","V30"):
        f = dict(kind="negative_log" if k=="V29" else "exp_sum",terms=zero)
        z,_ = d(k,function=f,domain=["0","1" if k=="V29" else "infinity"],tails="integrated")
        assert z["value"]=="0" and z["error"]=="0"
    assert d("V35")[0]["surviving"]==0

def decisions(d):
    def ask(coefficients, target, met, endpoints=("-1","1")):
        path = [[[str(z)]] for z in coefficients]
        q = query(d,"V24",dict(path=path,endpoints=list(endpoints)),target)
        result = invoke(d.binary,"solve",q)
        assert result["status"]=="checked" and result["objective_met"] is met
        claim,_ = reviewer.check(q["goal"],result["evidence"])
        inspect(claim)
        assert roles.leaf_met(q,claim) is met
        record = dict(status="replayed",verified_scope=q["objective"]["scope"],
                      outstanding=[],conclusion=claim)
        outcome = cases.objective(record,{},q["goal"],q["objective"],reviewer.raw,None)
        assert (outcome["status"]=="met") is met
        for wrong in (True,False):
            bad = deepcopy(result["evidence"])
            bad["result"]["conclusion"]["unique"] = wrong
            refused(q,bad)
        return claim

    # t has one root and t(t^2-1/4) has three. Neither count follows
    # from the endpoint signatures. A tangency is invisible to them.
    for path in ([0,1],[0,"-1/4",0,1]):
        assert ask(path,dict(existence=True),True)["unique"] is None
        for value in (True,False,None):
            ask(path,dict(unique=value),False)
    ask([0,1],dict(existence=1),False)
    for path in ([0,0,1],[1,0,1]):
        assert ask(path,dict(assessment="unresolved"),True)["existence"] is None
        for value in (True,False,None):
            ask(path,dict(existence=value,assessment="unresolved"),False)
    for endpoints in (("0","1"),("-1","0")):
        ask([0,0,1],dict(existence=True),True,endpoints)
    assert d("V16",bounds=["2","1"],want=dict(verdict=False))[0]["verdict"] is False
    assert d("V16",bounds=["1","2"],want=dict(verdict=True))[0]["verdict"] is True


def progressions(d):
    for origin,stride,bound in ((0,2,2**64-1),(1,1,2_000_000),(5,3,7),
                                (1_999_999,2_000_000,2**64-1),(7,4,0)):
        for variable,j in (("r",1),("Y",2),("X",3)):
            for relation in (">",">="):
                threshold = dict(variable=variable,relation=relation,threshold=bound)
                z,w = d("V59",origin=origin,stride=stride,thresholds=[threshold],
                        suppliers=[dict(origin=origin,stride=stride)])
                test = lambda r: r**j>bound if relation==">" else r**j>=bound
                h = z["hit"]
                assert z["found"] is True and h>=origin and (h-origin)%stride==0
                assert test(h) and (h==origin or not test(h-stride))
                first, = z["checks"]
                assert test(first) and (first==0 or not test(first-1))
                assert w["lower"]==max(origin,first)
                if (origin,stride,variable)==(0,2,"r"):
                    assert h==2**64
                if (origin,stride,relation,variable)==(1,1,">","r"):
                    assert h==2_000_001
                z,_ = d("V58",predicates=[threshold])
                assert z["hit"]==next((i for i in range(2,21) if test(i)),None)
                assert z["found"] is (z["hit"] is not None)
    reject(d,"V59",thresholds=[dict(variable="r",relation=">",threshold=2**64)])


def enclosures(d):
    a,b = Q(1,3),Q(1,3)+Q(1,2**150)
    for scale in (1,0,-1,7):
        for center in ("0",["-1/7","1/7"]):
            z,_ = d("V41",sum=[str(a),str(b)],scale=str(scale),centering=center)
            inspect(z)
            actual = bounds(z["value"])
            targets = [(x-c)*scale for x in (a,b) for c in bounds(center)]
            assert actual[0]<=min(targets)<=max(targets)<=actual[1]
            if scale==1 and center=="0":
                assert Q(z["error"])==Q(1,2**96)
    z,_ = d("V41",sum=["1/3","1/3"],centering="0",scale="1")
    assert z["value"]=="1/3" and z["error"]=="0"
    src = dict(d.examples["V40"]["input"],weight=d.examples["V43"]["input"]["weight"],
               domain=["1","75000"],character={"modulus":18480,"class":1,"d":9239})
    z,_ = d("V41",argument="75000",scale="75000",sum=src,centering="Re(logDerivMean(d,18480,1))",
            budget=10**6)
    assert z["assessment"]=="conditional" and z["numeric"] is False
    inspect(z)
    for order in (1,2,4):
        for bits in (12,96):
            inspect(d("V44",order=order,argument="1/2",precision_bits=bits)[0])
    for n,ds in ((4,[1,2,4]),(6,[1,2,3,6]),(7,[1,7]),(8,[1,2,4,8])):
        inspect(d("V46",source=dict(kind="von_mangoldt",at=n),divisors=ds)[0])


def malformed(d):
    reject(d,"V13",functions="12",bounds="34")
    for value in ("12",["1"],["1","2","3"],[["1"],"2"],[True,"2"],{"1":"a","2":"b"}):
        reject(d,"V13",functions=value)
        reject(d,"V13",bounds=value)
        reject(d,"V16",bounds=value)
        reject(d,"V12",powers=value)
    for value in ("12",[],["1"]*18,[["1"]],[True],{"1":"a","2":"b"}):
        reject(d,"V09",function=dict(kind="polynomial",coefficients=value))
        reject(d,"V09",function=dict(kind="exp_poly",coefficients=value,rate="0"))
        reject(d,"V11",**atoms([1,2],dict(kind="observations",values=value)))
    for k in ("V26","V27"):
        reject(d,k,scale=dict(level=5,cutoff=True))

def limits_and_logs(d):
    from tempfile import TemporaryDirectory
    import subprocess

    def capacity(key,bits=65536,**changes):
        q = query(d,key,changes,{"op":d.variants[key]["op"]})
        q["limits"]["max_bits"] = bits
        with TemporaryDirectory() as root:
            path = Path(root)/"in.json"
            path.write_bytes(reviewer.raw(q))
            run = subprocess.run([d.binary,"solve","--request",path],capture_output=True,timeout=60)
            assert run.returncode==2 and json.loads(run.stderr)=={"error":"capacity"},(key,run.stderr[:200])
    base = str(2**100)
    z,w = d("V02",base=base,exponent="60",precision_bits=512)
    assert z["enclosure"]==[str(2**6000)]*2 and len(w["root"])==1961
    # The answer fits in 1,927 digits. Its scaled integer needs 2,081.
    capacity("V02",base=base,exponent="64",precision_bits=512)
    for power_bits in (16,240,1):
        n = 2**power_bits
        args = dict(atoms([1,2],[str(n),str(-n)]),p="63",convention="signed_power")
        if power_bits==240:
            # 4,552 digits, over Python's independent conversion limit even
            # though the final sum is zero.
            capacity("V09",**args)
        else:
            assert d("V09",**args)[0]["moment"]=="0"
            if power_bits==1:
                capacity("V09",8,**args)
                q = query(d,"V09",args,{"moment":"0"})
                z = invoke(d.binary,"solve",q)
                expect_error(ValueError,reviewer.check,q["goal"],z["evidence"],bits=8)

    for k in ("V03","V04"):
        for t,expected in (("4",True),("0",True),("-4",True),("7/2",False),("-3/2",False)):
            a,w = d(k,expression=t)
            b,z = d(k,expression=[t,t])
            assert a==b and z["tie"] is w["tie"] is expected
        for endpoints in (["4","9/2"],["7/2","4"]):
            _,w = d(k,expression=endpoints)
            assert not w.get("tie")

    for digits in (45,80,300,1000):
        for sign in (-1,1):
            x = Q(10**digits+sign,10**digits)
            for bits in (96,512):
                c,_ = d("V01",argument=str(x),precision_bits=bits)
                a,b = bounds(c["enclosure"])
                with localcontext() as ctx:
                    ctx.prec = digits + 200
                    ln = (D(x.numerator)/D(x.denominator)).ln()
                    assert a<=Q(ln)<=b and (a>=0 if sign==1 else b<=0)
                if digits==80 and bits==96:
                    assert max(abs(a),abs(b))==Q(1,2**96) and a*b==0

def green_domain(d):
    # Re-enumerate the analytic restrictions at high precision. In
    # particular there must be admissible Bernoulli levels in C03.
    eligible = {method:[] for method in roles.GREEN_LEVELS}
    with localcontext() as ctx:
        ctx.prec = 70
        for r in range(2,401):
            x,y = r**3,r*r
            lx = D(x).ln()
            a = x/lx**2
            m = int(a**D("0.75"))
            if lx<4 or a<2:
                continue
            if x<=4096:
                eligible["direct_cells"].append(r)
            if 125<=x<=21952 and int(a)<y:
                eligible["projected_cells"].append(r)
            if y<=int(a) and (D(y)/m).ln()>D("1.5"):
                eligible["finite_bernoulli"].append(r)
                w = roles.one_window(r)
                args = dict(source=dict(kind="literalG-v1",window=w),horizon=w,
                            cutoff=m,divisors="squarefree_subsets_v1")
                z,proof = d("V46",budget=10**6,**args)
                assert z["floor_A"]==int(a) and z["M"]==m and proof["through"]==x
                assert len(proof["even_odd"])==len(proof["prime_power_counts"])==x.bit_length()
                for j,(even,odd) in enumerate(proof["even_odd"]):
                    assert even+odd==2**j and even-odd==int(j==0)
                if r==307:
                    reject(d,"V46",**dict(args,cutoff=m+1))
                    q = query(d,"V46",args,{"M":m})
                    q["limits"]["replay_work"] = 10**6
                    ev = invoke(d.binary,"solve",q)["evidence"]
                    for key in ("even_odd","mu","through","prefix_end","prime_power_counts"):
                        broken = deepcopy(ev)
                        obj = broken["result"]["proof"]["witness"]
                        if key=="mu":
                            obj[key] = "f"*64
                        elif type(obj[key]) is list:
                            obj[key].pop()
                        else:
                            obj[key] -= 1
                        refused(q,broken)
    assert {k:len(v) for k,v in eligible.items()}==dict(direct_cells=13,projected_cells=24,finite_bernoulli=112)
    for method,levels in eligible.items():
        low,high = roles.GREEN_LEVELS[method]
        assert levels==list(range(low,high+1))
        s = object_of(read(ROOT/"companions/solver/examples/composition/green_budget.json"))
        for r in range(2,401):
            args = ("C03",dict(s["data"],level=r,method=method),v.CALCULUS[s["kind"]],{"max_bits":65536})
            if r in levels:
                roles.preflight(*args)
            else:
                expect_error(ValueError,roles.preflight,*args)


def germs(d):
    from unittest.mock import patch
    native = api.backend(d.binary)
    for kind in ("confluent_transform","pick_parity"):
        q = read(ROOT/"companions/solver/examples/composition"/(kind+".json"))
        subject = object_of(q)
        subject["data"]["nodes"] = ["1","9/8","4"]
        z = api.solve(q,native)
        assert z["status"]=="checked"
        proof = z["proof"]
        applications(proof)
        rows = {r["id"]:r["evidence"] for r in proof["candidate"]["nodes"]}
        if kind=="confluent_transform":
            assert z["verification"]["conclusion"]["residue"]==["-1","0"]
            for key in ("part","filter","remaining"):
                s = rows[key]["question"]["goal"]["series"]
                assert Q((s if type(s) is dict else s[0])["radius"])==Q(1,48)
        else:
            assert len(rows["poles"]["applications"])==3
        # Simulate the shared projection bug itself. Both sides can agree
        # about the wrong question. An independent isolation check must fail.
        rr = v.load("calculus_roles")
        with patch.object(rr,"isolating_radius",return_value="1/8"):
            expect_error((ValueError,api.InvalidEvidence),api.solve,q,native)


def integral_cache():
    energy = calc.helper("energy")
    def ledger(work=10**6):
        return calc.Ledger(work,4096,OverflowError)
    cold = ledger()
    z = energy.integrate_on(25,125,cold)
    pristine = deepcopy(z)
    z[0]["full"][0] = "wrong"
    hot = ledger(cold.used)
    assert energy.integrate_on(25,125,hot)==pristine and hot.used==cold.used
    expect_error(OverflowError,energy.integrate_on,25,125,ledger(cold.used-1))
    other = ledger()
    assert energy.integrate_on(24,125,other)!=pristine
    expect_error(OverflowError,energy.integrate_on,25,125,ledger(cold.used-1))


def main():
    if not __debug__:
        raise RuntimeError("Enable assertions for qualification")
    d = Driver(Path(sys.argv[1]).resolve(strict=True))
    for group in (moments,poles,decisions,progressions,enclosures,malformed,limits_and_logs,green_domain,germs):
        group(d)
        print("PASS",group.__name__,flush=True)
    integral_cache()
    print("PASS independent integral reuse and pricing")


if __name__=="__main__":
    main()
