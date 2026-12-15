"""Independent admission for strategy routes against caller-owned originals.

This module imports no discovery implementation. Proof trees are checked bottom
up against subgoals recomputed from the original, not from claims in the tree.
"""
from copy import deepcopy

from .common import (
    Budget, BudgetStop, EVIDENCE_BYTES, MAX_WORK, ONE, ZERO, digest, dot, fields, identity,
    matrix, plain, require, rows_times, subject, vector, wire,
)
from .problems import (
    block_goal, dimension, filter_problem, linear_leaf, shape, system, tangent, vector_field,
)

FORMAT = "encabulator/discovery-strategy/1"


def replay_external(verify, problem, cert, meter, capacity, **limits):
    """Charge completed child work even when replay rejects or stops."""
    snapshots = []
    try:
        return verify(problem, cert, track=snapshots.append, **limits)
    except capacity as error:
        raise BudgetStop(str(error)) from error
    finally:
        for snapshot in snapshots:
            used, width = snapshot()
            meter.peak_bits = max(meter.peak_bits, width)
            meter.tick(used)


def envelope(problem, proof):
    return {"format": FORMAT, "subject": subject(problem), "proof": plain(proof)}


def jacobian(polys, p, meter):
    """Independent coefficient evaluation, one derivative entry at a time."""
    dim = len(p)
    result = []
    for poly in polys:
        row = []
        for j in range(dim):
            total = ZERO
            for exponents, coeff in poly:
                if not exponents[j]:
                    continue
                value = meter.mul(coeff, exponents[j])
                for i, exponent in enumerate(exponents):
                    for _ in range(exponent - (i == j)):
                        value = meter.mul(value, p[i])
                total = meter.add(total, value)
            row.append(total)
        result.append(row)
    return result


def anchored_word(polys, anchors, word, h, meter):
    table = {}
    for i in word:
        anchor = tuple(anchors[i])
        if anchor not in table:
            table[anchor] = jacobian(polys, anchor, meter)
        h = rows_times([h], table[anchor], len(h), meter)[0]
    return h


def matrix_action(a, x, meter):
    return [dot(row, x, meter) for row in a]


def certify_fibre(rows, rhs, n, h, cert, meter):
    require(type(cert) is dict, "malformed observation certificate")
    kind = cert.get("kind")
    if kind == "inconsistent":
        fields(cert, ("kind", "left"))
        left = vector(cert["left"], len(rows), meter, 4096)
        require(not any(rows_times([left], rows, n, meter)[0])
                and dot(left, rhs, meter) != 0, "invalid inconsistency witness")
        return {"kind": kind}
    require(h is not None, "no verified target row")
    require(kind in ("forced", "ambiguous"), "invalid observation disposition")
    fields(cert, ("kind", "point", "lambda", "value") if kind == "forced"
           else ("kind", "point", "direction"))
    point = vector(cert["point"], n, meter, 4096)
    require(matrix_action(rows, point, meter) == rhs, "point does not satisfy original observations")
    if kind == "ambiguous":
        d = vector(cert["direction"], n, meter, 4096)
        require(not any(matrix_action(rows, d, meter)) and dot(h, d, meter) != 0,
                "direction does not witness ambiguity of the original target")
        return {"kind": kind}
    lam = vector(cert["lambda"], len(rows), meter, 4096)
    value = vector([cert["value"]], 1, meter, 4096)[0]
    require(rows_times([lam], rows, n, meter)[0] == h and dot(lam, rhs, meter) == value,
            "dual does not determine the original target and value")
    return {"kind": kind, "value": str(value)}


def dense_check(problem, cert, meter):
    n, a, b = system(problem, meter, derived=True)
    require(type(cert) is dict, "invalid dense certificate")
    k = cert.get("kind")
    if k == "inconsistent":
        return certify_fibre(a, b, n, None, cert, meter)
    require(k in ("unique", "nonunique"), "invalid linear disposition")
    fields(cert, ("kind", "solution", "inverse") if k == "unique"
           else ("kind", "solution", "direction"))
    x = vector(cert["solution"], n, meter, 4096)
    require(matrix_action(a, x, meter) == b, "solution does not satisfy original equations")
    if k == "unique":
        inverse = matrix(cert["inverse"], n, n, meter, 4096)
        require(rows_times(inverse, a, n, meter) == identity(n), "supplied left inverse is invalid")
    else:
        d = vector(cert["direction"], n, meter, 4096)
        require(any(d) and not any(matrix_action(a, d, meter)), "invalid null direction")
    return {"kind": k, "solution": plain(x)}


def block_children(problem, block_cert, meter):
    """Reconstruct derived subproblems and original lifting map."""
    n = problem["dimension"]
    inv = matrix(block_cert["inverse"], n, n, meter, 4096)
    basis = matrix(block_cert["basis"], n, n, meter, 4096)
    b = vector(problem["rhs"], n, meter, 4096)
    rhs = plain(matrix_action(inv, b, meter))
    full = block_cert["reduced"][0]
    offset = 0
    cases = []
    for size in block_cert["sizes"]:
        stop = offset + size
        cases.append({"kind": "linear_solve", "dimension": size,
                      "matrix": [r[offset:stop] for r in full[offset:stop]],
                      "rhs": rhs[offset:stop]})
        offset = stop
    return cases, basis


def admit(problem, evidence, budget=None, *, weights_file=None):
    meter = budget if budget is not None else Budget(MAX_WORK)
    require(len(wire(evidence)) <= EVIDENCE_BYTES, "evidence wire limit")
    shape(problem, meter)
    from .research_budget import is_stream
    require(is_stream(problem) == (weights_file is not None), "provide --weights-file exactly for weightStream")
    require(is_stream(problem) or meter.max_work <= MAX_WORK, "extended work requires a stream")
    replay = ReplayCache(meter, weights_file=weights_file)
    original = subject(problem)
    result = validate_bound_envelope(problem, evidence, meter, 0, original, replay)
    return {"status": "accepted", "subject": original, "result": result,
            "metrics": {**meter.metrics(), "physical_work": meter.work - replay.saved_work,
                        "cache_hits": replay.hits}}


class ReplayCache:
    """Verified immutable subtrees during candidate search, local to one meter."""

    def __init__(self, meter, *, weights_file=None):
        self.meter = meter
        self.weights_file = weights_file
        self.entries = {}
        self.saved_work = 0
        self.hits = 0

    def check(self, problem, evidence, depth):
        meter = self.meter
        original = subject(problem)
        key = (FORMAT, original["original_sha256"], digest(evidence), depth,
               meter.max_work, meter.max_bits)
        if self.weights_file is None and key in self.entries:
            result, charged = self.entries[key]
            if charged <= meter.max_work - meter.work:
                meter.tick(charged)
                self.saved_work += charged
                self.hits += 1
                return deepcopy(result)
        before = meter.work
        result = validate_bound_envelope(problem, evidence, meter, depth, original, self)
        if len(self.entries) < 120:
            self.entries[key] = deepcopy(result), meter.work - before
        return result


def check_envelope(problem, evidence, meter, depth, *, cache=None):
    if cache is not None:
        return cache.check(problem, evidence, depth)
    return validate_bound_envelope(problem, evidence, meter, depth, subject(problem), cache)


def validate_bound_envelope(problem, evidence, meter, depth, original, cache):
    fields(evidence, ("format", "subject", "proof"))
    require(evidence["format"] == FORMAT and evidence["subject"] == original,
            "proof is bound to a different original subject")
    return check_proof(problem, evidence["proof"], meter, depth, cache)



def check_proof(problem, proof, meter, depth, cache=None):
    require(depth <= 4, "proof depth exceeds supported bound")
    fields(proof, ("rule", "certificate"))
    tag, rule, cert = problem["kind"], proof["rule"], proof["certificate"]
    if tag == "positiveRealHingeV1" and rule == "filter_optimum":
        import analysis.positive_real as positive_real
        from .research_budget import remaining
        return replay_external(
            positive_real.verify, filter_problem(problem), cert, meter, positive_real.Capacity,
            max_work=min(positive_real.MAX_WORK, remaining(meter)), max_bits=meter.max_bits)
    if tag == "orderedWordSumV1" and rule == "state_sum_words":
        from . import word_check
        return word_check.verify_states(problem, cert, meter)
    if tag == "orderedWordSumV1" and rule == "stream_sum_words":
        from . import word_check
        require(cache is not None and depth == 0, "stream requires independent root replay")
        return word_check.verify_stream(problem, cert, cache.weights_file, meter)
    if tag == "orderedWordSumV1" and rule == "slot_sum_words":
        from . import word_check
        return word_check.verify_slots(problem, cert, meter)
    if tag == "orderedWordSumV1" and rule in ("ordered_words", "grouped_words"):
        from . import word_check
        return word_check.verify(problem, cert, rule == "grouped_words", meter)
    if tag in ("quotient", "observable") and rule == "inherited_exact":
        from verify import parse_problem, verify_observable, verify_quotient
        require(type(cert) is dict, "malformed inherited certificate")
        verifier = verify_quotient if tag == "quotient" else verify_observable
        kind = verifier(parse_problem(problem, meter), cert, meter)
        if kind == "quotient":
            return {"kind": kind, "rank": len(cert["basis"])}
        return {"kind": kind, **({"value": cert["value"]} if kind == "forced" else {})}
    if tag == "polynomial" and rule == "polynomial_lump":
        from . import poly_verify
        info = replay_external(
            poly_verify.verify, problem, cert, meter, poly_verify.VerificationCapacity,
            max_work=min(poly_verify.MAX_WORK, meter.max_work - meter.work),
            max_bits=meter.max_bits)
        # Wall clocks belong in verifier receipts, not mathematical conclusions.
        return {"kind": "polynomial_quotient", "rank": info["rank"], "ambient": info["ambient"]}
    if tag == "block_decomposition" and rule == "block_projector":
        from . import blocks_verify
        info = replay_external(
            blocks_verify.verify, problem, cert, meter, blocks_verify.BlockCheckCapacity,
            max_work=meter.max_work - meter.work, max_bits=meter.max_bits)
        require(info["proper_reduction"] or info["metric_orthogonally_irreducible_over_Q"],
                "one block without a no-split proof leaves the goal open")
        return {"kind": "block_decomposition", **info}
    if tag == "polynomial_blocks" and rule == "polynomial_product":
        from . import product_verify
        from .blocks_verify import BlockCheckCapacity
        from .poly_verify import VerificationCapacity
        info = replay_external(
            product_verify.verify, problem, cert, meter, (BlockCheckCapacity, VerificationCapacity),
            max_work=meter.max_work - meter.work, max_bits=meter.max_bits)
        return {"kind": "polynomial_product", **info}
    if tag == "linear_solve":
        if rule == "dense":
            return dense_check(problem, cert, meter)
        if rule == "structured" or rule == "fraction_free":
            from . import displacement_verify
            info = replay_external(
                displacement_verify.verify, linear_leaf(problem), cert, meter,
                displacement_verify.VerificationCapacity,
                max_work=min(displacement_verify.MAX_REPLAY_WORK, meter.max_work - meter.work),
                max_bits=min(displacement_verify.MAX_BITS, meter.max_bits))
            return {"kind": "unique", "solution": cert["solution"], "structured": info}
        if rule == "block_solve":
            fields(cert, ("decomposition", "children", "solution"))
            original_block_problem = block_goal(problem)
            check_envelope(original_block_problem, cert["decomposition"], meter, depth + 1, cache=cache)
            block_cert = cert["decomposition"]["proof"]["certificate"]
            parts, basis = block_children(problem, block_cert, meter)
            require(len(parts) > 1, "decomposition does not split")
            require(type(cert["children"]) is list and len(cert["children"]) == len(parts),
                    "missing block proof")
            joined = []
            for part, evidence in zip(parts, cert["children"], strict=True):
                result = check_envelope(part, evidence, meter, depth + 1, cache=cache)
                require(result["kind"] == "unique", "block did not establish unique solution")
                joined.extend(vector(result["solution"], part["dimension"], meter, 4096))
            n, a, b = system(problem, meter, derived=True)
            x = vector(cert["solution"], n, meter, 4096)
            require(matrix_action(basis, joined, meter) == x
                    and matrix_action(a, x, meter) == b, "original block lifting failed")
            return {"kind": "unique", "solution": plain(x),
                    "dimensions": block_cert["sizes"]}
    if tag == "tangent_observable" and rule in ("tangent_direct", "tangent_quotient"):
        n, f, anchors, word, h, rows, b = tangent(problem, meter)
        if rule == "tangent_direct":
            fields(cert, ("observation",))
            if type(cert["observation"]) is dict and cert["observation"].get("kind") == "inconsistent":
                return certify_fibre(rows, b, n, None, cert["observation"], meter)
            original = anchored_word(f, anchors, word, h, meter)
        else:
            fields(cert, ("quotient_problem", "quotient_evidence", "seed_weights", "observation"))
            p = cert["quotient_problem"]
            require(type(p) is dict and p.get("kind") == "polynomial"
                    and p.get("dimension") == n and p.get("vector_field") == problem["vector_field"],
                    "quotient concerns a different polynomial vector field")
            shape(p, meter)
            q = cert["quotient_evidence"]
            check_envelope(p, q, meter, depth + 1, cache=cache)
            data = q["proof"]["certificate"]
            rank = len(data["basis"])
            d = matrix(data["basis"], rank, n, meter, 4096)
            weights = vector(cert["seed_weights"], rank, meter, 4096)
            require(rows_times([weights], d, n, meter)[0] == h,
                    "seed decoder loses the requested tangent observable")
            # D f=g(Dx) implies D J_f(p)=J_g(Dp)D. Evaluate nothing in
            # original nÃ—n derivative coordinates on this branch.
            projections = {}
            ps = {}
            for i in dict.fromkeys(word):
                anchor = tuple(anchors[i])
                if anchor not in projections:
                    projections[anchor] = matrix_action(d, anchor, meter)
                ps[i] = projections[anchor]
            g = vector_field(data["reduced"], rank, rank, meter, expanded=True)
            weights = anchored_word(g, ps, word, weights, meter)
            original = rows_times([weights], d, n, meter)[0]
        return certify_fibre(rows, b, n, original, cert["observation"], meter)
    raise ValueError(f"unregistered relation for {tag}: {rule}")
