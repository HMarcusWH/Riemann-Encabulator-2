"""Propose a direct or quotient-assisted tangent observation certificate."""
from .common import ONE, ZERO, identity, matrix, plain, rows_times, vector
from .exact import Factor, position
from .problems import polynomial_goal, tangent, vector_field


def powers(point, degree, budget):
    values = []
    for x in point:
        chain = [ONE]
        for _ in range(degree):
            chain.append(budget.mul(chain[-1], x))
        values.append(chain)
    return values


def weighted_gradient(polys, point, row, budget):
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
    table = powers(point, degree, budget)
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
    if quotient is None:
        cache = {}
        for i in word:
            if cached:
                if i not in cache:
                    cache[i] = [weighted_gradient(f, anchors[i], row, budget) for row in identity(n)]
                h = rows_times([h], cache[i], n, budget)[0]
            else:
                h = weighted_gradient(f, anchors[i], h, budget)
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
        if i not in projected:
            projected[i] = rows_times(basis, [[q] for q in anchors[i]], 1, budget)
        coordinates = [value[0] for value in projected[i]]
        coefficients = weighted_gradient(reduced, coordinates, coefficients, budget)
    original_row = rows_times([coefficients], basis, n, budget)[0]
    return {"quotient_problem": p, "quotient_evidence": e,
            "seed_weights": plain(seed_weights),
            "observation": factor.observe(original_row)}
