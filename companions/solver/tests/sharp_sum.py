"""Build the two operator witnesses and test offline interval replay."""
from copy import deepcopy
from fractions import Fraction as Q
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/"companions/discovery"))
import composition as api
import composition_bridges as alg
import recurrence_route

v = api.v
verify = v.load("check_sharp_sum").check
problem = api.read(ROOT/"qa/calculus/sharp_sum_01.json")


def leaf(native,kind,op,**args):
    goal = dict(format="encabulator/solver-goal-v1",kind=kind,op=op,**args)
    scope = v.load("check_solver_calculus").KINDS[kind]["scope"]
    req = dict(goal=goal,objective=dict(scope=scope,conclusion=dict(op=op),allowed_assumptions=[]),
               mode="direct",limits=dict(construct_work=20000,replay_work=20000,max_bits=4096,max_attempts=1))
    result = native("solver","solve",req)
    v.need(result["status"]=="checked" and result["objective_met"], "finite spectral certificate")
    return dict(question=goal,evidence=result["evidence"])


def endpoint(native,relation,contact):
    n = len(relation)
    m = list(map(Q,problem["moments"]))
    while len(m)<2*n:
        m.append(alg.dot(relation,m[-n:]))
    G = [m[i:i+n] for i in range(n)]
    K = [m[i+1:i+1+n] for i in range(n)]
    T = [[Q(i == j+1) for j in range(n-1)]+[v] for i,v in enumerate(relation)]
    R = [[x-y/8 for x,y in zip(row,other)] for row,other in zip(G,K)]
    upper = [[5*x-y for x,y in zip(row,other)] for row,other in zip(G,K)]
    def flow(M,op,**args):
        return leaf(native,"spectral.flow",op,path=[alg.show(M)],parameter="0",subspace="full",**args)
    blocks = [flow(a,"inertia",metric="identity") for a in (G,K,upper,R)]
    y = alg.solve(R,G[0])
    inverse = flow(R,"resolvent",z="0")
    # The existing orbit compiler uses integral matrices. Carry T's
    # positive denominator into the checked recurrence on scale*T.
    scale = 1 if n == 3 else 4
    goal = dict(format="encabulator/recurrence-route-problem-v1",scope="all_states",degree_cap=n,
                model=dict(matrix=alg.show([[scale*x for x in row] for row in T]),output=alg.show(G[0])))
    orbit = recurrence_route.propose(goal,dict(work=20000))
    v.need(orbit["checked"],"no orbit law")
    # Interpolate both the cleared contact polynomial and the dual from
    # their values. The verifier compares coefficients, including degree 6.
    def interpolate(k,f):
        return alg.solve([[Q(i)**j for j in range(k)] for i in range(k)],[f(Q(i)) for i in range(k)])
    h = interpolate(7,contact)
    dual = interpolate(6,lambda x: 8*(1-contact(x)/contact(Q(8)))/(8-x))
    return dict(metric=alg.show(G),operator=alg.show(T),relation=alg.show([-x for x in relation]+[1]),
                solution=alg.show(y),dual=alg.show(dual),contact=alg.show(h),blocks=blocks,
                inverse=inverse,orbit=orbit["evidence"],scale=scale)


def build(native):
    links = {}
    for kind in ("moment_border","moment_extremum","moment_annihilator"):
        request = api.read(ROOT/"companions/solver/examples/composition"/(kind+".json"))
        answer = api.solve(request,native)
        links[kind] = dict(request=request,proof=answer["proof"])
    low = endpoint(native,[Q(8),Q(-14),Q(7)],lambda x: ((x-1)*(x-2)*(x-4))**2)
    high = endpoint(native,[Q(0),Q(115,4),Q(-32),Q(41,4)],lambda x:x*(x-5)*(4*x*x-21*x+23)**2)
    tail = leaf(native,"tail.bound","geometric",first=str(4*Q(5,8)**32),ratio="5/8",threshold=32)
    return dict(predicate=problem["predicate"],problem_sha256=v.digest(problem),lower=low,upper=high,
                tail=tail,witness_links=links)


def controls(proof):
    def run(req,p,reason=None):
        p = dict(p,problem_sha256=v.digest(req))
        try:
            outcome = verify(req,p)
        except ValueError as exc:
            if reason is None:
                raise
            v.need(reason in str(exc), "not localized to "+reason+": "+str(exc))
            return
        v.need(reason is None,"accepted "+str(reason))
        return outcome
    result = run(problem,proof)
    v.need(result["interval"] == ["122/21","215/37"] and result["width"] == "1/777"
           and not result["unique"] and result["next_moments"] == ["4225","4243"], "sharp result")
    for value,target in zip(result["next_moments"],result["interval"]):
        selected = run(dict(problem,moments=problem["moments"]+[value]),proof)
        v.need(selected["unique"] and selected["interval"] == [target,target], "seventh moment")
    bad = deepcopy(proof)
    p = bad["lower"]["dual"]
    p[0],p[1] = str(Q(p[0])+9),str(Q(p[1])-4)
    run(problem,bad,"polynomial identity")
    run(dict(problem,measure="signed"),proof,"wrong measure")
    for b in ("6","8"):
        run(dict(problem,support=["0",b]),proof,"wrong measure")
    run(dict(problem,assumed_law=proof["lower"]["relation"]),proof,"unknown support")
    bad = deepcopy(proof)
    bad["upper"]["metric"],bad["lower"]["metric"]=bad["lower"]["metric"],bad["upper"]["metric"]
    run(problem,bad,"operator shape")
    bad = deepcopy(proof)
    bad["upper"]["relation"] = proof["lower"]["relation"]
    run(problem,bad,"every basis vector")
    return result


if __name__=="__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("binary",type=Path)
    p.add_argument("--out",type=Path)
    args = p.parse_args()
    output = build(api.backend(args.binary.resolve()))
    print(json.dumps(controls(output)))
    if args.out:
        args.out.write_bytes(v.raw(output))
