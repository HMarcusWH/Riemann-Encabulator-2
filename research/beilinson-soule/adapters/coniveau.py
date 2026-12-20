"""Route F: support calculus for the coniveau spectral sequence (abstract model).

For X smooth of dimension n over a field, with Q coefficients,
    E_1^{a,b} = (+)_{x in X^(a)} H^{b-a}(k(x), Q(q-a))  =>  H^{a+b}(X, Q(q)).
Residue fields of codimension-a points have transcendence degree n-a over the base.

Given a total degree p <= 0 and weight q >= 1, list every E_1 term that can
contribute to total degrees p-1, p, p+1 (the only ones that touch H^p through
d_r), and classify each by what is needed to kill it:
  'auto'       : vanishes for every field (weight <= 1 facts),
  'lower'      : needs (weak or strong) BS for fields of smaller transcendence degree,
  'generic'    : the generic-point term H^p(k(X), Q(q)) itself.
Output: for each (n, q, p), whether all non-generic terms in total degree p and
p-1 are 'auto' or 'lower' -- i.e. whether H^p(X) ~ H^p(k(X)) follows from BS in
lower transcendence degree. This is a finite bookkeeping check of Kahn Lemma 6.
"""
from __future__ import annotations

import json


def kill(weight: int, degree: int) -> str:
    if weight < 0:
        return "auto"  # Q(w) = 0 for w < 0 on smooth schemes
    if weight == 0:
        return "auto" if degree != 0 else "NONZERO"
    if weight == 1:
        return "auto" if degree != 1 else "NONZERO"
    return "lower" if degree <= 0 else "NONZERO"


def analyse(n: int, q: int, p: int):
    rows = []
    for total in (p - 1, p, p + 1):
        for a in range(1, n + 1):
            b = total - a
            w, d = q - a, b - a  # coefficient weight and degree on the residue field
            rows.append({"total": total, "a": a, "b": b, "weight": w, "degree": d, "status": kill(w, d)})
    # H^p(X) -> H^p(k(X)) is an isomorphism if every a>=1 term in totals p and p+1 dies
    # (p: no contribution to H^p(X) beyond column 0; p+1: no target for d_r out of E^{0,p}).
    # Terms of total p-1 matter for injectivity of E^{0,p-1} only, recorded for completeness.
    ok = all(r["status"] != "NONZERO" for r in rows if r["total"] in (p, p + 1))
    return {"n": n, "q": q, "p": p, "iso_given_lower_BS": ok, "terms": rows}


if __name__ == "__main__":
    out = [analyse(n, q, p) for n in range(1, 5) for q in range(1, 6) for p in range(-3, 1)]
    bad = [(r["n"], r["q"], r["p"]) for r in out if not r["iso_given_lower_BS"]]
    print(json.dumps({"cases": len(out), "failures": bad, "detail": out}, indent=1))
