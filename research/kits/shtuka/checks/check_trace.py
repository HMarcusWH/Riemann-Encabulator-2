"""Finite trace panels over M2(Q). Run python3 -IBS check_trace.py.

Optionally add --kits /path/to/research/kits for comparison with charged_design.
Coordinates throughout are (x11, x12, x21, x22). These are finite linear tests.
"""
import argparse
from fractions import Fraction as Q
from itertools import combinations
import json
from math import gcd
from pathlib import Path
import sys


def need(ok, message):
    if not ok:
        raise ValueError(message)


def mul(x, y):
    a,b,c,d = x
    e,f,g,h = y
    return a*e+b*g, a*f+b*h, c*e+d*g, c*f+d*h


def trace(x, y):
    a, _, _, d = mul(x, y)
    return a+d


def apply(rows, x):
    return tuple(sum(u*v for u,v in zip(row, x, strict=True)) for row in rows)


def det(rows):
    if not rows:
        return 1
    return sum((-1)**i * a * det([r[:i]+r[i+1:] for r in rows[1:]])
               for i,a in enumerate(rows[0]) if a)


E = tuple(tuple(int(i == j) for j in range(4)) for i in range(4))
I, H, P, J, U = (1,0,0,1), (1,0,0,-1), (0,1,1,0), (0,1,-1,0), (1,1,2,3)
PROBES = I,H,P,J,U
A = tuple(tuple(trace(x, probe) for x in E) for probe in PROBES)


def scaled_decoder():
    need(all(abs(a*d-b*c) == 1 for a,b,c,d in PROBES), "nonunit probe")
    need(all(trace(x,y) == trace(y,x) for x in E for y in E), "trace not cyclic")
    # E12 is invisible to every internal probe of the upper triangular subalgebra.
    need(all(trace(E[1], y) == 0 for y in (E[0], E[1], E[3])), "trace radical")
    frame = A[:4]
    decoder = ((1,1,0,0), (0,0,1,-1), (0,0,1,1), (1,-1,0,0))
    for x in E + ((Q(1,2), Q(-2,3), Q(3,5), Q(4,7)),):
        y = tuple(trace(x, z) for z in PROBES)
        need(y == apply(A, x), "incorrect sensor compilation")
        need(apply(decoder, y[:4]) == tuple(2*v for v in x), "scaled decoder")
        need(2*y[4] == 4*y[0]-2*y[1]+3*y[2]-y[3], "fifth probe relation")
    # Determinantal divisors over Z identify the Smith invariants.
    divisors = [1]
    for k in range(1, 5):
        idx = list(combinations(range(4), k))
        divisors.append(gcd(*(det([[frame[i][j] for j in cols] for i in rows])
                              for rows in idx for cols in idx)))
    need(divisors == [1,1,1,2,4], "incorrect determinantal divisors")
    smith = [divisors[i+1] // divisors[i] for i in range(4)]
    return dict(first_four_rows=frame, abs_det=abs(det(frame)), smith=smith,
                integer_decoder=decoder, least_integer_scale=smith[-1],
                upper_triangular_radical_witness=E[1])


def cost(shared, errors, erasures):
    # Every retained panel after 2e+s deletions must span. A nonempty
    # shared-offset panel recovers X iff it recovers (X,offset).
    width = 4 + int(shared)
    rows = [r + ((1,) if shared else ()) for r in A]
    for n in range(6):
        keep = max(0, n-2*errors-erasures)
        for panel in combinations(rows, n):
            if all(any(det(square) for square in combinations(retained, width))
                   for retained in combinations(panel, keep)):
                return n
    return None


def question(shared, errors, erasures):
    return dict(models=["zero", "e11", "e12", "e21", "e22"],
                errors=errors, erasures=erasures,
                queries=[dict(id=name, values=["0", *map(str, row)], cost="1",
                              offset="instrument" if shared else None)
                         for name, row in zip("IHPJU", A, strict=True)])


def panels(kits):
    if kits:
        sys.path.insert(0, str(kits.resolve() / "charged_design"))
        from design import solve
        from audit import audit
    prices = {}
    cases = (("calibrated", False, 0, 0, 4), ("one_erasure", False, 0, 1, 5),
             ("one_error", False, 1, 0, None), ("offset", True, 0, 0, 5),
             ("offset_one_erasure", True, 0, 1, None))
    for name, shared, errors, erasures, expected in cases:
        price = cost(shared, errors, erasures)
        need(price == expected, "wrong panel price for "+name)
        prices[name] = price if price is not None else "impossible"
        if kits:
            src = question(shared, errors, erasures)
            p = audit(src, solve(src))["profile"]
            status = "impossible" if price is None else "optimal"
            need(p["status"] == status and (price is None or p["cost"] == str(price)),
                 "kit profile mismatch for "+name)
    return prices


def conjugation():
    # P = P^-1 swaps the diagonal entries. U A = B C and V B = A C^-1.
    def c(x):
        return mul(mul(P, x), P)
    both, first = (E[0], E[3]), (E[0],)
    forward = reverse = ((0,1), (1,0))
    need(mul(P, P) == I, "wrong inverse")
    for x in E:
        y = apply(both, x)
        need(apply(forward, y) == apply(both, c(x)), "forward conjugation")
        need(apply(reverse, y) == apply(both, c(x)), "reverse conjugation")
        need(apply(reverse, apply(forward, y)) == y, "failed inverse on image")
        need(apply(((0,1),), y) == apply(first, c(x)), "one-way transport")
    # The first coordinate cannot determine even itself after conjugation.
    # This also disproves transport from first back to both.
    z = E[3]
    need(apply(first, z) == (0,) and apply(first, c(z)) == (1,)
         and apply(both, c(z)) == (1,0), "invalid kernel witness")
    return dict(both_diagonals=dict(forward=forward, reverse=reverse),
                both_to_first=[[0,1]], first_to_first_or_both_obstruction=z)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kits", type=Path, help="trusted directory containing charged_design")
    args = parser.parse_args()
    print(json.dumps(dict(probes=PROBES, frame=scaled_decoder(), full_recovery=panels(args.kits),
                          conjugation=conjugation(), kit_compared=bool(args.kits)), indent=2))
