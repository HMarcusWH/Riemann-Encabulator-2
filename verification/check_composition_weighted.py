"""Bind a replayed weighted-shift certificate to its Lean statement.

Lean checks the displayed monomial conditions against *all* bounded paths
of the actual graph, independently of the producer's cycle enumeration.
The replay checker handles cycle provenance and assignment witnesses.
"""

import re

MODULES = (
    "Boardman",
    "QuotientLayers",
    "ObstructionTransport",
    "ObstructionIso",
    "FilteredContraction",
    "CompressionLayers",
    "IndexedCompression",
    "Completion",
    "IntegralCoordinates",
    "CausalSchur",
    "CausalTarget",
    "CausalSupport",
    "WeightedShift",
)


def need(ok):
    if not ok:
        raise ValueError("invalid weighted-shift theorem input")


def bounded(n, lo=-1_000_000, hi=1_000_000):
    return type(n) is int and lo <= n <= hi


def formula(clauses, names):
    need(type(clauses) is list and len(clauses) <= 32)
    parts = []
    for c in clauses:
        need(type(c) is dict and set(c) == {"test", "terms"} and c["test"] == "zero")
        terms = c["terms"]
        need(type(terms) is list and len(terms) == 1)
        term = terms[0]
        need(type(term) is list and len(term) == 2 and bounded(term[0], 1, 1))
        xs = term[1]
        need(type(xs) is list and len(xs) <= len(names))
        need(all(type(v) is str and v in names for v in xs) and sorted(set(xs)) == xs)
        product = " * ".join(names[v] for v in xs) or "1"
        parts.append(f"(({product} : Int) = 0)")
    return " ∧ ".join(parts) or "True"


def paths(successor, weights):
    """Expose the reducible disjunction of zero tests on each r-edge path."""
    out = []
    for i in range(len(successor)):
        tests = []
        for _ in successor:
            tests.append(f"({weights[i]} : Int) = 0")
            i = successor[i]
        out.append("(" + " ∨ ".join(tests + ["False"]) + ")")
    return " ∧\n      ".join(out + ["True"])


def source(s, evidence):
    for k, v in (
        ("kind", "parametric"),
        ("ring", "Z"),
        ("index", "N"),
        ("grading", "cochain"),
        ("filtration", "tail"),
        ("target", "ordinary_cohomology"),
    ):
        need(s[k] == v)
    need(s["assembly"] in ("product", "sum"))
    product = s["assembly"] == "product"
    a = s["law"]
    need(a["type"] == "shift" and a["block"] in ("pivot", "torsion"))
    torsion = a["block"] == "torsion"
    nxt = a["successor"]
    need(type(nxt) is list and 1 <= len(nxt) <= 32)
    n = len(nxt)
    need(all(bounded(i, 0, n - 1) for i in nxt))
    for k in ("q", "d", "weights"):
        need(type(a[k]) is list and len(a[k]) == n)
    need(all(bounded(x, 1) for x in a["q"] + a["d"]))
    variables = s["variables"]
    need(type(variables) is list and len(variables) <= 8)
    need(all(type(v) is str and v != "n" and re.fullmatch("[a-z][a-z0-9_]{0,31}", v) for v in variables))
    # Prefix every validated identifier, so even 'def' is an ordinary binder.
    names = {v: f"v{i}_{v}" for i, v in enumerate(variables)}
    need(len(names) == len(variables))
    need(all(bounded(x) or type(x) is str and x in names for x in a["weights"]))
    need(set(names) == {x for x in a["weights"] if type(x) is str})
    weights = [str(x) if type(x) is int else names[x] for x in a["weights"]]
    certificate = evidence["certificate"]
    need(bounded(certificate["residual"], 2, 2) if torsion else certificate["residual"] is None)
    pivot = formula(certificate["pivot_formula"], names)
    answer = formula(evidence["formula"], names)
    need(not product or pivot == "True")
    need(answer == ("((1 : Int) = 0)" if torsion and not product else pivot))
    args = " ".join(names.values())
    binders = f" ({args} : Int)" if args else ""
    w = f"(weights {args})" if args else "weights"
    edges = ", ".join(f"⟨{i},by decide⟩" for i in nxt)
    q = ", ".join(str(i - 1) for i in a["q"])
    d = ", ".join(str(i - 1) for i in a["d"])
    result = f"""import WeightedShift
namespace RE2.ConditionInstance
open RE2.Compression.WeightedShift
set_option maxHeartbeats 8000000
set_option maxRecDepth 8192

def graph : Graph {n} where
  next i := [{edges}].getD i.val ⟨0,by decide⟩
  q i := Nat.succ ([{q}].getD i.val 0)
  d i := Nat.succ ([{d}].getD i.val 0)
  mult _ := Nat.zero_lt_succ _
  delay _ := Nat.zero_lt_succ _

def weights{binders} (i : Fin {n}) : Int := [{", ".join(weights)}].getD i.val 0

theorem strong_iff{binders} :
    StrongToCoker ({"productA" if product else "sumA"} graph {w}) ↔ {pivot} := """
    if product:
        result += f"⟨fun _ => trivial,fun _ => product_strong graph {w}⟩\n"
    else:
        result += f"""by
  rw [sum_strong_iff,path_test]
  simp only [Fin.forall_fin_succ, Fin.forall_fin_zero]
  change ({paths(nxt, weights)}) ↔ _
  simp only [{"Int.mul_eq_zero, " if "*" in pivot else ""}or_false] <;> grind
"""
    if not variables and not torsion:
        target = f"StrongToCoker ({'productA' if product else 'sumA'} graph {w})"
        if pivot=="True":
            result+=f"\ntheorem specialized : {target} := strong_iff.mpr trivial\n"
        else:
            result+=f"\ntheorem specialized : ¬ {target} := fun h => (by decide : ¬ {pivot}) (strong_iff.mp h)\n"
    if torsion:
        result += f"\ntheorem torsion{binders} :\n"
        if product:
            result += f"""    ProductTorsion graph {w} ↔ {answer} :=
  ⟨fun _ => trivial,fun _ => product_block graph {w}⟩
"""
        else:
            result += f"""    StrongToCoker (block (sumA graph {w})) ↔ {answer} :=
  iff_of_false (sum_block graph {w} ⟨0,by decide⟩).2 (by decide)
"""
    return result + "end RE2.ConditionInstance\n"
