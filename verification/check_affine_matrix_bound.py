"""Independent checker for encabulator/affine-matrix-bound-v1 evidence (issue #52, U9b).

    python3 -B verification/check_affine_matrix_bound.py GOAL.json EVIDENCE.json

The goal is a rational symmetric family H(t) = M + sum_i t_i B_i on a parameter box, an
optional symmetric entrywise remainder radius R, and a strict lower bound c. The claim is
H(t) + E - c I positive definite for every t in the box and every symmetric E with
|E_ij| <= R_ij.

The checker rebuilds every vertex from the goal and never trusts a supplied matrix.

- **Positive.** The evidence must cover exactly the lexicographic vertices of the variable
  parameters. At each vertex V = H(v) - c I it checks one of three certificates:
  - `ldl` when R = 0: L D L^T = V with D > 0;
  - `weighted-diagonal/1`: L D L^T = V - diag(d) with d_i = sum_j R_ij w_j / w_i for positive
    weights w, since x^T E x >= -sum_i d_i x_i^2;
  - `sign-corners/1`: for every sign vector s with s_0 = +1, L D L^T = V - (s s^T) o R, since
    x^T E x >= x^T (-(s s^T) o R) x for s = sign(x).
  Convexity in t and in E then gives the whole family.
- **Negative.** A legal parameter point, a realizable remainder and a nonzero direction x
  with x^T (H(t) + E - c I) x <= 0.

A parameter may declare a polynomial source t = p(s) of degree at most 2 on an interval. The
declared [lo, hi] must then enclose p on that interval exactly. A higher degree is refused,
since it needs a certified affine enclosure and remainder. Scope: this finite matrix family
only. An application to an arithmetic source stays conditional on its source-to-family map.
"""
from fractions import Fraction
from itertools import product
import hashlib
import json
from pathlib import Path
import re
import sys

GOAL = "encabulator/affine-matrix-goal-v1"
EVIDENCE = "encabulator/affine-matrix-bound-v1"
MAX_DIMENSION = 9
MAX_PARAMETERS = 8
MAX_VERTICES = 256
MAX_BITS = 16384
_RATIONAL = re.compile(r"^-?(0|[1-9][0-9]*)(/[1-9][0-9]*)?$")
ID = re.compile(r"^[A-Za-z][A-Za-z0-9_]{0,31}$")


class Rejected(ValueError):
    pass


def require(ok, why):
    if not ok:
        raise Rejected(why)


def exact(doc, keys, optional=(), what="record"):
    require(isinstance(doc, dict), f"{what} must be an object")
    require(set(keys) <= set(doc) <= set(keys) | set(optional), f"{what} needs {sorted(keys)}, has {sorted(doc)}")
    return doc


def text(q):
    return str(q.numerator) if q.denominator == 1 else f"{q.numerator}/{q.denominator}"


def rational(value):
    require(isinstance(value, str) and _RATIONAL.match(value), "values are canonical rational strings")
    q = Fraction(value)
    require(text(q) == value, "fractions must be reduced, with denominator above 1")
    require(max(abs(q.numerator), q.denominator).bit_length() <= MAX_BITS, "a rational exceeds 16,384 bits")
    return q


def square(raw, n, what):
    require(isinstance(raw, list) and len(raw) == n and all(isinstance(r, list) and len(r) == n for r in raw),
            f"{what} must be {n} x {n}")
    m = [[rational(v) for v in row] for row in raw]
    require(all(m[i][j] == m[j][i] for i in range(n) for j in range(i)), f"{what} must be symmetric")
    return m


def polynomial_range(terms, lo, hi):
    """Exact min and max of a polynomial of degree at most 2 on [lo, hi]."""
    coefficients = {}
    for entry in terms:
        require(isinstance(entry, list) and len(entry) == 2 and type(entry[0]) is int and entry[0] >= 0
                and entry[0] not in coefficients, "polynomial terms are distinct [degree, coefficient]")
        coefficients[entry[0]] = rational(entry[1])
    require(max(coefficients, default=0) <= 2,
            "a nonlinear substitution of degree above 2 needs a certified affine enclosure and remainder")
    a, b, c = (coefficients.get(k, Fraction(0)) for k in (2, 1, 0))
    p = lambda s: a * s * s + b * s + c  # noqa: E731
    values = [p(lo), p(hi)]
    if a != 0 and lo < -b / (2 * a) < hi:
        values.append(p(-b / (2 * a)))
    return min(values), max(values)


def read_goal(goal):
    exact(goal, ("format", "midpoint", "parameters", "remainder_radius", "lower"), optional=("source_claim",),
          what="goal")
    require(goal["format"] == GOAL, "unknown goal format")
    raw = goal["midpoint"]
    require(isinstance(raw, list) and 1 <= len(raw) <= MAX_DIMENSION, "dimension 1 to 9")
    n = len(raw)
    M = square(raw, n, "the midpoint")
    params = goal["parameters"]
    require(isinstance(params, list) and len(params) <= MAX_PARAMETERS, "at most eight parameters")
    seen, out, sources = set(), [], {}
    for p in params:
        exact(p, ("id", "lo", "hi", "matrix"), optional=("source",), what="parameter")
        require(isinstance(p["id"], str) and ID.match(p["id"]) and p["id"] not in seen, "parameter ids are distinct")
        seen.add(p["id"])
        lo, hi = rational(p["lo"]), rational(p["hi"])
        require(lo <= hi, "parameter endpoints are ordered")
        if "source" in p:
            src = exact(p["source"], ("variable", "lo", "hi", "polynomial"), what="source")
            slo, shi = rational(src["lo"]), rational(src["hi"])
            require(slo <= shi, "source endpoints are ordered")
            low, high = polynomial_range(src["polynomial"], slo, shi)
            require(lo <= low and high <= hi, f"[{p['lo']}, {p['hi']}] does not enclose the source on its interval")
            sources[p["id"]] = (src["polynomial"], slo, shi)
        out.append((p["id"], lo, hi, square(p["matrix"], n, f"parameter {p['id']}")))
    R = square(goal["remainder_radius"], n, "the remainder radius")
    require(all(v >= 0 for row in R for v in row), "the remainder radius is nonnegative")
    return n, M, sorted(out), R, rational(goal["lower"]), sources


def evaluate(terms, s):
    return sum((rational(c) * s ** d for d, c in terms), Fraction(0))


def vertices(n, M, params):
    """Fixed parameters fold into the midpoint; variable ones give ordered binary vertex keys."""
    base = [row[:] for row in M]
    variable = []
    for pid, lo, hi, B in params:
        if lo == hi:
            for i in range(n):
                for j in range(n):
                    base[i][j] += lo * B[i][j]
        else:
            variable.append((pid, lo, hi, B))
    count = 1 << len(variable)
    require(count <= MAX_VERTICES, f"{count} vertices exceed the cap of 256")
    out = []
    for key in product((0, 1), repeat=len(variable)):
        V = [row[:] for row in base]
        point = {}
        for bit, (pid, lo, hi, B) in zip(key, variable):
            t = hi if bit else lo
            point[pid] = t
            for i in range(n):
                for j in range(n):
                    V[i][j] += t * B[i][j]
        out.append((list(key), point, V))
    return [pid for pid, *_ in variable], out


def shifted(V, c, diagonal=None):
    n = len(V)
    return [[V[i][j] - (c if i == j else 0) - (diagonal[i] if diagonal and i == j else 0) for j in range(n)]
            for i in range(n)]


def check_ldl(A, factor, what):
    n = len(A)
    exact(factor, ("L", "D"), what=f"{what} factor")
    require(isinstance(factor["L"], list) and len(factor["L"]) == n, f"{what}: L has the wrong size")
    L = [[rational(v) for v in row] for row in factor["L"]]
    D = [rational(v) for v in factor["D"]]
    require(len(D) == n and all(len(r) == n for r in L), f"{what}: the factor has the wrong size")
    require(all(d > 0 for d in D), f"{what}: a pivot is not positive")
    require(all(L[i][i] == 1 and not any(L[i][i + 1:]) for i in range(n)), f"{what}: L is not unit lower triangular")
    for i in range(n):
        for j in range(i + 1):
            require(sum((L[i][k] * D[k] * L[j][k] for k in range(j + 1)), Fraction(0)) == A[i][j],
                    f"{what}: L D L^T differs from the shifted vertex matrix")
    determinant = Fraction(1)
    for d in D:
        determinant *= d
    return determinant


def check(goal, evidence):
    n, M, params, R, c, sources = read_goal(goal)
    exact(evidence, ("format", "problem_sha256", "scope", "assumptions", "status"),
          optional=("vertices", "counterexample", "coverage"), what="evidence")
    require(evidence["format"] == EVIDENCE, "unknown evidence format")
    require(evidence["problem_sha256"] == digest(goal), "the evidence answers another goal")
    claims = [f"source-to-family map: {goal['source_claim']}"] if "source_claim" in goal else []
    require(evidence["assumptions"] == claims, "the assumptions must be exactly the declared source claims")
    zero = not any(v for row in R for v in row)
    status = evidence["status"]
    if status == "negative":
        return check_negative(n, M, params, R, c, evidence["counterexample"], claims, sources)
    if status == "open":
        cov = exact(evidence.get("coverage"), ("checked", "total", "reason"), what="coverage")
        total = 1 << sum(lo != hi for _, lo, hi, _ in params)
        require(cov["total"] == total, "the coverage total is not the vertex count")
        require(type(cov["checked"]) is int and 0 <= cov["checked"] < total and isinstance(cov["reason"], str),
                "an open result checked fewer than all vertices and says why")
        return {"status": "open", "checked": cov["checked"], "total": total, "reason": cov["reason"],
                "conditional_on": claims}
    require(status == "positive", "status is positive, negative or open")
    order, expected = vertices(n, M, params)
    records = evidence.get("vertices")
    require(isinstance(records, list) and [r.get("key") for r in records] == [k for k, _, _ in expected],
            "the vertices are missing, repeated or out of order")
    corners, least = 0, None
    for record, (key, _, V) in zip(records, expected):
        dets = []
        method = record.get("method")
        if method == "ldl":
            exact(record, ("key", "method", "factor"), what="vertex")
            require(zero, "an ldl vertex certificate ignores a nonzero remainder")
            dets.append(check_ldl(shifted(V, c), record["factor"], f"vertex {key}"))
        elif method == "weighted-diagonal/1":
            exact(record, ("key", "method", "weights", "factor"), what="vertex")
            w = [rational(v) for v in record["weights"]]
            require(len(w) == n and all(v > 0 for v in w), "weights are positive")
            d = [sum((R[i][j] * w[j] for j in range(n)), Fraction(0)) / w[i] for i in range(n)]
            dets.append(check_ldl(shifted(V, c, d), record["factor"], f"vertex {key}"))
        elif method == "sign-corners/1":
            exact(record, ("key", "method", "corners"), what="vertex")
            signs = [(1, *tail) for tail in product((1, -1), repeat=n - 1)]
            given = record["corners"]
            require(isinstance(given, list) and [g.get("signs") for g in given] == [list(s) for s in signs],
                    "every sign corner with s_0 = +1 is covered once, in order")
            for s, g in zip(signs, given):
                exact(g, ("signs", "factor"), what="corner")
                A = [[V[i][j] - (c if i == j else 0) - s[i] * s[j] * R[i][j] for j in range(n)] for i in range(n)]
                dets.append(check_ldl(A, g["factor"], f"vertex {key} corner {list(s)}"))
            corners += len(signs)
        else:
            raise Rejected(f"unknown vertex method {method!r}")
        least = min([least, *dets] if least is not None else dets)
    return {"status": "positive", "vertices": len(expected), "parameters": order, "corner_checks": corners,
            "least_determinant": text(least),
            "conditional_on": claims, "scope": "this finite matrix family"}


def check_negative(n, M, params, R, c, record, claims, sources):
    exact(record, ("point", "remainder", "direction", "value"), optional=("realized",), what="counterexample")
    point = record["point"]
    require(isinstance(point, dict) and set(point) == {pid for pid, *_ in params}, "the point names every parameter")
    H = [row[:] for row in M]
    for pid, lo, hi, B in params:
        t = rational(point[pid])
        require(lo <= t <= hi, f"{pid} = {point[pid]} is outside its interval")
        for i in range(n):
            for j in range(n):
                H[i][j] += t * B[i][j]
    E = square(record["remainder"], n, "the remainder")
    require(all(abs(E[i][j]) <= R[i][j] for i in range(n) for j in range(n)), "the remainder exceeds its radius")
    x = [rational(v) for v in record["direction"]]
    require(len(x) == n and any(x), "the direction is a nonzero vector")
    q = sum((x[i] * (H[i][j] + E[i][j] - (c if i == j else 0)) * x[j] for i in range(n) for j in range(n)),
            Fraction(0))
    require(q <= 0, "the quadratic form is positive at the direction")
    require(rational(record["value"]) == q, "the stated value is not the quadratic form")
    realized = record.get("realized", {})
    require(isinstance(realized, dict) and set(realized) <= set(sources), "realizations name source parameters")
    for pid, raw in realized.items():
        terms, slo, shi = sources[pid]
        s = rational(raw)
        require(slo <= s <= shi and evaluate(terms, s) == rational(point[pid]),
                f"{pid} = {point[pid]} is not p({raw}) on the source interval")
    refutes = set(realized) == set(sources)
    return {"status": "negative", "value": text(q), "conditional_on": claims,
            "source_refuted": refutes if sources else None,
            "scope": "a counterexample in this finite matrix family" + (
                "" if refutes or not sources else "; it lies in the enclosure and does not refute the narrower source")}


def canonical(value):
    return json.dumps(value, separators=(",", ":"), sort_keys=True, ensure_ascii=False).encode()


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def strict_load(data):
    def pairs(items):
        keys = [k for k, _ in items]
        require(len(keys) == len(set(keys)), "duplicate JSON keys")
        return dict(items)

    def no_float(_):
        raise Rejected("floats are not allowed")
    return json.loads(data, object_pairs_hook=pairs, parse_float=no_float)


def main(argv):
    if len(argv) != 2:
        print(__doc__ or "usage: GOAL.json EVIDENCE.json", file=sys.stderr)
        return 2
    try:
        result = check(strict_load(Path(argv[0]).read_bytes()), strict_load(Path(argv[1]).read_bytes()))
    except (Rejected, json.JSONDecodeError, KeyError, TypeError, ZeroDivisionError) as error:
        print(json.dumps({"error": f"rejected: {error}", "kind": "certificate_rejected"}))
        return 1
    print(json.dumps(dict(result, checked=True), separators=(",", ":"), sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
