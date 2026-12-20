"""Audit claims.json: dependencies exist, graph acyclic, no unconditional claim rests on
OPEN/CONJECTURED/CONDITIONAL/REFUTED claims; list proved claims that rest (transitively)
on UNVERIFIED_DEPENDENCY citations. Run: python3 -I tests/audit_claims.py"""
import json, pathlib
C = json.loads((pathlib.Path(__file__).resolve().parents[1] / "claims.json").read_text())["claims"]
g = {c["id"]: c["dependencies"] for c in C}; st = {c["id"]: c["status"] for c in C}
assert all(d in g for ds in g.values() for d in ds), "missing dependency"
def closure(u, seen=None, path=()):
    seen = set() if seen is None else seen
    for v in g[u]:
        assert v not in path, f"cycle via {path + (v,)}"
        if v not in seen:
            seen.add(v); closure(v, seen, path + (v,))
    return seen
strong = ("PROVED_UNCONDITIONAL", "FORMALLY_VERIFIED", "COMPUTATIONALLY_VERIFIED")
for c in C:
    cl = closure(c["id"], path=(c["id"],))
    if c["status"] in strong:
        bad = [d for d in cl if st[d] in ("OPEN", "CONJECTURED", "PROVED_CONDITIONAL", "REFUTED")]
        assert not bad, (c["id"], bad)
        unv = sorted(d for d in cl if st[d] == "UNVERIFIED_DEPENDENCY")
        if unv: print(f"{c['id']:8} rests on unverified citations: {', '.join(unv)}")
print("audit ok:", len(C), "claims, acyclic, no unconditional claim depends on open/conditional claims")
