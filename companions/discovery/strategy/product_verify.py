"""Independent verification of a polynomial vector field as a direct product."""

from fractions import Fraction

from . import blocks_verify, poly_verify


def parse_problem(problem, *, checker=None):
    poly_verify.require(type(problem) is dict and problem.keys() ==
                        {"kind", "dimension", "vector_field", "metric"}
                        and problem["kind"] == "polynomial_blocks",
                        "invalid polynomial product problem")
    n, fields, _ = poly_verify.parse_problem(
        {"kind": "polynomial", "dimension": problem["dimension"],
         "vector_field": problem["vector_field"], "outputs": []}
    )
    metric = blocks_verify.parse_matrix(problem["metric"], n, blocks_verify.INPUT_DIGITS, checker)
    if checker is not None:
        for field in fields:
            for coefficient in field.values():
                checker.intermediate(coefficient)
    return n, fields, metric


def child_problem(problem, decomposition, start, size):
    return {"kind": "polynomial", "dimension": problem["dimension"],
            "vector_field": problem["vector_field"],
            "outputs": decomposition["inverse"][start:start + size]}


def coefficient_matrix(fields, term, checker):
    """Recover one promised coefficient from original polynomial coefficients."""
    matrix = []
    for field in fields:
        row = []
        for j, k in enumerate(term):
            precursor = term[:j] + (k + 1,) + term[j + 1:]
            coefficient = field.get(precursor, Fraction(0))
            row.append(checker.intermediate(Fraction(k + 1) * coefficient))
        matrix.append(row)
    return matrix


def reconstruct_chart(basis, quotients, sizes, checker):
    """D' is the stacked child chart, and B diag(output_map) its inverse."""
    n = len(basis)
    converter = [[Fraction(0)] * n for _ in range(n)]
    frames = []
    offset = 0
    for q, size in zip(quotients, sizes, strict=True):
        new_rows = poly_verify.rows(q["basis"], size, n, blocks_verify.CERT_DIGITS)
        frames.extend(new_rows)
        decoder = blocks_verify.parse_matrix(q["output_map"], size, blocks_verify.CERT_DIGITS, checker)
        for row in new_rows:
            for coefficient in row:
                checker.intermediate(coefficient)
        for i, row in enumerate(decoder, offset):
            converter[i][offset:offset + size] = row
        offset += size
    reconstruction = checker.product(basis, converter)
    identity = [[Fraction(i == j) for j in range(n)] for i in range(n)]
    blocks_verify.need(checker.product(frames, reconstruction) == identity
                       and checker.product(reconstruction, frames) == identity,
                       "child coordinate charts do not jointly reconstruct the original state")
    return reconstruction


def verify(problem, cert, *, max_work=blocks_verify.MAX_WORK, max_bits=blocks_verify.MAX_BITS, track=None):
    """Replay both the discovered split and every full-field child identity."""
    checker = blocks_verify.Checker(max_work, max_bits)
    if track is not None:
        track(lambda: (checker.arithmetic, checker.peak_bits))
    n, fields, _ = parse_problem(problem, checker=checker)
    need = blocks_verify.need
    need(type(cert) is dict and cert.keys() ==
         {"jacobian_terms", "decomposition", "quotients"}, "invalid product certificate")
    raw_terms = cert["jacobian_terms"]
    need(type(raw_terms) is list and len(raw_terms) <= 6, "unsupported coefficient map count")
    terms = [poly_verify.monomial(alpha, n, poly_verify.MAX_DEGREE - 1) for alpha in raw_terms]
    need(terms == sorted(set(terms)), "coefficient map origins must be distinct and canonical")
    maps = []
    for alpha in terms:
        matrix = coefficient_matrix(fields, alpha, checker)
        need(any(any(row) for row in matrix), "selected coefficient is zero")
        maps.append([[str(x) for x in row] for row in matrix])

    block_problem = {"kind": "block_decomposition", "dimension": n,
                     "operators": maps, "metric": problem["metric"]}
    decomposition = cert["decomposition"]
    def replay_child(verify, target, evidence, **limits):
        snapshots = []
        try:
            return verify(target, evidence, track=snapshots.append, **limits)
        finally:
            for snapshot in snapshots:
                used, width = snapshot()
                checker.peak_bits = max(checker.peak_bits, width)
                checker.tick(used)

    result = replay_child(blocks_verify.verify, block_problem, decomposition,
                          max_work=max_work - checker.arithmetic, max_bits=max_bits)
    sizes = result["sizes"]
    quotients = cert["quotients"]
    need(type(quotients) is list, "child evidence must be a list")
    result["selected_coefficients"] = len(terms)
    # Any projector for the full polynomial family would commute with this
    # subset. Failure to find a projector is never used as a proof.
    if len(sizes) == 1:
        need(not quotients, "a no-split claim cannot carry product children")
        need(result["metric_orthogonally_irreducible_over_Q"],
             "single block does not prove a rational metric-orthogonal obstruction")
        result["product_verified"] = False
        result["verify_work"] = checker.arithmetic
        result["verify_peak_bits"] = checker.peak_bits
        return result

    need(len(quotients) == len(sizes), "each sector requires an independent quotient")
    offset = 0
    for q, size in zip(quotients, sizes, strict=True):
        child = child_problem(problem, decomposition, offset, size)
        child_result = replay_child(
            poly_verify.verify, child, q, max_work=min(max_work - checker.arithmetic, poly_verify.MAX_WORK),
            max_bits=min(max_bits, poly_verify.MAX_WIDTH),
        )
        need(child_result["rank"] == size,
             "a child quotient requires variables from another sector")
        offset += size
    basis = blocks_verify.parse_matrix(decomposition["basis"], n,
                                      blocks_verify.CERT_DIGITS, checker)
    reconstruction = reconstruct_chart(basis, quotients, sizes, checker)
    result["product_verified"] = True
    result["child_dimensions"] = list(sizes)
    result["full_field_check_operations"] = checker.arithmetic - result["check_operations"]
    result["verify_work"] = checker.arithmetic
    result["verify_peak_bits"] = checker.peak_bits
    result["reconstruction"] = [[str(x) for x in row] for row in reconstruction]
    return result
