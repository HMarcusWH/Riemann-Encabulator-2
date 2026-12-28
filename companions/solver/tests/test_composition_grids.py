"""Exhaust small recurrence grids against a finite-state orbit calculation.

Pass the release encabulator-solver executable. The reference computation
uses transient and periodic supports instead of the solver's rectangle test.
"""
import importlib.util
from itertools import product
import json
from pathlib import Path
import sys

if not __debug__:
    raise RuntimeError("The audit requires Python assertions")
repo = Path(__file__).resolve().parents[3]
spec = importlib.util.spec_from_file_location('coordinator', repo/'companions/discovery/composition.py')
coordinator = importlib.util.module_from_spec(spec)
spec.loader.exec_module(coordinator)
native = coordinator.backend(sys.argv[1])
req = coordinator.read(repo/'companions/solver/examples/composition/indexed_couple.json')
subject = req["objects"][req["subject"]]
subject["target"] = "limit"
bar = subject["couple"]["bars"][0]


def orbit(coeff, p):
    """Enumerate the functional taking an initial state to the next observation."""
    v = (1,) + (0,)*(len(coeff)-1)
    seen, hist = {}, []
    while v not in seen:
        seen[v] = len(hist)
        hist.append(v)
        v = tuple((w+v[-1]*k) % p for w,k in zip((0,)+v[:-1],coeff,strict=True))
    start = seen[v]
    return hist[:start], hist[start:]


def nested(xx, yy, present):
    """Longest strictly increasing chain of nonzero coordinates."""
    prev = [0]*(len(yy)+1)
    for x in xx:
        row = [0]
        for j,y in enumerate(yy):
            row.append(max(prev[j+1],row[-1],prev[j]+int(present(x,y))))
        prev = row
    return prev[-1]


def audit(p,d,e,u,v,seed):
    a,b = orbit(u,p)
    c,f = orbit(v,p)
    def present(x,y):
        return sum(x[i]*seed[i][j]*y[j] for i in range(d) for j in range(e)) % p != 0
    def support(x,y):
        return any(present(i,j) for i in x for j in y)
    long_u = support(b,c+f)
    long_v = support(a+b,f)
    diagonal = support(b,f)
    cap = None if diagonal else max(d,e)
    # A chain of length k can be compressed into at most k periods per axis.
    # In a vanishing quadrant each step has at least one transient coordinate.
    if cap is not None:
        length = nested(a+b*(cap+1),c+f*(cap+1),present)
        assert length <= cap
    else:
        length = 'unbounded'
    bar.update(prime=p, u=list(u), v=list(v), seed=list(map(list,seed)))
    facts = coordinator.v.load("check_boardman_couples").certify(subject["couple"])
    answer = coordinator.solve(req, native)
    assert answer["status"] == ("open" if long_v or diagonal else "checked")
    if answer["objective_met"]:
        verdict = coordinator.v.check(req, answer["proof"])
        assert verdict["conclusion"]["conditional"]
        assert verdict["conclusion"]["obstruction_route"] == "crossing"
    else:
        assert answer["proof"] is None and "RE_zero" in answer["missing"], answer["missing"]
    r=facts['rows'][0]
    assert (r['unbounded_u'],r['unbounded_v']) == (long_u,long_v)
    assert r['nested_crossing_cap'] == cap
    assert facts['crossing'] == facts['W_zero'] == (not diagonal)
    assert facts['RE_zero'] == facts['derived_limit_zero'] == (not long_v)
    assert answer['objective_met'] == (not diagonal and not long_v)
    return [p,d,e,''.join(map(str,u)),''.join(map(str,v)),''.join(str(z) for line in seed for z in line),
            len(a),len(b),len(c),len(f),cap,length,int(not diagonal),int(not long_v),int(answer['objective_met'])]


sizes = [(2,1,1),(2,1,2),(2,2,1),(2,2,2),(3,1,1),(3,1,2),(3,2,1),(5,1,1)]
rows = []
for p,d,e in sizes:
    for inputs in product(range(p), repeat=d+e+d*e):
        u,v = inputs[:d],inputs[d:d+e]
        seed = [inputs[i:i+e] for i in range(d+e,len(inputs),e)]
        rows.append(audit(p,d,e,u,v,seed))
summary = dict(total=len(rows), strong=sum(r[-1] for r in rows),
               cycle_blocks=sum(r[-3] and not r[-2] for r in rows),
               diagonal=sum(not r[-3] for r in rows),
               tight_caps=sum(r[-5]==r[-4] for r in rows))
assert summary == dict(total=966, strong=352, cycle_blocks=169, diagonal=445, tight_caps=119)
print(json.dumps(summary, sort_keys=True))
