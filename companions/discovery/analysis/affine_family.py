"""Propose whole-family positivity evidence for an affine symmetric matrix family (issue #52, U9b).

    python3 -B companions/discovery/analysis/affine_family.py GOAL.json --out EVIDENCE.json

A rational family H(t) = M + sum_i t_i B_i on a parameter box keeps every shared parameter.
An entrywise box hull would forget them, so this proposer checks the vertices of the
parameter box instead. At each vertex it tries three certificates in order:

1. exact LDL when there is no remainder;
2. the weighted-diagonal bound from matrix_bounds;
3. the sign corners, within the cap.

A failing vertex gives a negative direction from matrix_bounds. The result is positive
(every vertex certified), negative (a legal point, a realizable remainder and a direction
with a nonpositive form) or open (incomplete coverage). It is replayed by
verification/check_affine_matrix_bound.py.
"""
import argparse
from fractions import Fraction
from itertools import product
import importlib.util
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
import matrix_bounds as mb  # noqa: E402

CORNER_CAP = 256 * 256


def checker():
    spec = importlib.util.spec_from_file_location("_affine_checker", ROOT / "verification" / "check_affine_matrix_bound.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def text(q):
    return str(q.numerator) if q.denominator == 1 else f"{q.numerator}/{q.denominator}"


def factor_or_none(A):
    """Exact LDL with positive pivots, or None."""
    try:
        L, D = mb.factor(A, 0)
    except mb._ZeroPivotError:
        return None
    if min(D) <= 0:
        return None
    return {"L": [[text(Fraction(v)) for v in row] for row in L], "D": [text(Fraction(v)) for v in D]}


def weight_candidates(A):
    """Unit weights, then weights from the softest direction of A (a heuristic; the checker trusts none)."""
    yield [1] * len(A)
    try:
        L, D = mb.factor(A, 0)
    except mb._ZeroPivotError:
        return
    if min(D) <= 0:
        return
    v = mb._factor_direction(L, D.index(min(D)))
    size = max(map(abs, v))
    for digits in (2, 4, 8):
        yield [max(1, round(10**digits * abs(x) / size)) for x in v]


def negative(A):
    direction = mb._negative_direction(A, 0)
    if direction is None:
        return None
    x = [Fraction(v) for v in direction]
    scale = 1
    for v in x:
        scale = scale * v.denominator // __import__("math").gcd(scale, v.denominator)
    return [v * scale for v in x]


def propose(goal, limits=None):
    c = checker()
    n, M, params, R, lower, sources = c.read_goal(goal)
    base = {"format": c.EVIDENCE, "problem_sha256": c.digest(goal), "scope": "this finite matrix family",
            "assumptions": [f"source-to-family map: {goal['source_claim']}"] if "source_claim" in goal else []}
    zero = not any(v for row in R for v in row)
    try:
        order, expected = c.vertices(n, M, params)
    except c.Rejected as error:
        return dict(base, status="open", coverage={"checked": 0, "total": 1 << sum(lo != hi for _, lo, hi, _ in params),
                                                   "reason": str(error)})
    cap = (limits or {}).get("corner_checks", CORNER_CAP)
    records, corners = [], 0
    for key, point, V in expected:
        A = [[V[i][j] - (lower if i == j else 0) for j in range(n)] for i in range(n)]
        if zero:
            f = factor_or_none(A)
            if f is None:
                return dict(base, status="negative", counterexample=counter(point, [[Fraction(0)] * n] * n, A, sources))
            records.append({"key": key, "method": "ldl", "factor": f})
            continue
        found = None
        for w in weight_candidates(A):
            d = [sum((R[i][j] * w[j] for j in range(n)), Fraction(0)) / w[i] for i in range(n)]
            f = factor_or_none([[A[i][j] - (d[i] if i == j else 0) for j in range(n)] for i in range(n)])
            if f is not None:
                found = {"key": key, "method": "weighted-diagonal/1", "weights": [text(Fraction(v)) for v in w],
                         "factor": f}
                break
        if found:
            records.append(found)
            continue
        signs = [(1, *tail) for tail in product((1, -1), repeat=n - 1)]
        if corners + len(signs) > cap:
            return dict(base, status="open", coverage={"checked": len(records), "total": len(expected),
                                                       "reason": f"sign corners exceed the cap of {cap}"})
        entries = []
        for s in signs:
            E = [[-s[i] * s[j] * R[i][j] for j in range(n)] for i in range(n)]
            corner = [[A[i][j] + E[i][j] for j in range(n)] for i in range(n)]
            f = factor_or_none(corner)
            if f is None:
                return dict(base, status="negative", counterexample=counter(point, E, corner, sources))
            entries.append({"signs": list(s), "factor": f})
        corners += len(signs)
        records.append({"key": key, "method": "sign-corners/1", "corners": entries})
    return dict(base, status="positive", vertices=records)


def counter(point, E, shifted, sources=None):
    x = negative(shifted)
    n = len(shifted)
    q = sum((x[i] * shifted[i][j] * x[j] for i in range(n) for j in range(n)), Fraction(0))
    out = {"point": {k: text(v) for k, v in point.items()}, "remainder": [[text(v) for v in row] for row in E],
           "direction": [text(v) for v in x], "value": text(q)}
    realized = {}
    for pid, (terms, lo, hi) in (sources or {}).items():
        s_value = rational_preimage(terms, point[pid], lo, hi)
        if s_value is not None:
            realized[pid] = text(s_value)
    if realized:
        out["realized"] = realized
    return out


def rational_preimage(terms, t, lo, hi):
    """A rational s in [lo, hi] with p(s) = t, for p of degree at most 2, if one exists."""
    from math import isqrt
    co = {d: Fraction(c) for d, c in terms}
    a, b, c = co.get(2, Fraction(0)), co.get(1, Fraction(0)), co.get(0, Fraction(0)) - t
    if a == 0:
        roots = [] if b == 0 else [-c / b]
    else:
        disc = b * b - 4 * a * c
        if disc < 0:
            return None
        num, den = disc.numerator, disc.denominator
        if isqrt(num) ** 2 != num or isqrt(den) ** 2 != den:
            return None
        root = Fraction(isqrt(num), isqrt(den))
        roots = sorted({(-b - root) / (2 * a), (-b + root) / (2 * a)})
    return next((r for r in roots if lo <= r <= hi), None)


def canonical(value):
    return (json.dumps(value, separators=(",", ":"), sort_keys=True, ensure_ascii=False) + "\n").encode()


def main(argv=None):
    ap = argparse.ArgumentParser(description=(__doc__ or "").partition("\n")[0])
    ap.add_argument("goal", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    c = checker()
    goal = c.strict_load(a.goal.read_bytes())
    evidence = propose(goal)
    replay = c.check(goal, evidence)
    with a.out.open("xb") as stream:
        stream.write(canonical(evidence))
    print(json.dumps(replay, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
