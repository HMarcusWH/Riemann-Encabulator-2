"""Propose a direct or quotient-assisted tangent observation certificate."""
from .common import ONE, ZERO, identity, matrix, plain, rows_times, vector
from .exact import Factor, position
from .problems import polynomial_goal, tangent, vector_field


def powers(point, degree, budget, cache):
    """Grow each distinct anchor table only to the degrees encountered."""
    key = tuple(point)
    if key not in cache:
        cache[key] = [[ONE] for _ in point]
    values = cache[key]
    for x, chain in zip(point, values, strict=True):
        while len(chain) <= degree:
            chain.append(budget.mul(chain[-1], x))
    return values


def weighted_gradient(polys, point, row, budget, power_cache):
    """Row-mode derivative of the scalar polynomial row·f at one anchor."""
    n = len(point)
    coeff = {}
    degree = 0
    for a, p in zip(row, polys, strict=True):
        if not a:
            continue
        for exp, c in p:
            degree = max(degree, max(exp, default=0))
            coeff[exp] = budget.add(coeff.get(exp, ZERO), budget.mul(a, c))
    table = powers(point, degree, budget, power_cache)
    out = [ZERO] * n
    for exp, c in coeff.items():
        if not c:
            continue
        for j, v in enumerate(exp):
            if not v:
                continue
            term = budget.mul(c, v)
            for i, e in enumerate(exp):
                if e - (i == j):
                    term = budget.mul(term, table[i][e - (i == j)])
            out[j] = budget.add(out[j], term)
    return out


def evaluate(problem, budget, quotient=None, cached=False):
    n, f, anchors, word, h, rows, b = tangent(problem, budget)
    factor = Factor(rows, b, n, budget)
    if factor.obstruction is not None:
        return {"observation": factor.observe(h)}
    power_cache = {}
    if quotient is None:
        cache = {}
        for i in word:
            if cached:
                point = tuple(anchors[i])
                if point not in cache:
                    cache[point] = [weighted_gradient(f, point, row, budget, power_cache)
                                    for row in identity(n)]
                h = rows_times([h], cache[point], n, budget)[0]
            else:
                h = weighted_gradient(f, anchors[i], h, budget, power_cache)
        return {"observation": factor.observe(h)}
    p, e = quotient
    certificate = e["proof"]["certificate"]
    r = len(certificate["basis"])
    basis = matrix(certificate["basis"], r, n, budget, 4096)
    saved_outputs = p["outputs"]
    out_map = certificate["output_map"]
    matched = next((i for i, row in enumerate(saved_outputs) if row == problem["target"]), None)
    if matched is None:
        coefficients = position(h, basis, n, budget)
    else:
        coefficients = vector(out_map[matched], r, budget, 4096)
    seed_weights = coefficients[:]
    reduced = vector_field(certificate["reduced"], r, r, budget, expanded=True)
    projected = {}
    for i in word:
        point = tuple(anchors[i])
        if point not in projected:
            projected[point] = [v[0] for v in rows_times(basis, [[q] for q in point], 1, budget)]
        coefficients = weighted_gradient(reduced, projected[point], coefficients, budget, power_cache)
    original_row = rows_times([coefficients], basis, n, budget)[0]
    return {"quotient_problem": p, "quotient_evidence": e,
            "seed_weights": plain(seed_weights),
            "observation": factor.observe(original_row)}
