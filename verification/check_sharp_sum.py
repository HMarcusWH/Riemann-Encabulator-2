"""Independent offline verifier for the sharp interval under six moment constraints.

In the G inner product, T is self-adjoint and 0 <= T <= 5I. Its spectral
measure at e_0 is finite and nonnegative. Every intermediate value is attained
by a convex combination. No all-index law is assumed for the unknown measure.
"""
from fractions import Fraction as Q
import argparse
import importlib.util
import json
from pathlib import Path


def load(name):
    spec = importlib.util.spec_from_file_location(name,Path(__file__).with_name(name+".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


v = load("check_composition")
solver = v.load("check_solver")
q = v.load("check_solver_calculus").q
need = v.need
RULE = "interval_polynomial_sandwich_v1"


def dot(x,y):
    return sum(a*b for a,b in zip(x,y,strict=True))


def act(A,x):
    return [dot(row,x) for row in A]


def mul(A,B):
    return [act(list(zip(*B)),row) for row in A]


def wire(A):
    return [list(map(str,row)) for row in A]


def combine(A,B,c):
    return [[x+c*y for x,y in zip(row,col,strict=True)] for row,col in zip(A,B,strict=True)]


def squared(poly):
    ans = [Q(0)]*(2*len(poly)-1)
    for i,x in enumerate(poly):
        for j,y in enumerate(poly):
            ans[i+j] += x*y
    return ans


def evaluate(poly,x):
    return sum(c*x**i for i,c in enumerate(poly))


def leaf(data, kind, op, **args):
    v.fields(data, "question evidence")
    expected = dict(format="encabulator/solver-goal-v1", kind=kind, op=op, **args)
    need(v.raw(expected) == v.raw(data["question"]), "different operator question")
    return solver.check(expected,data["evidence"],4096,max_work=20000)[0]


def check_endpoint(label, ep, m):
    v.fields(ep, "metric operator relation solution dual contact blocks inverse orbit scale")
    low = label == "lower"
    n = 3 if low else 4
    I = [[Q(i == j) for j in range(n)] for i in range(n)]
    A,G = [[[q(x) for x in row] for row in ep[key]] for key in ("operator","metric")]
    need(all(len(M) == n and all(len(row) == n for row in M) for M in (A,G)), "operator shape")
    K = mul(G,A)
    need(wire(G) == wire(zip(*G)) and wire(K) == wire(zip(*K)), "wrong metric or nonsymmetric product")
    B = combine(G,K,-Q(1,8))
    # Nonnegative inertia of the complete endpoint blocks also handles
    # their zero modes. Never invert a singular support constraint.
    blocks = [G,K,combine([[5*x for x in row] for row in G], K,-1),B]
    for i,(M,proof) in enumerate(zip(blocks,ep["blocks"],strict=True)):
        verdict = leaf(proof,"spectral.flow","inertia",path=[wire(M)],parameter="0",subspace="full",
                       metric="identity")
        pos,neg,null = verdict["counts"]
        need(neg == 0 and pos+null == n and (i in (1,2) or not null), "support or positive metric")
        if null:
            # A positive (n-1) pivot and nullity one certify range
            # compatibility and a zero scalar Schur complement.
            need(not low and null == 1, "unexpected singular support block")
            top = [a[:-1] for a in M[:-1]]
            need(v.load("check_solver_calculus").helper("operator").inertia(top) == [n-1,0,0],
                 "singular support pivot")
    sequence = []
    powers = [I]
    for k in range(7):
        sequence.append(mul(G,powers[-1])[0][0])
        powers.append(mul(A,powers[-1]))
    need(sequence[:6] == m, "operator differs on a measured moment")
    rel = list(map(q,ep["relation"]))
    need(len(rel) == n+1 and rel[-1] == 1 and
         all(sum(rel[k]*powers[k][i][j] for k in range(n+1)) == 0
             for i in range(n) for j in range(n)), "recurrence required on every basis vector")
    scale = ep["scale"]
    need(type(scale) is int and scale == (1 if low else 4), "operator scale")
    problem = dict(format="encabulator/recurrence-route-problem-v1",scope="all_states",degree_cap=n,
                   model=dict(matrix=wire([[scale*x for x in row] for row in A]), output=list(map(str,G[0]))))
    law = v.load("check_recurrence_route").check(problem,ep["orbit"])
    need(law["status"] == "verified" and law["law"]["taps"] == [str(x*scale**(n-i)) for i,x in enumerate(rel)],"wrong operator law")
    inverse = leaf(ep["inverse"],"spectral.flow","resolvent",path=[wire(B)],parameter="0",z="0",subspace="full")
    y = list(map(q,ep["solution"]))
    need(act([list(map(q,r)) for r in inverse["inverse"]],G[0]) == y
         and act(combine(I,A,-Q(1,8)),y) == I[0],"resolvent equation")
    value = dot(G[0],y)
    # P^2 >= 0 while x(x-5)Q^2 <= 0 throughout [0,5].
    h = squared([-8,14,-7,1]) if low else squared([23,-21,4])
    if not low:
        h = [0]+[-5*x for x in h]+[0]
        for j,p in enumerate(squared([23,-21,4])):
            h[j+2] += p
    price = evaluate(h,8)
    need(price > 0 and ep["contact"] == list(map(str,h)), "wrong contact sign or factors")
    dual = list(map(q,ep["dual"]))
    need(len(dual)==6 and dot(dual,m)==value, "different dual or endpoint")
    # Coefficient comparison of (8-x)p(x)=8(1-H(x)/H(8)).
    for j in range(7):
        need(8*(dual[j] if j<6 else 0)-(dual[j-1] if j else 0)
             == 8*((j==0)-h[j]/price), "polynomial identity")
    need(dot(h,sequence)==0, "extremizer fails contact")
    return value, sequence[6], h


def check(problem,proof):
    v.strict(problem)
    v.strict(proof)
    v.fields(problem,"id predicate measure support moments kernel assumed_law tail_from")
    need(problem["id"]=="sharp_sum_01" and problem["predicate"]==RULE and problem["assumed_law"] is None,
         "unknown support does not supply a law")
    need(problem["measure"]=="finite_nonnegative" and problem["support"]==["0","5"]
         and problem["kernel"]==dict(numerator="8",denominator=["8","-1"]), "wrong measure or kernel")
    need(problem["moments"][:6]==["4","9","25","81","289","1089"] and len(problem["moments"]) in (6,7)
         and problem["tail_from"] == 32, "wrong sample scope")
    v.fields(proof,"predicate problem_sha256 lower upper tail witness_links")
    need(proof["predicate"]==RULE and proof["problem_sha256"]==v.digest(problem), "wrong question")
    m = list(map(q,problem["moments"]))
    a,b = check_endpoint("lower",proof["lower"],m[:6]),check_endpoint("upper",proof["upper"],m[:6])
    need(a[0] < b[0] and a[1] < b[1] and dot(a[2],m[:6]+[b[1]]) == 18,"unproved separation")
    links = proof["witness_links"]
    v.fields(links,"moment_border moment_extremum moment_annihilator")
    for kind, pair in links.items():
        v.fields(pair,"request proof")
        req = pair["request"]
        s = v.validate(req)
        need(s["kind"] == kind and s["data"]["nodes"] == ["1","2","4"]
             and s["data"]["masses"] == ["1","2","1"], "unrelated finite witness")
        result = v.check(req,pair["proof"])
        need(result["objective_met"], "finite witness premise")
        claim = result["conclusion"]
        need({"moment_border":claim.get("determinant")=="72",
              "moment_extremum":claim.get("recovered")==["1","2","1"],
              "moment_annihilator":claim.get("taps")==proof["lower"]["relation"]}[kind],
             "incompatible lower witness")
    tail = leaf(proof["tail"],"tail.bound","geometric",first=str(m[0]*Q(5,8)**32),ratio="5/8",threshold=32)
    need(Q(tail["upper"])==m[0]*Q(5,8)**32/(1-Q(5,8)), "geometric majorant")
    low, high = a[0],b[0]
    if len(m)==7:
        contact = [x for x in (a,b) if dot(x[2],m)==0]
        need(len(contact)==1, "seventh moment does not select an endpoint")
        low = high = contact[0][0]
    return dict(interval=[str(low),str(high)],width=str(high-low),unique=low==high,
                next_moments=[str(a[1]),str(b[1])],tail_from_32=tail["upper"],
                attainable="convex_mixtures",predicate=RULE)


if __name__=="__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("problem",type=Path)
    p.add_argument("proof",type=Path)
    a = p.parse_args()
    print(json.dumps(check(json.loads(a.problem.read_bytes()),json.loads(a.proof.read_bytes()))))
