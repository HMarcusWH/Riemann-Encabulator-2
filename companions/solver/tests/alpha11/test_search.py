"""Exhaust both authorized routes, rule subsets, order hints and tiny budgets."""
from copy import deepcopy
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
c = runpy.run_path(str(HERE/"test_sources.py"))
q, other = (c["question"](name) for name in ("IF2","IF2-P"))
call = c["c"]["backend"](Path(sys.argv[1]).resolve())
v = c["v"]
assert q["objects"] == other["objects"]
auth = [r["policy"]["allowed_operations"] for r in (q,other)]
q["objective"]["required_rule"] = None
q["objective"]["formal"] = False
pruned = shared = checked = 0

for mask in range(1,4):
    q["policy"]["allowed_operations"] = sum((a for i,a in enumerate(auth) if mask & (1<<i)), [])
    for hint in ([],["derived_source"],["projected_refutation"]):
        q["policy"]["preferred_strategies"] = hint
        for n in range(1,8):
            q["limits"]["max_attempts"] = n
            got = call("composition","solve",q)
            feasible = bool(mask & 2) and n >= 4
            assert (got["status"]=="constructed")==feasible,(mask,hint,n,got["trace"])
            assert got["work"]["attempts"]<=n
            if feasible:
                assert got["candidate"]["strategy"]=="projected_refutation"
                assert got["work"]["attempts"] == 4
                if any(step["event"]=="shared" for step in got["trace"]):
                    shared+=1
                    assert got["trace"][0]["missing"]==["infinite_inverse"]
                checked+=1
            else:
                pruned+=1
assert shared>0
print("checked", checked, "shared", shared, "open", pruned)

# Rechecking the chosen minor must not invoke automatic pivot discovery.
automatic=c["question"]("CA5")
got=call("composition","solve",automatic)
cert=got["candidate"]["nodes"][0]["evidence"]
ic=v.load("check_ic")
ic.automatic_pivot=lambda *a: (_ for _ in ()).throw(AssertionError("unexpected search"))
source=automatic["objects"]["problem"]["source"]
ic.check(source,cert,chosen=True)
for selection in [[-1,0],[0,True],[0,99],dict(rows=[0,0],columns=[0,1]),None]:
    wrong=deepcopy(cert)
    wrong["witness"]["selected"]=selection
    c["reject"](lambda:ic.check(source,wrong,chosen=True))
print("chosen pivot replay OK")

# A unit in a power series can leave an infinite residual. On this family
# the first minor gives -t*z/(1+t*z) up to sign, and the next gives -t*z.
# The same prescribed first pivot has no such freedom.
for t in (1, -3, 5, 17):
    q = c["question"]("CA5")
    src = q["objects"]["problem"]["source"]
    src["bands"] = [[["1", "1"], ["1", "1"]], [[str(t), "0"], ["0", "0"]]]
    q["limits"]["max_attempts"] = 6
    r = call("composition", "solve", q)
    pivot, selected = r["trace"]
    assert pivot["event"] == "backtrack" and pivot["reason"] == "residual_model"
    assert pivot["discarded"] == [0, 0] and pivot["selected"] == [0, 1]
    assert pivot["attempts_remaining"] == 4 and selected["attempts"] == 6
    assert r == call("composition", "solve", q)
    nodes = r["candidate"]["nodes"]
    assert nodes[-1]["evidence"]["torsion"] == ([str(abs(t))] if abs(t) > 1 else [])
    accepted = dict(request=q, candidate=r["candidate"])
    assert call("composition", "check", accepted)["requires_lean"]
    forged = deepcopy(accepted)
    forged["candidate"]["nodes"][0]["evidence"]["witness"]["selected"] = [0, 0]
    c["reject"](lambda:call("composition", "check", forged))
    tiny = deepcopy(q)
    tiny["limits"]["max_attempts"] = 1
    interrupted = call("composition", "solve", tiny)
    assert interrupted["missing"] == ["max_attempts"]
    resumed = call("composition", "continue", dict(request=q, checkpoint=interrupted["checkpoint"]))
    assert resumed["candidate"] == r["candidate"] and resumed["work"]["attempts"] == 6
    fixed = deepcopy(q)
    fixed["objects"]["problem"]["source"]["cells"] = [[1, 1, 1]]
    refused = call("composition", "solve", fixed)
    assert refused["status"] == "open" and refused["missing"] == ["residual_model"]
    assert not any(step["event"] == "backtrack" for step in refused["trace"])
print("4 automatic pivot repairs, prescribed controls and checkpoint replays passed")
