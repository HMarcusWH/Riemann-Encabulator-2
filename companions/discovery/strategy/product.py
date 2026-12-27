"""Compose common reducing blocks with exact nonlinear lumping."""

from . import blocks, exact, poly, product_verify
from .common import BudgetStop, matrix, plain


MAX_MAPS = 6
MAX_COUNTEREXAMPLES = 4


def support_policy(problem, budget):
    """Choose a coefficient search method using the validated monomial supports."""
    n = problem["dimension"]
    neighbours = [set() for _ in range(n)]
    nonlinear_axes = set()
    last_mixed = -1
    for i, terms in enumerate(problem["vector_field"]):
        for term in terms:
            budget.tick(n)
            powers = term["exp"]
            mixed = False
            for j, power in enumerate(powers):
                if power and i != j:
                    neighbours[i].add(j)
                    neighbours[j].add(i)
                    mixed = True
            if mixed:
                # Differentiating a mixed term of f_i in another coordinate
                # leaves x_i. Without x_i no such order estimate is available.
                last_mixed = max(last_mixed, i if powers[i] else n)
            elif powers[i] > 1:
                nonlinear_axes.add(i)
    # Lexicographic order puts powers of later axes first. With enough
    # diagonal generators the bounded prefix may miss a late interaction
    # even in a disconnected field. This only changes proposal order.
    if 0 <= last_mixed <= n - MAX_MAPS and len(nonlinear_axes) >= MAX_MAPS:
        budget.tick(len(nonlinear_axes))
        if sum(i >= last_mixed for i in nonlinear_axes) >= MAX_MAPS:
            return "refine"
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


def _coupling(entries, inverse, columns, labels, budget, scored):
    """Find an exact off-block entry of C J_alpha B in the current chart."""
    n = len(labels)
    budget.tick(n * n)
    left = [[poly.ZERO] * n for _ in range(n)]
    items = sorted(poly.coefficient_items(entries))
    for index, value in items:
        row, col = divmod(index, n)
        budget.tick(n)
        for i in range(n):
            if inverse[i][row]:
                left[i][col] = budget.add(left[i][col], budget.mul(inverse[i][row], value))

    # Keep first-failure work accounting unchanged. Scoring scans all
    # cross-block slots, charging even zero dot-product visits via poly.dot.
    dot = poly.dot if scored else blocks.dot
    failures = ((i, j, value) for i in range(n) for j in range(n)
                if labels[i] != labels[j]
                and (value := dot(left[i], columns[j], budget)))
    first = next(failures, None)
    budget.tick(n * n)
    if first is None:
        return None
    i, j, value = first
    witness = {"off_block": [i, j], "value": str(value)}
    if scored:
        def pair(i, j):
            budget.tick()
            a, b = labels[i], labels[j]
            return min(a, b), max(a, b)

        pairs = {pair(i, j)}
        pairs.update(pair(i, j) for i, j, _ in failures)
        # In a dense future chart, C J_alpha costs up to 2n per nonzero,
        # then (C J_alpha) B up to 2n² per occupied column of J_alpha.
        budget.tick(len(items) + 1)
        occupied = len({index % n for index, _ in items})
        witness.update(block_pairs=len(pairs), estimated_arithmetic=2 * n * (len(items) + n * occupied))
    return witness


def adaptive_frame(problem, fields, n, budget, trace, *, scored=False):
    """Refine with the first coupling or rank a bounded sample of exact failures."""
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
        start = budget.work
        failures = []
        for key in keys:
            if scored:
                budget.tick()
            if key in active:
                continue
            failed = _coupling(coefficients[key], inverse, columns, labels, budget, scored)
            if failed is not None:
                failures.append((key, failed))
                if not scored or len(failures) == MAX_COUNTEREXAMPLES:
                    break
        if not failures:
            return chosen, split
        if scored:
            budget.tick(len(failures))
            key, failed = min(failures, key=lambda e: (
                -e[1]["block_pairs"], e[1]["estimated_arithmetic"], e[0]))
            failed = {**failed, "sampled_failures": len(failures), "scan_work": budget.work - start}
        else:
            key, failed = failures[0]
        trace.append({"route": "jacobian_product", "phase": "discovery",
                      "status": "refine", "exponent": list(key), **failed})
        if len(active) == MAX_MAPS:
            raise BudgetStop("coefficient budget exhausted during refinement")
        active[key] = poly.dense_coefficient(coefficients[key], n, budget)


def propose(problem, budget, *, refinement_trace=None, scored=False):
    """Find a reducing frame, then synthesize a quotient on each sector."""
    n, fields, _ = product_verify.parse_problem(problem)
    if refinement_trace is None and not scored:
        maps = select_maps(fields, n, budget)
        decomposition = frame(problem, maps, budget)
    else:
        trace = refinement_trace if refinement_trace is not None else []
        maps, decomposition = adaptive_frame(problem, fields, n, budget, trace, scored=scored)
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
