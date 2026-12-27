"""Post-reveal polynomial ODE search. Preserve the frozen degree-three checker."""
import argparse
from hashlib import sha256
import json
import sys
from pathlib import Path

import sympy as sp

sys.path.insert(0, str(Path(__file__).resolve().parent))
from extensions import search_lie, sparse_check
from verify import require

VERSION = "lie-polynomial-v2"
MAX_DEGREE = 5
DATA = Path(__file__).with_name("data")


def wire(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def bind(goal):
    require(type(goal) is dict and set(goal) == {"kind", "id", "f", "goal", "u", "v"})
    require(goal["kind"] == "ode" and goal["goal"] in ("separate", "decay"))
    require(type(goal["id"]) is str and 0 < len(goal["id"]) <= 128)
    field = goal["f"]
    require(type(field) is list and 1 <= len(field) <= 4)
    n = len(field)
    for point in (goal["u"], goal["v"]):
        require(type(point) is list and len(point) == n)
        require(all(type(x) is int and abs(x) < 2**31 for x in point))
    for component in field:
        require(type(component) is list and len(component) <= 35)
        for term in component:
            require(type(term) is list and len(term) == 2)
            c, powers = term
            require(type(c) is int and abs(c) < 2**31)
            require(type(powers) is list and len(powers) == n)
            require(all(type(e) is int and 0 <= e <= 3 for e in powers) and sum(powers) <= 3)
    return {"version": VERSION, "goal_sha256": sha256(wire(goal)).hexdigest()}


def obstruction(goal):
    """Propose elementary linear obstructions by inspecting sparse entries."""
    n = len(goal["f"])
    a = [[0]*n for _ in range(n)]
    for i, terms in enumerate(goal["f"]):
        for c, e in terms:
            if sum(e) != 1:
                return None
            a[i][e.index(1)] += c
    if goal["goal"] == "separate":
        weights = [a[i][i] for i in range(n)]
        if (min(weights) > 0 or max(weights) < 0) and all(
                not a[i][j] for i in range(n) for j in range(n) if i != j):
            return {"rule": "same-sign-weights", "weights": weights}
    else:
        if all(a[i][j] == -a[j][i] for i in range(n) for j in range(n)):
            return {"rule": "skew-trace"}
        for j in range(n):
            if a[j][j] >= 0 and not any(a[i][j] for i in range(n) if i != j):
                return {"rule": "nondecaying-axis", "axis": j, "rate": a[j][j]}
    return None


def replay(goal, packet):
    """Independently rebuild the polynomials from the retained goal."""
    binding = bind(goal)
    require(type(packet) is dict and all(packet.get(k) == v for k, v in binding.items()))
    proof = packet.get("proof")
    require(type(proof) is dict)
    n = len(goal["f"])
    x = sp.symbols(f"x:{n}")

    def polynomial(terms):
        return sum((int(c)*sp.prod(t**k for t, k in zip(x, powers, strict=True))
                    for c, powers in terms), sp.Integer(0))

    f = sp.Matrix([polynomial(row) for row in goal["f"]])
    if proof.get("rule") == "first-integral":
        require(goal["goal"] == "separate" and set(packet) == set(binding) | {"proof", "candidate"})
        h = packet["candidate"]
        require(type(h) is dict and type(h.get("terms")) is list and 1 <= len(h["terms"]) <= 125)
        require(h.get("den") == "1")
        for term in h["terms"]:
            require(type(term) is list and len(term) == 2 and type(term[1]) is list)
            require(type(term[0]) is str and 1 <= len(term[0]) <= 2048)
        sparse_check(goal, h, proof, MAX_DEGREE)
        p = polynomial(h["terms"])
        require(sp.expand(sum(g*sp.diff(p, t) for t, g in zip(x, f))) == 0)
        values = [str(p.subs(dict(zip(x, goal[k])))) for k in ("u", "v")]
        require(values[0] != values[1] and proof["numerators"] == values)
        return "proved"
    require(set(packet) == set(binding) | {"proof"})
    a = f.jacobian(x)
    require(not a.free_symbols and a*sp.Matrix(x) == f)
    if goal["goal"] == "separate":
        # Every nonconstant monomial has nonzero Euler weight. Its coefficient
        # in a polynomial first integral must therefore vanish, at any degree.
        w = [int(a[i, i]) for i in range(n)]
        require(a == sp.diag(*w) and (min(w) > 0 or max(w) < 0))
        expected = {"rule": "same-sign-weights", "weights": w}
    elif proof.get("rule") == "skew-trace":
        # For symmetric H and skew A, trace(H A)=0. The required quadratic
        # identity A^T H + H A = -2 I has strictly negative trace.
        require(a.T == -a)
        expected = {"rule": "skew-trace"}
    else:
        j = proof.get("axis")
        require(type(j) is int and 0 <= j < n)
        e = sp.eye(n)[:, j]
        rate = int(a[j, j])
        # Along this axis D_f V(e) = 2 rate V(e) >= 0, contradicting -1.
        require(rate >= 0 and a*e == rate*e)
        expected = {"rule": "nondecaying-axis", "axis": j, "rate": rate}
    require(wire(proof) == wire(expected))
    return "impossible_in_class"


def solve(goal, degree=MAX_DEGREE):
    packet = bind(goal)
    require(type(degree) is int and 1 <= degree <= MAX_DEGREE)
    # The archived nullspace producer loses the column count when every
    # derivative is zero. A stationary coordinate may already separate the points.
    if goal["goal"] == "separate":
        for i, terms in enumerate(goal["f"]):
            if goal["u"][i] == goal["v"][i]:
                continue
            coefficients = {}
            for c, e in terms:
                coefficients[tuple(e)] = coefficients.get(tuple(e), 0) + c
            if not any(coefficients.values()):
                powers = [int(i == j) for j in range(len(goal["f"]))]
                packet["candidate"] = {"form": "poly", "den": "1", "terms": [["1", powers]]}
                packet["proof"] = {"rule": "first-integral",
                                   "numerators": [str(goal[k][i]) for k in ("u", "v")]}
                return {"status": replay(goal, packet), "packet": packet}
    negative = obstruction(goal)
    if negative:
        packet["proof"] = negative
    elif goal["goal"] == "separate":
        for cap in range(1, degree+1):
            attempt = search_lie(goal, cap)
            if "candidate" in attempt:
                packet.update(candidate=attempt["candidate"], proof=attempt["proof"])
                break
    if "proof" not in packet:
        return {"status": "open"}
    return {"status": replay(goal, packet), "packet": packet}


def followup():
    registry = json.loads((DATA / "registry.json").read_bytes())
    return {g["id"]: solve(g) for g in json.loads((DATA / "public.json").read_bytes())
            if g["kind"] == "ode" and registry[g["id"] + "/hybrid"]["status"] == "unresolved"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--goal", type=Path, help="one public ODE JSON goal, default archived misses")
    parser.add_argument("--packet", type=Path, help="replay an existing packet against --goal")
    args = parser.parse_args()
    if args.packet and not args.goal:
        parser.error("--packet requires --goal")
    if args.goal:
        goal = json.loads(args.goal.read_bytes())
        out = ({"status": replay(goal, json.loads(args.packet.read_bytes()))}
               if args.packet else solve(goal))
    else:
        out = followup()
    print(json.dumps(out, indent=2, sort_keys=True))
