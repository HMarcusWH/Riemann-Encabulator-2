"""Compose common reducing blocks with exact nonlinear lumping."""

from . import blocks, exact, poly, product_verify
from .common import BudgetStop, matrix, plain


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
    echelon = blocks.SparseEchelon(budget, n * n)
    coefficients = poly.sparse_jacobian_coefficients(fields, n, budget)
    for exp in sorted(coefficients):
        entries = coefficients[exp]
        if echelon.add(poly.coefficient_items(entries)):
            retained.append((exp, poly.dense_coefficient(entries, n, budget)))
            if len(retained) == MAX_MAPS:
                break
    return retained


def frame(problem, maps, budget):
    goal = {"kind": "block_decomposition", "dimension": problem["dimension"],
            "metric": problem["metric"],
            "operators": [blocks.encode_matrix(a) for _, a in maps]}
    # The metric must separate too. The product checker still checks the
    # resulting chart against every term, including unsampled Jacobians.
    try:
        return plain(exact.coordinate_blocks(goal, budget))
    except exact.ConnectedSupport:
        return blocks.propose(goal, budget)


def adaptive_frame(problem, fields, n, budget, trace):
    """Refine the selected Jacobians whenever a discarded one couples blocks."""
    coefficients = poly.sparse_jacobian_coefficients(fields, n, budget)
    keys = sorted(coefficients)
    active = {key: poly.dense_coefficient(coefficients[key], n, budget) for key in keys[:1]}
    while True:
        chosen = sorted(active.items())
        split = frame(problem, chosen, budget)
        if len(split["sizes"]) == 1:
            return chosen, split
        basis = matrix(split["basis"], n, n, budget, digits=4096)
        inverse = matrix(split["inverse"], n, n, budget, digits=4096)
        labels = [i for i, size in enumerate(split["sizes"]) for _ in range(size)]
        columns = blocks.transpose(basis)
        for key in keys:
            if key in active:
                continue
            entries = coefficients[key]
            left = [[poly.ZERO] * n for _ in range(n)]
            budget.tick(n * n)
            for index, value in sorted(poly.coefficient_items(entries)):
                row, col = divmod(index, n)
                budget.tick(n)
                for i in range(n):
                    if inverse[i][row]:
                        left[i][col] = budget.add(left[i][col], budget.mul(inverse[i][row], value))
            failed = next(((i, j, value) for i in range(n) for j in range(n)
                           if labels[i] != labels[j]
                           and (value := blocks.dot(left[i], columns[j], budget))), None)
            budget.tick(n * n)
            if failed is not None:
                i, j, value = failed
                trace.append({"route": "jacobian_product", "phase": "discovery",
                              "status": "refine", "exponent": list(key),
                              "off_block": [i, j], "value": str(value)})
                if len(active) == MAX_MAPS:
                    raise BudgetStop("coefficient budget exhausted during refinement")
                active[key] = poly.dense_coefficient(entries, n, budget)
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
