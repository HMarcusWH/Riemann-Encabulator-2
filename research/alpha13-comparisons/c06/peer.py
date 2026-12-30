"""One selected real arithmetic window with a synthetic spectral source."""
from copy import deepcopy
from fractions import Fraction as F
import json

from flint import arb, ctx

from . import green, window


def request():
    return dict(problem="C06/finite/v1", origin=5, stride=3, after_X=125,
                cap=28, n=1, delta="1/3", epsilon_den=8, source="synthetic",
                shift_100=100, rank_one=1, objective="pair_and_both_S5_tests")


def _need(cond, msg):
    if not cond:
        raise ValueError(msg)


def _same(x, y):
    return json.dumps(x, sort_keys=True, allow_nan=False) == json.dumps(y, sort_keys=True, allow_nan=False)


def _select(q, replay):
    ref = request()
    _need(type(q) is dict and q.keys()==ref.keys(), "request fields")
    for k,v in ref.items():
        _need(type(q[k]) is type(v), k)
        if isinstance(v,str) and k != "source":
            _need(q[k]==v, k)
    _need(q["source"] in ("synthetic","canonical"), "source")
    _need(0 <= q["rank_one"] <= 2 and abs(q["shift_100"]) <= 200, "operator")
    _need(5 <= q["origin"] <= q["cap"] <= 28 and 1 <= q["stride"] <= 28, "progression")
    _need(1 <= q["epsilon_den"] <= 128 and 1 <= q["n"] <= 4, "parameters")
    _need(0 <= q["after_X"] <= 28**3, "threshold")
    o,s,h = q["origin"],q["stride"],q["after_X"]
    if replay:
        return next((r for r in range(o,q["cap"]+1,s)
                     if r**3>h and arb(r*r).log() >= q["n"]+2), None)
    minimum = max(5, next(i for i in range(5,30) if i**3>h))
    while arb(minimum**2).log() < q["n"]+2:
        minimum += 1
    r = o + s*max(0,(minimum-o+s-1)//s)
    return r if r<=q["cap"] else None


def _scale(r,q):
    y,x = r*r,r**3
    a = arb(y).log()
    k = int((a**4).ceil().unique_fmpz())
    _need(k-1 < a**4 <= k and a >= q["n"]+2, "cutoff")
    t = min(F(q["delta"])/12,F(1,8))
    return dict(level=r, X=x, Y=y, log_Y=window.endpoints(a), K=k, dim=2*k+1,
                eta=str(min(t,F(1,q["epsilon_den"]))), slack=str(F(q["delta"])-3*t))


def _pair(q,scale,E,replay):
    # Divided differences of psi(i)=rho*i, diagonal c+rho. On the entire
    # Euclidean space Q(v)=c||v||²+rho|sum(v)|². Any further restriction inherits c.
    k,c,rho = scale["K"], F(q["shift_100"],100), q["rank_one"]
    if not replay:
        from sympy import symbols, cancel
        i,j = symbols("i j")
        _need(cancel((rho*i-rho*j)/(i-j)) == rho,"off diagonal")
    else:
        _need(rho >= 0 and scale["dim"] == 2*k+1, "ambient lower bound")
    # Prove both inequalities by cubing nonnegative rationals.
    lo,hi = (F(v,window.GRID) for v in E["positive"])
    y = scale["Y"]
    upper = (hi*q["n"])**3 <= y
    lower = c >= 0 or (-c)**3*y <= lo**3
    return dict(level=scale["level"], K=k, source="synthetic", ambient="Euclidean",
                diagonal=str(c+rho), psi_slope=rho, positive=E["positive"],
                even=dict(dim=k+1, lower=str(c), exceptional=str(c+rho*(2*k+1))),
                odd=dict(dim=k, lower=str(c)), tolerance=upper,
                shifted_lower=lower, established=lower and upper)


def _outcome(q,scale,E,pair,bound):
    u = q["epsilon_den"]
    x,y = scale["X"],scale["Y"]
    eta = F(scale["eta"])
    _need(0 <= E["positive"][0] <= E["positive"][1] <= E["full"][1] and
          F(E["full"][1],window.GRID)**eta.denominator <= y**eta.numerator,
          "common energy")
    first = bound**u <= x
    second = (1+bound)**u <= x
    joint = pair["established"] and first and second and q["source"]=="synthetic"
    return dict(status="verified", level=scale["level"], source="synthetic",
                synthetic_C1=pair["established"],
                C1=pair["established"] if q["source"]=="synthetic" else None,
                missing_canonical_source=q["source"]=="canonical", S5_q=first, S5_one_plus_q=second,
                q=str(bound), objective_met=joint,
                conclusion="finite_joint_bound" if joint else "open")


def _stop(q):
    return dict(status="verified", objective_met=False,
                conclusion="no_admissible_level_in_range")


def produce(q):
    with ctx.workprec(176):
        r = _select(q,False)
        if r is None:
            return dict(question=deepcopy(q), root=_stop(q))
        scale = _scale(r,q)
        E = window.measure(r)
        pair = _pair(q,scale,E,False)
        g = green.produce(r,F(E["full"][1],window.GRID))
        root = _outcome(q,scale,E,pair,F(g["q"],g["grid"]))
        return dict(question=deepcopy(q), scale=scale, energy=E, pair=pair, green=g, root=root)


def review(q,proof):
    with ctx.workprec(224):
        r = _select(q,True)
        if r is None:
            _need(_same(proof,dict(question=q, root=_stop(q))),"no hit")
            return _stop(q)
        _need(type(proof) is dict and set(proof)==
              {"question","scale","energy","pair","green","root"} and
              _same(q, proof["question"]), "request")
        scale = _scale(r,q)
        _need(_same(scale,proof["scale"]), "scale")
        E = window.remeasure(r)
        _need(_same(E,proof["energy"]), "energy")
        pair = _pair(q,scale,E,True)
        _need(_same(pair,proof["pair"]), "pair")
        bound = green.review(r,F(E["full"][1],window.GRID),proof["green"])
        root = _outcome(q,scale,E,pair,bound)
        _need(_same(proof["root"],root), "joint conclusion")
        return root


def controls(q,proof):
    for name,key,value in [("changed source","source","canonical"),
                           ("changed onset","after_X",124),
                           ("wrong epsilon","epsilon_den",16)]:
        yield name,dict(q,**{key:value}),proof
    for name,part,key,value in [
            ("wrong aperture","scale","log_Y",[0,0]),
            ("wrong cutoff","pair","K",1),
            ("missing parity","pair","odd",None),
            ("copied parity","pair","odd",proof["pair"]["even"]),
            ("stale moment","energy","positive",[0,0]),
            ("missing event","energy","events",0),
            ("dropped extra interval","green","extra",0),
            ("wrong sign","green","long","local + short"),
            ("swapped level","green","level",5),
            ("dropped remainder","green","short_squared",0),
            ("claim upgrade","root","source","canonical")]:
        p = deepcopy(proof)
        p[part][key] = value
        yield name,q,p
