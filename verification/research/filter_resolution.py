"""Audit whether a strict filter optimum can fit the 256-digit rational format.

This diagnostic is separate from proof-v1. NumPy and Decimal propose dyadic
data. Verification needs only Python integers and Fractions. It replays every
source packet independently and checks two new inequalities on each strict
case. Failure to separate an interval from small denominators is inconclusive.
"""
import argparse
from decimal import Decimal, localcontext
from fractions import Fraction as Q
from hashlib import sha256
import json
from math import lcm
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "companions/discovery"), str(ROOT / "verification")]

from analysis import positive_real_bernstein as bernstein
from analysis import positive_real_refinement as refine
from analysis.positive_real_lp import _row
from check_proof_v1 import MAX_BYTES, canonical, read_wire, replay, require
from research.panel_replay import BOUNDS, MATRICES, check_matrix_inventory

FORMAT = "filter-denominator-audit/1"
SCALE = 2**1890
LIMIT = 10**256
INTEGER = re.compile(r"(?:0|-?[1-9][0-9]{0,599})")


def _solve(matrix, rhs):
    """Partial pivoting for the small Decimal Newton proposal only."""
    rows = [list(row) + [v] for row, v in zip(matrix, rhs, strict=True)]
    n = len(rows)
    for k in range(n):
        pivot = max(range(k, n), key=lambda j: abs(rows[j][k]))
        rows[pivot], rows[k] = rows[k], rows[pivot]
        inverse = Decimal(1) / rows[k][k]
        rows[k] = [x*inverse for x in rows[k]]
        for j in range(k+1, n):
            multiple = rows[j][k]
            if multiple:
                rows[j] = [x-multiple*y for x, y in zip(rows[j], rows[k], strict=True)]
    result = [Decimal(0)]*n
    for j in reversed(range(n)):
        result[j] = rows[j][-1] - sum(rows[j][k]*result[k] for k in range(j+1, n))
    return result


def propose(witness, box, active, full):
    import numpy as np

    def array(values):
        return np.array([Decimal(q.numerator)/q.denominator for q in map(Q, values)], dtype=object)

    def encode(values):
        return [str(round(v*SCALE)) for v in values]

    nodes = refine._clusters(box["contacts"])
    with localcontext() as context:
        context.prec = 610
        a = array(witness["a"])
        weights = array(v for _, v in box["box"] if v != "1")
        x = array(z for z, _, _ in nodes)
        masses = array(t for _, t, _ in nodes)
        hinges = np.asarray(active, dtype=object).reshape(-1, len(a))
        refine._iterate(np, a, weights, x, masses, hinges, full, solve=_solve, steps=13,
                        tolerance=Decimal("1e-575"))
        return dict(a=encode(a), weights=encode(weights), nodes=encode(x), masses=encode(masses))


def _decode(raw, size):
    require(type(raw) is list and len(raw) == size, "wrong dyadic vector size")
    require(all(type(x) is str and INTEGER.fullmatch(x) for x in raw), "invalid dyadic numerator")
    return [Q(int(x), SCALE) for x in raw]


def _lower(full, active, weights, nodes, masses):
    """Subtract contact masses and a uniform bound for all unmatched moments."""
    require(all(0 <= u <= 1 for u in weights) and all(t >= 0 for t in masses),
            "inadmissible box weight or contact mass")
    residual = [v + sum(row[k]*u for row, u in zip(active, weights, strict=True))
                for k, v in enumerate(full)]
    for x, t in zip(nodes, masses, strict=True):
        require(-1 <= x <= 1, "contact outside interval")
        residual = [m-t*y for m, y in zip(residual, _row(x, len(full)), strict=True)]
    # For nonnegative P with mean one, |a_j| = |2 mean(P cos(j theta))| <= 2.
    # The subtracted contact evaluations are nonnegative for every feasible P.
    return residual[0] - 2*sum(map(abs, residual[1:]))


def _exact(value):
    return value


def _upper(matrix, sign, a, nodes):
    """Prove P = W H + R with W,H nonnegative, then normalize P + ||R||_1."""
    require(a[0] == 1, "wrong normalization")
    factor = [Q(1)]
    for x in nodes:
        term = [Q(1), -x] if abs(x) == 1 else [x*x, -2*x, Q(1)]
        factor = bernstein._product(factor, term, _exact)
    remainder = bernstein._powers(a, _exact)
    size = len(a) - len(factor) + 1
    require(size > 0, "factor exceeds degree")
    quotient = [Q(0)]*size
    for k in reversed(range(size)):
        quotient[k] = remainder[k+len(factor)-1] / factor[-1]
        for j, t in enumerate(factor):
            remainder[j+k] -= quotient[k]*t
    stack = [(bernstein._controls(quotient, _exact), 0)]
    for _ in range(bernstein.MAX_NODES):
        controls, depth = stack.pop()
        if min(controls) < 0:
            require(min(controls[0], controls[-1]) >= 0, "negative quotient")
            require(depth < bernstein.MAX_DEPTH, "unresolved Bernstein interval")
            stack.extend((part, depth+1) for part in bernstein._split(controls, _exact))
        if not stack:
            break
    require(not stack, "unresolved Bernstein subdivision")
    offset = sum(map(abs, remainder))
    feasible = [Q(1)] + [v/(1+offset) for v in a[1:]]
    scale = lcm(*(v.denominator for v in feasible))
    coefficients = [int(sign*v*scale) for v in feasible]
    cost = sum(max(0, sum(b*c for b, c in zip(row, coefficients, strict=True))) for row in matrix)
    return Q(cost, scale)


def enclosure(matrix, witness, active, full, data):
    require(type(data) is dict and data.keys() == {"a", "weights", "nodes", "masses"},
            "unexpected diagnostic fields")
    d = len(full)
    require(type(data["nodes"]) is list and 1 <= len(data["nodes"]) < d, "wrong node count")
    nodes = _decode(data["nodes"], len(data["nodes"]))
    masses = _decode(data["masses"], len(nodes))
    weights = _decode(data["weights"], len(active))
    lower = _lower(full, active, weights, nodes, masses)
    # Keep the independently replayed lower certificate for every other sign.
    other = [Q(item["value"]) for item in witness["lower"] if item["sign"] != witness["sign"]]
    lo = min([lower, *other])
    hi = _upper(matrix, int(witness["sign"]), _decode(data["a"], d), nodes)
    require(Q(witness["value"]) <= lo <= hi <= Q(witness["upper"]), "unresolved enclosure")
    return lo, hi


def separation(lo, hi):
    """Adjacent a/b < c/d force denominator >= b+d strictly between them."""
    left, right = refine._bracket((lo+hi)/2, LIMIT-1)
    require(left < lo <= hi < right, "no separation from portable rationals")
    require(right.numerator*left.denominator - left.numerator*right.denominator == 1,
            "fractions are not neighbours")
    require(left.denominator + right.denominator >= LIMIT, "denominator bound insufficient")
    return [str(left), str(right)]


def diagnose(problem, witness, supplied=None):
    """Use only the original integer rows and the previously checked boxes."""
    d = problem["columns"]
    flat = list(map(int, problem["rowMajor"]))
    matrix = [flat[k:k+d] for k in range(0, len(flat), d)]
    sign = int(witness["sign"])
    box = next(item for item in witness["lower"] if item["sign"] == witness["sign"])
    active = [[sign*v for v in matrix[i]] for i, u in box["box"] if u != "1"]
    require(len(active) + len(box["contacts"]) == d-1 and box["contacts"],
            "expected a full contact basis")
    fixed = [i for i, u in box["box"] if u == "1"]
    full = [sign*sum(matrix[i][j] for i in fixed) for j in range(d)]
    data = propose(witness, box, active, full) if supplied is None else supplied["dyadics"]
    lo, hi = enclosure(matrix, witness, active, full, data)
    return dict(dyadics=data, neighbours=separation(lo, hi))


def audit(directory, supplied=None):
    cases = {}
    for key in check_matrix_inventory(directory):
        goal = read_wire(directory / key / "goal.json")
        proof = read_wire(directory / key / "proof.json")
        interval = goal["type"] == BOUNDS
        replay(proof, goal, allow_bounds=interval, allow_filter=not interval)
        if not interval or goal["lower"] == goal["upper"]:
            continue
        source, root = proof["steps"]
        require(source["rule"] == "positiveRealFilterProblem" and root["rule"] == BOUNDS,
                "expected the two original filter steps")
        if supplied is not None:
            require(type(supplied["cases"].get(key)) is dict, "missing diagnostic")
        row = diagnose(source["witness"], root["witness"],
                       None if supplied is None else supplied["cases"][key])
        cases[key] = dict(row, proofSha256=sha256(canonical(proof)).hexdigest())
    report = dict(format=FORMAT, matrices=MATRICES, portableDigits=256, cases=cases)
    if supplied is not None:
        require(canonical(report) == canonical(supplied), "diagnostic differs from exact replay")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("panels", type=Path, help="directory generated by filter_panels.py --refine")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--out", type=Path, help="new diagnostic file, requires NumPy")
    mode.add_argument("--verify", type=Path, help="recheck all supplied dyadics without NumPy")
    args = parser.parse_args()
    try:
        given = read_wire(args.verify) if args.verify else None
        if args.verify:
            require(type(given) is dict and given.get("format") == FORMAT
                    and type(given.get("cases")) is dict, "malformed diagnostic")
        report = audit(args.panels, given)
        if args.out:
            require(len(canonical(report)) <= MAX_BYTES, "oversize diagnostic")
            with args.out.open("xb") as target:
                target.write(canonical(report))
    except (OSError, ImportError, ArithmeticError, ValueError, TypeError, KeyError, AttributeError) as error:
        parser.error(f"inconclusive denominator audit: {error}")
    print(json.dumps(dict(matrices=63, excludedPortableEquality=len(report["cases"]),
                          minimumDenominatorDigits=257)))


if __name__ == "__main__":
    main()
