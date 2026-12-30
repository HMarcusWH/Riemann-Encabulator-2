"""B07 comparison. Producer requires SymPy. Review uses integers, Fractions and Z3."""
from copy import deepcopy
from fractions import Fraction
from math import isqrt


def request():
    return {
        "goal": "B07/specialized_conjunction/v1",
        "scope": ["one_family", "one_assignment", "both_conditions"],
        "family": {
            "ring": "Z", "variables": ["a", "b"], "index": "N",
            "operator": "I-T", "filtration": "tail", "assembly": "sum",
            "successor": [1, 0], "weights": ["a", "b"],
            "q": [2, 2], "d": [1, 1],
        },
        "assignment": [0, 7],
        "moment": {
            "measure": "Lebesgue", "interval": [1, 2],
            "amplitude": "a", "affine_factor": [1, 0], "upper": 1,
        },
    }


def _require(ok, label):
    if not ok:
        raise ValueError(f"B07 invalid {label}")


def _same(x, y):
    """Closed JSON equality, including true versus 1."""
    if type(x) is not type(y):
        return False
    if isinstance(y, dict):
        return x.keys() == y.keys() and all(_same(x[k], v) for k, v in y.items())
    if isinstance(y, list):
        return len(x) == len(y) and all(_same(a, b) for a, b in zip(x, y))
    return x == y


def _validate(q):
    def ints(xs, n, lo=-(10**6), hi=10**6):
        return (type(xs) is list and len(xs) == n
                and all(type(i) is int and lo <= i <= hi for i in xs))

    base = request()
    _require(type(q) is dict and q.keys() == base.keys(), "request")
    f, m = q["family"], q["moment"]
    for key in ("family", "moment"):
        _require(type(q[key]) is dict and q[key].keys() == base[key].keys(), key)
    _require(f["assembly"] in ("sum", "product"), "assembly")
    _require(type(f["weights"]) is list and 1 <= len(f["weights"]) <= 12, "states")
    n = len(f["weights"])
    _require(all(w in ("a", "b") for w in f["weights"]), "weights")
    _require(ints(f["successor"], n, 0, n - 1), "successor")
    _require(all(ints(f[k], n, 1) for k in ("q", "d")), "strict advance")
    _require(ints(q["assignment"], 2), "integer assignment")
    _require(ints(m["interval"], 2) and m["interval"][0] < m["interval"][1], "interval")
    _require(ints(m["affine_factor"], 2) and any(m["affine_factor"]), "factor")
    _require(ints([m["upper"]], 1, 0), "budget")
    base["assignment"] = q["assignment"]
    for key, fields in [("family", ("assembly", "weights", "successor", "q", "d")),
                        ("moment", ("interval", "affine_factor", "upper"))]:
        for field in fields:
            base[key][field] = q[key][field]
    _require(_same(q, base), "conventions or quantifiers")


def produce(q):
    """Raise the symbolic transition to the number of states, then integrate."""
    import sympy as sp

    _validate(q)
    f, m = q["family"], q["moment"]
    a, b = sp.symbols("a b", integer=True)
    t = sp.Symbol("t", real=True)
    symbols = {"a": a, "b": b}
    n = len(f["weights"])
    step = sp.zeros(n)
    for i, j in enumerate(f["successor"]):
        step[j, i] = symbols[f["weights"][i]]
    clauses = set()
    if f["assembly"] == "sum":
        for z in step ** n:
            if z != 0:
                clauses.add("".join(sorted(str(x) for x in z.free_symbols)))
        if len(clauses) > 1:
            clauses.discard("ab")  # zero of either singleton implies ab = 0
    condition = sp.And(*(sp.Eq(sp.prod(symbols[v] for v in clause), 0)
                         for clause in clauses))
    vals = dict(zip([a, b], q["assignment"]))
    admissible = bool(condition.subs(vals))
    c, d = m["affine_factor"]
    moment = sp.integrate((a * (c + d*t))**2, (t, *m["interval"]))
    value = moment.subs(vals)
    coefficient = sp.cancel(moment / a**2)
    radius = int(sp.floor(sp.sqrt(m["upper"] / coefficient)))
    budget = bool(value <= m["upper"])
    return {
        "question": deepcopy(q),
        "family": {"equivalence": True, "zero_products": sorted(clauses)},
        "assignment": {"point": q["assignment"][:], "admissible": admissible},
        "moment": {"coefficient": str(coefficient), "value": str(value)},
        "energy": {"abs_a_at_most": radius, "within": budget},
        "joined": {"point": q["assignment"][:], "both": admissible and budget},
        "root": {"predicate": q["goal"], "objective_met": admissible and budget},
    }


def _cycle_weights(f):
    """Enumerate functional-graph cycles independently of symbolic powers."""
    if f["assembly"] == "product":
        return []
    cycles = set()
    for start in range(len(f["successor"])):
        path = []
        i = start
        while i not in path:
            path.append(i)
            i = f["successor"][i]
        cycles.add("".join(sorted({f["weights"][j] for j in path[path.index(i):]})))
    return sorted(c for c in cycles if not any(set(x) < set(c) for x in cycles))


def _prove_equivalence(f, clauses, coefficient, bound, radius):
    """Challenge the derived predicate on all Z² via quantifier-free SMT."""
    from z3bridge import check

    # A cycle survives exactly when it remains after pruning all zero-weight edges.
    cases = []
    for az in (True, False):
        for bz in (True, False):
            live = {"a": not az, "b": not bz}
            nodes = set(range(len(f["weights"])))
            while True:
                keep = {f["successor"][i] for i in nodes if live[f["weights"][i]]}
                if keep == nodes:
                    break
                nodes = keep
            if nodes and f["assembly"] == "sum":
                continue
            pa = "(= a 0)" if az else "(distinct a 0)"
            pb = "(= b 0)" if bz else "(distinct b 0)"
            cases.append(f"(and {pa} {pb})")
    support = "(or " + " ".join(cases) + ")"
    energy = f"(<= (* {coefficient.numerator} a a) {bound * coefficient.denominator})"
    tests = ["(= (* a b) 0)" if c == "ab" else f"(= {c} 0)" for c in clauses]
    claim = f"(and (<= (- {radius}) a) (<= a {radius}) {' '.join(tests)})"
    query = f"""(set-logic QF_NIA)
(declare-const a Int)
(declare-const b Int)
(assert (xor (and {support} {energy}) {claim}))"""
    _require(check(query) == "unsat", "symbolic equivalence")


def review(q, proof):
    """Check all roles against the externally retained request, without SymPy."""
    _validate(q)
    f, m = q["family"], q["moment"]
    clauses = _cycle_weights(f)
    values = dict(zip(f["variables"], q["assignment"]))
    ok = all(any(values[v] == 0 for v in clause) for clause in clauses)
    c, d = m["affine_factor"]
    lo, hi = m["interval"]
    # Simpson's exact rule on a quadratic, using doubled midpoint coordinates.
    u, v = c + d*lo, c + d*hi
    coeff = Fraction((hi-lo) * (u*u + (u+v)**2 + v*v), 6)
    value = coeff * values["a"]**2
    radius = isqrt(m["upper"] // coeff)
    within = abs(values["a"]) <= radius
    expected = {
        "question": q,
        "family": {"equivalence": True, "zero_products": clauses},
        "assignment": {"point": q["assignment"], "admissible": ok},
        "moment": {"coefficient": str(coeff), "value": str(value)},
        "energy": {"abs_a_at_most": radius, "within": within},
        "joined": {"point": q["assignment"], "both": ok and within},
        "root": {"predicate": q["goal"], "objective_met": ok and within},
    }
    _require(_same(proof, expected), "proof or question")
    _prove_equivalence(f, clauses, coeff, m["upper"], radius)
    return {
        "status": "verified", "objective_met": ok and within,
        "assembly": f["assembly"], "point": q["assignment"][:],
        "zero_products": clauses, "abs_a_at_most": radius,
        "admissible": ok, "energy": str(value), "within": within,
        "z3_counterexample": "unsat",
    }


def controls(q, proof):
    """Each control must fail, including substitutions retaining the verdict."""
    for name, section, key, value in [
        ("other assembly", "family", "assembly",
         "product" if q["family"]["assembly"] == "sum" else "sum"),
        ("changed bound", "moment", "upper", q["moment"]["upper"] + 1),
        ("unbound assignment", None, "assignment", None),
        ("unauthorized carrier", "family", "ring", "R"),
        ("nonadvancing law", "family", "d", [0] * len(q["family"]["d"])),
    ]:
        other = deepcopy(q)
        if section:
            other[section][key] = value
        else:
            del other[key]
        yield name, other, proof
    for name, section, key, value in [
        ("sufficient only", "family", "equivalence", False),
        ("wrong point", "joined", "point", [q["assignment"][0]+1, q["assignment"][1]]),
        ("wrong energy", "moment", "value", "1/0"),
        ("substituted comparison", "energy", "within", not proof["energy"]["within"]),
        ("reversed objective", "root", "objective_met", not proof["root"]["objective_met"]),
    ]:
        other = deepcopy(proof)
        other[section][key] = value
        yield name, q, other
