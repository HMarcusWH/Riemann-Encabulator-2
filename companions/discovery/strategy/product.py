"""Compose common reducing blocks with exact nonlinear lumping."""

from . import blocks, poly, product_verify
from .common import BudgetStop, matrix


MAX_MAPS = 6


def support_policy(problem, budget):
    """Choose a coefficient search method using the validated monomial supports."""
    n = problem["dimension"]
    neighbours = [set() for _ in range(n)]
    for i, terms in enumerate(problem["vector_field"]):
        for term in terms:
            budget.tick(n)
            for j, power in enumerate(term["exp"]):
                if power and i != j:
                    neighbours[i].add(j)
                    neighbours[j].add(i)
    reached = {0}
    pending = [0]
    while pending and len(reached) < n:
        remaining = neighbours[pending.pop()]
        budget.tick(1 + len(remaining))
        new = remaining - reached
        reached.update(new)
        pending.extend(sorted(new))
    return "qualified" if len(reached) < n else "refine"


def select_maps(fields, n, budget):
    """Select an exact independent prefix of the coefficient-matrix span.

    At six maps, the search proceeds with that span's sampled generators.
    The independent product proof checks the entire nonlinear field later.
    """
    retained = []
    vectors = []
    for exp, matrix in poly.jacobian_coefficients(fields, n, budget):
        vector = blocks.flatten(matrix)
        rank = len(blocks.independent_rows(vectors + [vector], n * n, budget))
        if rank > len(vectors):
            retained.append((exp, matrix))
            vectors.append(vector)
            if len(vectors) == MAX_MAPS:
                break
    return retained


def frame(problem, maps, budget):
    return blocks.propose(
        {"kind": "block_decomposition", "dimension": problem["dimension"],
         "metric": problem["metric"],
         "operators": [blocks.encode_matrix(matrix) for _, matrix in maps]},
        budget,
    )

def adaptive_frame(problem, fields, n, budget, trace):
    """Refine the selected Jacobians whenever a discarded one couples blocks."""
    coefficients = dict(poly.jacobian_coefficients(fields, n, budget))
    keys = sorted(coefficients)
    active = keys[:1]
    while True:
        chosen = [(key, coefficients[key]) for key in active]
        split = frame(problem, chosen, budget)
        if len(split["sizes"]) == 1:
            return chosen, split
        basis = matrix(split["basis"], n, n, budget, digits=4096)
        inverse = matrix(split["inverse"], n, n, budget, digits=4096)
        labels = [i for i, size in enumerate(split["sizes"]) for _ in range(size)]
        for key in keys:
            if key in active:
                continue
            moved = blocks.multiply(blocks.multiply(inverse, coefficients[key], budget), basis, budget)
            failed = next(((i, j) for i in range(n) for j in range(n)
                           if labels[i] != labels[j] and moved[i][j]), None)
            budget.tick(n * n)
            if failed is not None:
                i, j = failed
                trace.append({"route": "jacobian_product", "phase": "discovery",
                              "status": "refine", "exponent": list(key),
                              "off_block": [i, j], "value": str(moved[i][j])})
                if len(active) == MAX_MAPS:
                    raise BudgetStop("coefficient budget exhausted during refinement")
                active = sorted([*active, key])
                break
        else:
            return chosen, split


def propose(problem, budget, *, refinement_trace=None):
    """Find a reducing frame, then synthesize a quotient on each sector."""
    n, fields, _ = product_verify.parse_problem(problem)
    if refinement_trace is None:
        maps = select_maps(fields, n, budget)
        decomposition = frame(problem, maps, budget)
    else:
        maps, decomposition = adaptive_frame(problem, fields, n, budget, refinement_trace)
    terms = [list(exp) for exp, _ in maps]
    sizes = decomposition["sizes"]
    quotients = []
    start = 0
    if len(sizes) > 1:
        for size in sizes:
            child = product_verify.child_problem(problem, decomposition, start, size)
            witness = poly.propose(child, budget)
            if len(witness["basis"]) != size:
                raise ValueError("the candidate sectors are coupled under unselected nonlinear terms")
            quotients.append(witness)
            start += size
    elif (len(decomposition["leaf_dispositions"]) != 1
          or decomposition["leaf_dispositions"][0]["kind"] == "open"):
        raise BudgetStop("no admissible proper split or certified obstruction in the searched Jacobian span")
    return {"jacobian_terms": terms, "decomposition": decomposition, "quotients": quotients}
