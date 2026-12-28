"""Replay old bytes, cross requests and recompute without changing the allowlist."""
from collections import Counter
import json
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
BASE = HERE.parent/"pr64"
frozen = runpy.run_path(str(BASE/"closure.py"))
read = frozen["read"]
report = read(BASE/"results/closure.json")
pairs = read(BASE/"results/proofs.json")
old = frozen["verify"](report,pairs)
c = runpy.run_path(str(HERE.parents[2]/"companions/discovery/composition.py"))
v = c["v"]
binary = c["backend"](Path(sys.argv[1]).resolve())
stats = Counter()
for i, ((q,proof),(row,expected)) in enumerate(zip(pairs,frozen["questions"](report),strict=True)):
    assert q==expected
    wrong=pairs[(i+1)%len(pairs)][1]
    try:
        v.check(q,wrong)
    except ValueError:
        stats["rejected"]+=1
    else:
        raise AssertionError("mismatched proof")
    out=c["solve"](q,binary)
    assert out["status"]=="checked", row["name"]
    receipt=v.check(q,out["proof"])
    result=receipt["conclusion"]
    assert v.raw(result)==v.raw(row["conclusion"]),row["name"]
    stats[result["status"]]+=1
    if (result.get("convergence") or {}).get("strong") is True:
        stats["strong"]+=1
assert len(pairs)==48 and stats==Counter(certified=26,obstructed=22,strong=10,rejected=48),stats
print(json.dumps(dict(archived=old, fresh=stats),sort_keys=True))
