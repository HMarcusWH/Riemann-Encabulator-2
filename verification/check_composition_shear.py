"""Translate an independently replayed shear tower to a closed Lean theorem.

The only fragments of input used as Lean tokens are bounded decimal integers.
Parameter names become positional projections, preserving every shared use.
"""

import json
import re


MODULES = ("Boardman", "Stabilization", "Nonperiodic")
THEOREM = "RE2.Boardman.Submitted.shearResult"


def require(ok):
    if not ok:
        raise ValueError("invalid or unbound shear certificate")


def polynomial(variables, poly):
    require(type(variables) is list and len(variables) <= 8)
    require(all(type(v) is str and v != "n" and re.fullmatch("[a-z][a-z0-9_]{0,31}", v)
                for v in variables))
    indices = {v: i for i, v in enumerate(variables)}
    require(len(indices) == len(variables))
    terms = [[poly, []]] if type(poly) is int else poly
    require(type(terms) is list and len(terms) <= 16)
    summands, used = [], set()
    for term in terms:
        require(type(term) is list and len(term) == 2)
        c, factors = term
        require(type(c) is int and abs(c) <= 1_000_000)
        require(type(factors) is list and len(factors) <= 8)
        product = [f"({c} : Int)"]
        for v in factors:
            require(type(v) is str and (v == "n" or v in indices))
            if v == "n":
                product.append("(_n : Int)")
            else:
                used.add(v)
                product.append(f"(_p {indices[v]})")
        summands.append("(" + " * ".join(product) + ")")
    require(used == indices.keys())
    return "(fun _n : Nat => " + (" + ".join(summands) or "(0 : Int)") + ")"


def source(s, evidence):
    scope = dict(kind="parametric", ring="Z", index="N", grading="cochain",
                 assembly="product", filtration="tail", target="ML")
    require(type(s) is dict and s == dict(scope, variables=s.get("variables"), law=s.get("law")))
    law = s["law"]
    require(type(law) is dict and set(law) == {"type", "zeros", "shear"} and law["type"] == "shear")
    b = polynomial(s["variables"], law["shear"])
    zeros = law["zeros"]
    if zeros == {"kind": "squares"}:
        cert = dict(image=[[1, 0]], cutoff="ceil_sqrt(n)^2+1")
        formula = []
        claim = """Tower.ML allPairs (action _b squareEps) ∧ SurjectiveDifference _b squareEps ∧
    ∀ n, ∃ r, Ceiling n r ∧ ∀ a,
      Tower.Reach allPairs (action _b squareEps) (r*r+1-n) n a ↔ a.y = 0"""
        proof = """exact ⟨stable _b squareEps ((classify _b squareEps).mp (squares _b)),
    squares _b, squareCutoff _b⟩"""
    else:
        require(type(zeros) is dict and set(zeros) == {"kind", "levels"} and zeros["kind"] == "finite")
        levels = zeros["levels"]
        require(type(levels) is list and len(levels) <= 64)
        require(all(type(i) is int and 0 <= i <= 1_000_000 for i in levels))
        require(levels == sorted(set(levels)))
        start = levels[-1] + 1 if levels else 0
        cert = dict(start=start, rhs=[1, 0], modulus_base=4)
        formula = [dict(test="zero", terms=[[1, []]])]
        claim = f"""let _e := finiteEps {levels}
    ¬ Tower.ML allPairs (action _b _e) ∧ ¬ SurjectiveDifference _b _e ∧
    ¬ ∃ x : Nat → Pair, ∀ n, x n - action _b _e n (x (n+1)) = rhs {start} n"""
        proof = f"""have tail := finalZero {levels} {start} (by decide)
  exact ⟨fun h => fails _b _e {start} tail (ofML _b _e h), fails _b _e {start} tail,
    obstruction _b _e {start} tail⟩"""
    # Reject even Python's bool/int aliases in a submitted certificate.
    require(type(evidence) is dict)
    expected = [cert, formula]
    actual = [evidence.get("certificate"), evidence.get("formula")]
    require(json.dumps(actual, sort_keys=True) == json.dumps(expected, sort_keys=True))
    return f"""import Nonperiodic

namespace RE2.Boardman.Submitted
open Shear

theorem shearResult (_p : Nat → Int) :
    let _b := {b}
    {claim} := by
  intro _b{'' if not formula else ' _e'}
  {proof}

end RE2.Boardman.Submitted
"""
