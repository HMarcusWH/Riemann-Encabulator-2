#!/usr/bin/env python3
"""Independently replay closed portable proof-v1 workflows over exact fractions."""

import argparse
import json
import re
import sys
from contextvars import ContextVar
from dataclasses import dataclass
from hashlib import sha256
from fractions import Fraction
from math import comb
from pathlib import Path

FORMAT = "riemann-encabulator/proof-v1"
MAX_BYTES = 1_048_576
MAX_DIMENSION = 24
MAX_LINEAR_DIMENSION = 1024
MAX_STEPS = 64
LINEAR_POLICY = "riemann-encabulator/rust-proof-policy-v2"
# Under a version 2 policy these rules follow maxLinearDimension; nothing else is allowed.
LINEAR_RULES = ("linearInconsistency", "linearProgramCertificate", "linearProgramProblem", "rationalLinearSystem")
LINEAR_LIMITS = {"maxComponentBits": 16384, "maxDepth": 12, "maxDimension": MAX_DIMENSION, "maxInputDigits": 256,
                 "maxLinearDimension": MAX_LINEAR_DIMENSION, "maxNodes": 131072, "maxSteps": MAX_STEPS,
                 "maxWireBytes": MAX_BYTES, "maxWork": 1000000}
_linear_dimension = ContextVar("linear_dimension", default=None)
IDENTIFIER = re.compile(r"[A-Za-z][A-Za-z0-9_-]{0,47}")
RATIONAL = re.compile(r"(?:0|-?[1-9][0-9]{0,255})(?:/[1-9][0-9]{0,255})?")
PREMISES = {
    "positiveRealFilterProblem": (),
    "positiveRealFilterOptimum": ("positiveRealFilterProblem",),
    "positiveRealFilterBoundsV1": ("positiveRealFilterProblem",),
    "rationalVector": (),
    "rationalScalar": (),
    "rationalSymmetricMatrix": (),
    "signedGramBlock": ("rationalVector", "rationalVector", "rationalScalar"),
    "explicitGramWitness": ("signedGramBlock",),
    "negativeGramCoordinate": ("signedGramBlock",),
    "negativeQuadraticForm": ("signedGramBlock", "explicitGramWitness"),
    "positiveByShiftedFactor": ("rationalSymmetricMatrix",),
    "positiveByLdl": ("rationalSymmetricMatrix",),
    "orthogonalCore": ("rationalSymmetricMatrix",),
    "wholeComplementLeakage": ("orthogonalCore", "rationalScalar"),
    "shiftedCorePsd": ("orthogonalCore", "rationalScalar"),
    "spectralCoreShift": ("wholeComplementLeakage", "shiftedCorePsd"),
    "wholeComplementBudgetShift": ("rationalSymmetricMatrix", "rationalScalar"),
    "linearProgramProblem": (),
    "linearProgramCertificate": ("linearProgramProblem",),
    "rationalLinearSystem": (),
    "linearInconsistency": ("rationalLinearSystem",),
    "rationalPolynomial": (),
    "sumOfSquares": ("rationalPolynomial",),
    "singularSchurWitness": ("rationalSymmetricMatrix",),
    "stoppingTreeProblem": (),
    "stoppingCover": ("stoppingTreeProblem",),
    "strictHighPath": ("stoppingTreeProblem",),
    "quadraticProblem": (),
    "affineFeasibility": ("quadraticProblem",),
    "kernelBasis": ("quadraticProblem",),
    "positiveOnKernel": ("kernelBasis",),
    "stationaryOnKernel": ("affineFeasibility", "kernelBasis"),
    "uniqueGlobalMinimum": ("affineFeasibility", "positiveOnKernel", "stationaryOnKernel"),
}


class ReplayError(ValueError):
    """The supplied portable proof did not establish the supplied goal."""


class PolicyRefusal(ReplayError):
    """A version 2 policy refusal with a machine-readable category, limit and phase.

    category is "resource_limit" for an enforced limit that the packet exceeds, and
    "unsupported" for a requested restriction this oracle does not meter.
    """

    def __init__(self, reason, *, category, limit, phase):
        super().__init__(reason)
        self.category, self.limit, self.phase = category, limit, phase


# What this oracle enforces from a version 2 policy (issue #52, U4). Admission and
# resource metering belong to the Rust verifier; this oracle checks the mathematics.
#   enforced        any requested value is applied;
#   ceiling_only    a fixed cap equal to the ceiling applies, but a tighter value cannot be;
#   unsupported     the quantity is not metered at all;
#   not_applicable  maxDimension bounds only nonlinear rules, which version 2 does not admit.
# A ceiling_only or unsupported limit below its ceiling is refused, never silently ignored.
LINEAR_CAPABILITIES = {"maxComponentBits": "unsupported", "maxDepth": "enforced", "maxDimension": "not_applicable",
                       "maxInputDigits": "ceiling_only", "maxLinearDimension": "enforced", "maxNodes": "enforced",
                       "maxSteps": "enforced", "maxWireBytes": "enforced", "maxWork": "unsupported"}


@dataclass(frozen=True)
class Step:
    rule: str
    premises: tuple[str, ...]
    witness: object


def require(condition, reason):
    if not condition:
        raise ReplayError(reason)


def within_ceiling(n, reason):
    """The dimension ceiling, reported as a resource refusal under a version 2 policy."""
    limit = _linear_dimension.get()
    if n > (MAX_DIMENSION if limit is None else limit):
        if limit is None:
            raise ReplayError(reason)
        raise PolicyRefusal(reason, category="resource_limit", limit="maxLinearDimension", phase="replay")


def linear_envelope(value, limits, phase):
    """Count JSON nodes and depth exactly as the Node.js runtime does, without recursion."""
    remaining, stack = limits["maxNodes"], [(value, 0)]
    while stack:
        item, depth = stack.pop()
        remaining -= 1
        if remaining < 0:
            raise PolicyRefusal("proof structure exceeds policy", category="resource_limit", limit="maxNodes",
                                phase=phase)
        if depth > limits["maxDepth"]:
            raise PolicyRefusal("proof structure exceeds policy", category="resource_limit", limit="maxDepth",
                                phase=phase)
        if isinstance(item, dict):
            stack.extend((child, depth + 1) for child in item.values())
        elif isinstance(item, list):
            stack.extend((child, depth + 1) for child in item)


def fields(value, label, *names):
    require(isinstance(value, dict) and value.keys() == set(names), f"invalid {label} fields")
    return value


def canonical(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8")


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "duplicate JSON key")
        result[key] = value
    return result


def numeric_json(_):
    raise ReplayError("only exact bounded integer indices use JSON numbers")


def integer_json(text):
    require(len(text) <= 10, "overlong integer index")
    value = int(text)
    require(0 <= value <= 2**32 - 1, "integer outside the portable index range")
    return value


def read_wire(path):
    with path.open("rb") as stream:
        raw = stream.read(MAX_BYTES + 1)
    require(len(raw) <= MAX_BYTES, "wire size exceeds the byte limit")
    try:
        value = json.loads(
            raw.decode("utf-8"),
            object_pairs_hook=unique_object,
            parse_int=integer_json,
            parse_float=numeric_json,
            parse_constant=numeric_json,
        )
        require(canonical(value) == raw, "expected canonical UTF-8 JSON with a final LF")
    except (UnicodeError, RecursionError, json.JSONDecodeError) as error:
        raise ReplayError("invalid wire JSON") from error
    return value


def rational(text):
    require(isinstance(text, str) and RATIONAL.fullmatch(text), "invalid bounded rational")
    value = Fraction(text)
    require(str(value) == text, "noncanonical rational")
    return value


def result_scalar(value):
    """Render a computed result, independently of Python's integer string limit."""
    def component(x):
        require(x.bit_length() <= LINEAR_LIMITS["maxComponentBits"], "result exceeds the component bit ceiling")
        # A 16,384-bit component can need 4,933 digits. Convert in chunks
        # below even Python's minimum nonzero threshold of 640 digits.
        if x.bit_length() <= 2048:
            return str(x)
        remaining, digits = abs(x), []
        while remaining:
            remaining, part = divmod(remaining, 10**600)
            digits.append(str(part).zfill(600) if remaining else str(part))
        return ("-" if x < 0 else "") + "".join(reversed(digits))

    numerator = component(value.numerator)
    return numerator if value.denominator == 1 else numerator + "/" + component(value.denominator)


def vector(values, size=None):
    require(isinstance(values, list), "expected a rational vector")
    if size is None:
        require(len(values) >= 1, "vector dimension outside bounds")
        within_ceiling(len(values), "vector dimension outside bounds")
    else:
        require(len(values) == size, "wrong vector dimension")
    return [rational(value) for value in values]


def matrix(values, rows, columns):
    require(isinstance(values, list) and len(values) == rows, "wrong matrix row count")
    return [vector(row, columns) for row in values]


def length(values, minimum=0):
    require(isinstance(values, list) and minimum <= len(values), "array dimension outside bounds")
    within_ceiling(len(values), "array dimension outside bounds")
    return len(values)


def symmetric(values):
    size = length(values, 1)
    result = matrix(values, size, size)
    require(all(result[i][j] == result[j][i] for i in range(size) for j in range(i)),
            "source matrix is not symmetric")
    return result


def wire_matrix(values):
    return [[str(entry) for entry in row] for row in values]


def proof_graph(proof):
    fields(proof, "proof", "format", "steps", "conclusion", "statement")
    require(proof["format"] == FORMAT, "wrong proof format")
    steps = proof["steps"]
    require(isinstance(steps, list) and 1 <= len(steps) <= MAX_STEPS, "invalid proof step count")
    nodes = {}
    for raw in steps:
        fields(raw, "proof step", "id", "rule", "premises", "witness")
        key, rule, parents = raw["id"], raw["rule"], raw["premises"]
        require(isinstance(key, str) and IDENTIFIER.fullmatch(key) and key not in nodes, "invalid or duplicate step ID")
        require(isinstance(rule, str) and rule in PREMISES, "unsupported proof rule")
        require(isinstance(parents, list) and len(parents) == len(PREMISES[rule]), "incorrect premise count")
        for parent, expected_rule in zip(parents, PREMISES[rule], strict=True):
            require(isinstance(parent, str) and parent in nodes, "missing or forward premise")
            require(nodes[parent].rule == expected_rule, "incorrect premise rule")
        nodes[key] = Step(rule, tuple(parents), raw["witness"])

    root = proof["conclusion"]
    require(isinstance(root, str) and root in nodes, "missing conclusion")
    reachable = set()
    pending = [root]
    while pending:
        key = pending.pop()
        if key not in reachable:
            reachable.add(key)
            pending.extend(nodes[key].premises)
    require(reachable == nodes.keys(), "unreachable proof step")
    return nodes, nodes[root]


def replay_signed_gram(nodes, root):
    require(root.witness is None, "unexpected final signed Gram witness")
    block_id = root.premises[0]
    block_step = nodes[block_id]
    left_id, right_id, coefficient_id = block_step.premises
    left = vector(nodes[left_id].witness)
    width = len(left)
    right = vector(nodes[right_id].witness, width)
    c = rational(nodes[coefficient_id].witness)
    require(c > 0, "signed Gram coefficient must be positive")

    proposed_block = fields(block_step.witness, "signed Gram block", "matrix")
    block = matrix(proposed_block["matrix"], width, width)
    exact = [[c * (u * up - v * vp) for up, vp in zip(left, right, strict=True)]
             for u, v in zip(left, right, strict=True)]
    require(block == exact, "signed Gram block differs from the declared inputs")

    if root.rule == "negativeGramCoordinate":
        index = next((i for i in range(width) if abs(left[i]) < abs(right[i])), None)
        require(index is not None, "no negative coordinate")
        energy = c * (left[index] ** 2 - right[index] ** 2)
        require(energy < 0 and energy == block[index][index], "incorrect coordinate energy")
        return {"type": "notPositiveSemidefinite", "matrix": wire_matrix(block),
                "witness": [str(int(i == index)) for i in range(width)],
                "quadraticValue": result_scalar(energy)}

    explicit_step = nodes[root.premises[1]]
    require(explicit_step.premises == (block_id,), "Gram witness is bound to another block")
    # The 2-by-2 minors give both the Gram determinant and its orthogonal vector.
    skew = [[u * vp - up * v for up, vp in zip(left, right, strict=True)]
            for u, v in zip(left, right, strict=True)]
    determinant = sum(skew[i][j] ** 2 for i in range(width) for j in range(i + 1, width))
    orthogonal = [sum(left[i] * skew[i][j] for i in range(width)) for j in range(width)]

    supplied = fields(explicit_step.witness, "explicit Gram witness", "gramDeterminant", "vector")
    require(determinant > 0 and rational(supplied["gramDeterminant"]) == determinant,
            "incorrect or nonpositive Gram determinant")
    witness = vector(supplied["vector"], width)
    require(witness == orthogonal, "incorrect orthogonal vector for the declared block")
    energy = sum(witness[i] * block[i][j] * witness[j]
                 for i in range(width) for j in range(width))
    require(energy < 0 and energy == -c * determinant**2, "Gram energy does not prove strict negativity")
    return {
        "type": "notPositiveSemidefinite",
        "matrix": wire_matrix(block),
        "witness": [str(coordinate) for coordinate in witness],
        "quadraticValue": result_scalar(energy),
    }


def replay_shifted_factor(nodes, root):
    a = symmetric(nodes[root.premises[0]].witness)
    n = len(a)

    evidence = fields(root.witness, "shifted-factor witness", "factor", "shift")
    tau = rational(evidence["shift"])
    require(tau > 0, "shift must be positive")
    factor = evidence["factor"]
    require(isinstance(factor, list) and len(factor) == n, "wrong factor row count")
    first = factor[0]
    require(isinstance(first, list) and len(first) <= MAX_DIMENSION, "invalid factor width")
    rows = matrix(factor, n, len(first))

    # Symmetry lets each off-diagonal residual contribute twice.
    residual_squared = Fraction(0)
    for i, row in enumerate(rows):
        for j in range(i + 1):
            residual = a[i][j] - sum(x * y for x, y in zip(row, rows[j], strict=True))
            if i == j:
                residual_squared += (residual - tau) ** 2
            else:
                residual_squared += 2 * residual**2
    require(residual_squared < tau**2, "shifted-factor residual violates the strict bound")
    return {"type": "positiveDefinite", "matrix": wire_matrix(a)}


def dot(left, right):
    return sum(a * b for a, b in zip(left, right, strict=True))


def check_ldl(source, witness, *, semidefinite):
    size = len(source)
    factor = fields(witness, "congruence", "lower", "diagonal")
    lower = matrix(factor["lower"], size, size)
    diagonal = vector(factor["diagonal"], size)
    require(all(value >= 0 if semidefinite else value > 0 for value in diagonal),
            "invalid congruence diagonal")
    require(all(row[i] == 1 and not any(row[i + 1:]) for i, row in enumerate(lower)),
            "non-unit lower factor")
    for i, row in enumerate(lower):
        weighted = [pivot * entry for pivot, entry in zip(diagonal, row, strict=True)]
        require([dot(weighted, other) for other in lower] == source[i], "wrong congruence")


def replay_ldl(nodes, root):
    a = symmetric(nodes[root.premises[0]].witness)
    check_ldl(a, root.witness, semidefinite=False)
    return {"type": "positiveDefinite", "matrix": wire_matrix(a)}


def determinant(source):
    rows = [row.copy() for row in source]
    value = Fraction(1)
    for column, row in enumerate(rows):
        pivot = next((i for i in range(column, len(rows)) if rows[i][column]), None)
        if pivot is None:
            return Fraction(0)
        if pivot != column:
            rows[pivot], rows[column] = row, rows[pivot]
            row = rows[column]
            value = -value
        scale = row[column]
        value *= scale
        for below in rows[column + 1:]:
            if not below[column]:
                continue
            ratio = below[column] / scale
            for entry in range(column + 1, len(rows)):
                below[entry] -= ratio * row[entry]
    return value


def check_restricted_hessian(source):
    # Sylvester's criterion without row exchanges. Each pivot is the ratio
    # of successive leading determinants (starting at 1). Compute those
    # ratios directly from the form, independently of the supplied LDL.
    rows = [row.copy() for row in source]
    for column, row in enumerate(rows):
        pivot = row[column]
        require(pivot > 0, "nonpositive restricted Hessian")
        for below in rows[column + 1:]:
            if not below[column]:
                continue
            ratio = below[column] / pivot
            for entry in range(column + 1, len(rows)):
                below[entry] -= ratio * row[entry]


def indices(values, size, limit):
    require(isinstance(values, list) and len(values) == size, "wrong minor index count")
    require(all(type(i) is int and 0 <= i < limit for i in values),
            "minor index outside bounds")
    require(len(set(values)) == size, "repeated minor index")
    return values


def replay_affine_minimum(nodes, root):
    require(root.witness is None, "unexpected final affine witness")
    feasible_id = root.premises[0]
    feasible, positive, stationary = (nodes[i] for i in root.premises)
    problem_id, = feasible.premises
    basis_id, = positive.premises
    basis = nodes[basis_id]
    require(stationary.premises == (feasible_id, basis_id)
            and basis.premises == (problem_id,) and stationary.witness is None,
            "inconsistent affine dependencies")
    problem = fields(nodes[problem_id].witness, "quadratic problem",
                     "hessian", "linear", "constraints", "rhs")
    linear = vector(problem["linear"])
    size = len(linear)
    hessian = matrix(problem["hessian"], size, size)
    require(hessian == list(map(list, zip(*hessian, strict=True))), "nonsymmetric Hessian")
    rows = problem["constraints"]
    require(isinstance(rows, list) and len(rows) <= MAX_DIMENSION, "too many constraints")
    constraints = matrix(rows, len(rows), size)
    rhs = vector(problem["rhs"], len(constraints))
    point = vector(fields(feasible.witness, "feasibility", "point")["point"], size)
    require([dot(row, point) for row in constraints] == rhs, "infeasible point")

    witness = fields(basis.witness, "kernel basis", "columns", "constraintRows",
                     "constraintColumns", "basisRows")
    columns = witness["columns"]
    require(isinstance(columns, list) and len(columns) <= size, "invalid basis size")
    width = len(columns)
    directions = matrix(columns, width, size)
    rank = size - width
    select_rows = indices(witness["constraintRows"], rank, len(constraints))
    select_cols = indices(witness["constraintColumns"], rank, size)
    select_basis = indices(witness["basisRows"], width, size)
    require(determinant([[constraints[i][j] for j in select_cols] for i in select_rows]),
            "singular constraint minor")
    require(determinant([[column[i] for column in directions] for i in select_basis]),
            "singular kernel minor")
    require(all(not dot(row, direction) for row in constraints for direction in directions),
            "basis outside constraint kernel")

    images = [[dot(row, right) for row in hessian] for right in directions]
    restricted = [[dot(left, image) for image in images] for left in directions]
    check_restricted_hessian(restricted)
    check_ldl(restricted, positive.witness, semidefinite=False)

    applied = [dot(row, point) for row in hessian]
    gradient = [a + b for a, b in zip(applied, linear, strict=True)]
    require(all(not dot(direction, gradient) for direction in directions), "nonstationary point")
    value = dot(point, applied) / 2 + dot(linear, point)
    return {"type": "uniqueGlobalMinimum", "problem": problem,
            "point": list(map(str, point)), "value": result_scalar(value)}


def replay_spectral_shift(nodes, root):
    leakage, shifted = (nodes[i] for i in root.premises)
    require(root.witness is None and leakage.premises == shifted.premises,
            "spectral facts must share the same core and shift")
    core, scalar = (nodes[i] for i in leakage.premises)
    original = symmetric(nodes[core.premises[0]].witness)
    n = len(original)
    shift = rational(scalar.witness)
    eta = rational(fields(leakage.witness, "leakage", "eta")["eta"])
    require(0 <= eta <= shift / 4, "invalid leakage tolerance")

    evidence = fields(core.witness, "core", "columns", "coordinates", "projector")
    width = length(evidence["columns"])
    require(width <= n, "core exceeds the ambient dimension")
    columns = matrix(evidence["columns"], width, n)
    left = matrix(evidence["coordinates"], width, n)
    projector = symmetric(evidence["projector"])
    require(len(projector) == n, "wrong projector dimension")
    require(all(dot(row, col) == int(i == j) for i, row in enumerate(left)
                for j, col in enumerate(columns)), "core coordinates are not a left inverse")
    # P = C B and B C = I imply idempotence and range(P) = range(C).
    require(all(projector[i][j] == sum(col[i] * row[j] for col, row in zip(columns, left, strict=True))
                for i in range(n) for j in range(n)), "core does not span the declared projector")

    # Symmetry lets us compute A(I-P) instead of (I-P)A. The norm is identical.
    error_squared = sum((entry - dot(row, projector[j])) ** 2 for row in original
                        for j, entry in enumerate(row))
    require(error_squared <= eta**2, "whole-complement leakage exceeds its tolerance")
    applied = [[dot(row, col) + Fraction(11, 12) * shift * coordinate
                for row, coordinate in zip(original, col, strict=True)] for col in columns]
    restricted = [[dot(col, image) for image in applied] for col in columns]
    check_ldl(restricted, shifted.witness, semidefinite=True)
    return {"type": "matrixLowerBound", "matrix": wire_matrix(original), "lowerBound": str(-shift)}


def replay_complement_budget(nodes, root):
    source, scalar = (nodes[i] for i in root.premises)
    original = symmetric(source.witness)
    n = len(original)
    shift = rational(scalar.witness)
    w = fields(root.witness, "complement budget", "columns", "complement", "gamma",
               "coreGram", "complementGram", "coreMargin", "complementBudget")
    width = length(w["columns"])
    gamma = rational(w["gamma"])
    require(width <= n and shift >= 0 and gamma > 0, "invalid core width, shift or gamma")
    core = matrix(w["columns"], width, n)
    complement = matrix(w["complement"], n - width, n)
    require(all(dot(column, other) == 0 for column in core for other in complement),
            "complement is not orthogonal to the core")

    def gram(columns):
        return [[dot(column, other) for other in columns] for column in columns]

    core_gram, complement_gram = gram(core), gram(complement)
    check_ldl(core_gram, w["coreGram"], semidefinite=False)
    check_ldl(complement_gram, w["complementGram"], semidefinite=False)
    hc = [[dot(row, column) for row in original] for column in core]
    hn = [[dot(row, column) for row in original] for column in complement]
    margin = [[dot(column, image) + (shift - gamma) * core_gram[i][j]
               for j, image in enumerate(hc)] for i, column in enumerate(core)]
    excess = [[gamma * (shift - gamma / 4) * complement_gram[i][j] - dot(u, v)
               for j, v in enumerate(hn)] for i, u in enumerate(hn)]
    check_ldl(margin, w["coreMargin"], semidefinite=True)
    check_ldl(excess, w["complementBudget"], semidefinite=True)
    return {"type": "matrixLowerBound", "matrix": wire_matrix(original), "lowerBound": str(-shift)}


def replay_singular_schur(nodes, root):
    a = symmetric(nodes[root.premises[0]].witness)
    size = len(a) - 1
    require(size >= 1, "the predecessor must be nonempty")
    w = fields(root.witness, "Schur witness", "predecessorLdl", "kernel", "scale")
    predecessor = [row[:-1] for row in a[:-1]]
    check_ldl(predecessor, w["predecessorLdl"], semidefinite=True)
    kernel = vector(w["kernel"], size)
    scale = rational(w["scale"])
    require(all(not dot(row, kernel) for row in predecessor), "invalid predecessor kernel direction")
    coupling = dot(a[-1][:-1], kernel)
    require(coupling != 0, "shell does not couple to the kernel direction")
    # The quadratic term on the predecessor vanishes by the checked kernel premise.
    energy = 2 * scale * coupling + a[-1][-1]
    require(energy < 0, "Schur witness is not strictly negative")
    full = [result_scalar(scale * value) for value in kernel] + ["1"]
    return {"type": "notPositiveSemidefinite", "matrix": wire_matrix(a), "witness": full,
            "quadraticValue": result_scalar(energy)}


def transpose_apply(rows, values, n):
    return [sum(row[j] * value for row, value in zip(rows, values, strict=True)) for j in range(n)]


def replay_inconsistency(nodes, root):
    problem = fields(nodes[root.premises[0]].witness, "linear system", "variables", "matrix", "rhs")
    n = problem["variables"]
    require(type(n) is int and 0 <= n, "invalid variable count")
    within_ceiling(n, "invalid variable count")
    m = length(problem["matrix"])
    rows = matrix(problem["matrix"], m, n)
    rhs = vector(problem["rhs"], m)
    left = vector(fields(root.witness, "inconsistency", "left")["left"], m)
    require(not any(transpose_apply(rows, left, n)) and dot(left, rhs) != 0,
            "left witness does not contradict the original system")
    return {"type": "linearSystemInconsistent", "system": problem}


def replay_lp(nodes, root):
    problem = fields(nodes[root.premises[0]].witness, "linear program", "objective", "constraints", "rhs")
    cost = vector(problem["objective"])
    n, m = len(cost), length(problem["constraints"])
    rows = matrix(problem["constraints"], m, n)
    rhs = vector(problem["rhs"], m)
    w = root.witness
    require(isinstance(w, dict), "expected an LP certificate")
    kind = w.get("kind")
    if kind == "infeasible":
        fields(w, "infeasibility", "kind", "dual")
        dual = vector(w["dual"], m)
        require(all(y >= 0 for y in transpose_apply(rows, dual, n)) and dot(rhs, dual) < 0,
                "invalid Farkas multiplier")
        return {"type": "linearProgramInfeasible", "problem": problem}
    require(kind in ("optimal", "unbounded"), "unknown LP certificate")
    fields(w, "LP certificate", "kind", "primal", "dual" if kind == "optimal" else "ray")
    point = vector(w["primal"], n)
    require(all(x >= 0 for x in point) and [dot(row, point) for row in rows] == rhs,
            "LP point is infeasible")
    if kind == "unbounded":
        ray = vector(w["ray"], n)
        require(all(x >= 0 for x in ray) and not any(dot(row, ray) for row in rows)
                and dot(cost, ray) < 0, "invalid improving recession direction")
        return {"type": "linearProgramUnbounded", "problem": problem}
    dual = vector(w["dual"], m)
    slacks = [c - y for c, y in zip(cost, transpose_apply(rows, dual, n), strict=True)]
    require(all(s >= 0 and s * x == 0 for s, x in zip(slacks, point, strict=True)),
            "dual feasibility or complementary slackness failed")
    return {"type": "linearProgramOptimal", "problem": problem, "point": list(map(str, point)),
            "value": result_scalar(dot(cost, point))}


def replay_sos(nodes, root):
    polynomial = vector(nodes[root.premises[0]].witness)
    require(len(polynomial) == 1 or polynomial[-1] != 0, "polynomial has a redundant leading zero")
    squares = fields(root.witness, "sum of squares", "squares")["squares"]
    length(squares)
    coefficients = [Fraction(0)] * len(polynomial)
    for square in squares:
        terms = [(i, value) for i, value in enumerate(vector(square)) if value]
        for offset, (i, value) in enumerate(terms):
            require(2 * i < len(polynomial), "square exceeds target degree")
            coefficients[2*i] += value**2
            for j, prior in terms[:offset]:
                coefficients[i+j] += 2 * prior * value
    require(coefficients == polynomial, "squares do not reproduce the target polynomial")
    return {"type": "polynomialNonnegative", "coefficients": list(map(str, polynomial))}


def replay_tree(nodes, root):
    problem = fields(nodes[root.premises[0]].witness, "stopping problem", "nodes", "delay", "limit")
    raw_nodes, delay = problem["nodes"], problem["delay"]
    size = length(raw_nodes, 1)
    require(type(delay) is int and 0 <= delay <= 2**32 - 1, "invalid stopping delay")
    limit = rational(problem["limit"])
    children, costs = [], []
    for i, item in enumerate(raw_nodes):
        require(isinstance(item, dict), "invalid tree node")
        if item.get("kind") == "fork":
            fields(item, "fork", "kind", "cost", "left", "right")
            pair = indices([item["left"], item["right"]], 2, size)
            require(all(child > i for child in pair), "child must follow its parent")
            children.append(pair)
        else:
            fields(item, "leaf", "kind", "cost")
            require(item["kind"] == "leaf", "unknown node kind")
            children.append([])
        costs.append(rational(item["cost"]))
    require(sorted(child for pair in children for child in pair) == list(range(1, size)),
            "each non-root node must have exactly one parent")
    paths = []

    def visit(path):
        descendants = children[path[-1]]
        if descendants:
            for child in descendants:
                visit([*path, child])
        else:
            paths.append(path)

    visit([0])
    if root.rule == "stoppingCover":
        raw = fields(root.witness, "cover", "cover")["cover"]
        cover = set(indices(raw, length(raw, 1), size))
        for path in paths:
            chosen = [(depth, node) for depth, node in enumerate(path) if node in cover]
            require(len(chosen) == 1, "each full path needs exactly one selected node")
            depth, node = chosen[0]
            require((not children[node] or depth >= delay) and costs[node] <= limit,
                    "cover selects an ineligible or over-limit node")
        return {"type": "stoppingCoverExists", "problem": problem}
    raw = fields(root.witness, "high path", "path")["path"]
    path = indices(raw, length(raw, 1), size)
    require(path in paths, "high path must be a complete root-to-leaf path")
    require(all(costs[node] > limit for depth, node in enumerate(path)
                if not children[node] or depth >= delay), "high path fails strict threshold")
    return {"type": "strictHighPathExists", "problem": problem}


class FilterBudget:
    """Fixed limits for the independent oracle; native policies may be stricter."""

    def __init__(self):
        # Two graph steps and one separately parsed goal value.
        self.left = 1_000_000 - 3
        self.parsed = {}

    def charge(self, n=1):
        self.left -= n
        require(self.left >= 0, "filter work limit")

    def scalar(self, raw):
        self.charge()
        # Cache only successful canonical parses within this proof. A repeated
        # coefficient still consumes one unit, including after the cache fills.
        if type(raw) is not str:
            return rational(raw)
        value = self.parsed.get(raw)
        if value is None:
            value = rational(raw)
            if value.denominator == 1:
                value = value.numerator
            if len(self.parsed) < 4096:
                self.parsed[raw] = value
        return value

    def arithmetic(self, n, d):
        self.charge()
        require(max(n.bit_length(), d.bit_length()) <= 16_384, "filter component bit limit")
        # Integers are exact rationals. Preserve the unreduced width check above.
        return n if d == 1 else Fraction(n, d)

    def add(self, x, y):
        return self.arithmetic(x.numerator*y.denominator + y.numerator*x.denominator, x.denominator*y.denominator)

    def mul(self, x, y):
        return self.arithmetic(x.numerator*y.numerator, x.denominator*y.denominator)

    def div(self, x, y):
        return self.arithmetic(x.numerator*y.denominator, x.denominator*y.numerator)


def check_filter_boundary(a, method, meter):
    require(a[0] == 1, "wrong constant term")
    if method == "l1":
        require(sum_metered(map(abs, a[1:]), meter) <= 1, "l1 bound failed")
        return
    require(method == "chebyshev", "unsupported boundary certificate")
    slope = sum_metered((meter.mul(j*j, abs(a[j])) for j in range(1, len(a))), meter)
    # Cover [-1,1] with dyadic cells. The Chebyshev derivative bound
    # controls the whole cell, including both endpoints.
    def cover(left, right, depth):
        meter.charge()
        mid = meter.div(meter.add(left, right), 2)
        radius = meter.div(meter.add(right, -left), 2)
        val = prev = Fraction(1)
        term = mid
        for coef in a[1:]:
            val = meter.add(val, meter.mul(coef, term))
            prev, term = term, meter.add(meter.mul(meter.mul(2, mid), term), -prev)
        require(val >= 0, "negative real part")
        if val < meter.mul(slope, radius):
            require(depth < 18, "unresolved boundary at depth limit")
            cover(left, mid, depth + 1)
            cover(mid, right, depth + 1)
    cover(-1, 1, 0)


def sum_metered(values, meter):
    total = 0
    for x in values:
        total = meter.add(total, x)
    return total


def check_filter_psd(moments, q, meter):
    # Work on successively smaller symmetric forms. In a PSD matrix, a zero
    # diagonal element forces its entire row to vanish.
    moments[0] = meter.add(moments[0], -q)
    form = [[moments[abs(i - j)] for j in range(len(moments))] for i in range(len(moments))]
    while form:
        meter.charge()
        pivot, *tail = form[0]
        require(pivot >= 0, "negative shifted Toeplitz pivot")
        form = [row[1:] for row in form[1:]]
        if pivot == 0:
            require(not any(tail), "nonzero cross term at a zero pivot")
            continue
        for i, v in enumerate(tail):
            ratio = meter.div(v, pivot)
            for j in range(i, len(tail)):
                form[i][j] = form[j][i] = meter.add(form[i][j], -meter.mul(ratio, tail[j]))


def check_bernstein(a, raw, meter):
    """Expand the asserted factorization. A leaf must cover its entire dyadic cell."""
    b = fields(raw, "Bernstein", "kind", "left", "right", "square", "residual", "tree")
    require(b["kind"] == "bernsteinV1" and a[0] == 1, "invalid boundary method or normalization")
    left, right = b["left"], b["right"]
    require(all(type(k) is int and 0 <= k < len(a) for k in (left, right)), "invalid endpoint exponent")
    n = len(a) - left - right - 2 * (length(b["square"], 1) - 1) - 1
    require(n >= 0 and length(b["residual"], 1) == n + 1, "factor degree mismatch")
    square = list(map(meter.scalar, b["square"]))
    residual = list(map(meter.scalar, b["residual"]))
    require(square[-1] != 0, "zero leading coefficient")

    def multiply(p, q):
        result = [0] * (len(p) + len(q) - 1)
        for i, x in enumerate(p):
            for j, y in enumerate(q):
                result[i+j] = meter.add(result[i+j], meter.mul(x, y))
        return result

    # Use the closed coefficient formula for T_j, independently of the proposer.
    coeffs = [0] * len(a)
    for j, x in enumerate(a):
        for i in range(j+1):
            k = (j-i) // 2
            c = 1 if j == 0 else 0
            if j and (j-i) % 2 == 0:
                c = (-1)**k * j * comb(j-k, k) * 2**i // (2*(j-k))
            coeffs[i] = meter.add(coeffs[i], meter.mul(c, x))
    product = multiply(multiply(square, square), residual)
    for i in range(left + right):
        product = multiply(product, [1, 1 if i < left else -1])
    require(product == coeffs, "incorrect polynomial factorization")

    # Substitute x=2t-1, convert monomials to Bernstein coefficients, then
    # split at 1/2. Every marker consumes one pending cell in preorder.
    powers = [meter.mul(2**k, sum_metered(
        (meter.mul(residual[j], (-1)**(j-k) * comb(j, k)) for j in range(k, n+1)), meter))
        for k in range(n+1)]
    controls = [sum_metered((meter.div(meter.mul(powers[k], comb(i, k)), comb(n, k))
                             for k in range(i+1)), meter) for i in range(n+1)]
    tree = b["tree"]
    require(isinstance(tree, str) and 1 <= len(tree) <= 4095 and set(tree) <= set("01"), "invalid tree")
    markers = iter(tree)

    def visit(row, depth):
        meter.charge()
        mark = next(markers, None)
        require(mark is not None, "incomplete boundary subdivision")
        if mark == "0":
            require(min(row) >= 0, "negative Bernstein control")
            return
        require(depth < 30, "subdivision limit")
        lhs, rhs = [row[0]], [row[-1]]
        while len(row) > 1:
            row = [meter.div(meter.add(x, y), 2) for x, y in zip(row, row[1:])]
            lhs.append(row[0])
            rhs.append(row[-1])
        visit(lhs, depth+1)
        visit(rhs[::-1], depth+1)

    visit(controls, 0)
    require(next(markers, None) is None, "trailing subdivision data")


def check_contacts(moments, evidence, meter):
    value = meter.scalar(evidence["value"])
    contacts = evidence["contacts"]
    require(length(contacts) <= len(moments), "contact count exceeds dimension")
    expected = [value] + [0] * (len(moments)-1)
    previous = -2
    for pair in contacts:
        require(length(pair) == 2, "invalid contact pair")
        x, t = map(meter.scalar, pair)
        require(previous < x <= 1 and x >= -1 and t > 0, "invalid contact support")
        previous = x
        terms = [1, x]
        while len(terms) < len(moments):
            terms.append(meter.add(meter.mul(meter.mul(2, x), terms[-1]), -terms[-2]))
        for j in range(len(moments)):
            expected[j] = meter.add(expected[j], meter.mul(t, terms[j]))
    require(expected == moments, "contact moments disagree")
    return value


def replay_positive_real(nodes, root):
    meter = FilterBudget()
    p = fields(nodes[root.premises[0]].witness, "filter problem", "kind", "rows", "columns", "signs", "rowMajor")
    h, d, signs = p["rows"], p["columns"], p["signs"]
    require(p["kind"] == "positiveRealHingeV1", "unknown filter problem")
    require(type(h) is int and 1 <= h <= 4096 and type(d) is int and 1 <= d <= MAX_DIMENSION,
            "invalid filter dimensions")
    require(signs in (["-1"], ["1"], ["-1", "1"]), "expected sorted string signs")
    raw = p["rowMajor"]
    require(isinstance(raw, list) and len(raw) == h*d, "invalid row-major matrix size")
    interval = root.rule == "positiveRealFilterBoundsV1"
    w = fields(root.witness, "filter witness", "a", "sign", "lower", "value", "boundary",
               *(("upper",) if interval else ()))
    require(w["sign"] in signs, "invalid filter sign")
    require(isinstance(w["a"], list) and len(w["a"]) == d, "invalid filter length")
    q = meter.scalar(w["value"])
    a = list(map(meter.scalar, w["a"]))
    upper = q
    if interval:
        meter.charge()  # second goal endpoint
        upper = meter.scalar(w["upper"])
        require(0 <= q <= upper, "invalid interval")
        check_bernstein(a, w["boundary"], meter)
    else:
        check_filter_boundary(a, w["boundary"], meter)
    require(isinstance(w["lower"], list) and len(w["lower"]) == len(signs), "missing sign-specific certificate")
    duals = []
    for sign, lower in zip(signs, w["lower"], strict=True):
        fields(lower, "filter dual", "sign", "box", *(("value", "contacts") if interval else ()))
        pairs = lower["box"]
        require(lower["sign"] == sign and isinstance(pairs, list) and len(pairs) <= h, "invalid dual sign or size")
        prev = -1
        weights = {}
        for pair in pairs:
            meter.charge()
            require(isinstance(pair, list) and len(pair) == 2, "invalid box entry")
            index, raw_weight = pair
            require(type(index) is int and prev < index < h, "invalid sparse index")
            weight = meter.scalar(raw_weight)
            require(0 < weight <= 1, "invalid box coefficient")
            weights[index] = int(sign)*weight
            prev = index
        duals.append(weights)
    matrix_rows = [list(map(meter.scalar, raw[i:i+d])) for i in range(0, h*d, d)]
    meter.charge(h)
    products = (sum_metered((meter.mul(x, y) for x, y in zip(row, a, strict=True)), meter)
                for row in matrix_rows)
    cost = sum_metered((max(0, int(w["sign"])*z) for z in products), meter)
    require(cost == upper, "incorrect feasible value")
    sign_values = []
    for weights, evidence in zip(duals, w["lower"], strict=True):
        moments = [sum_metered((meter.mul(u, matrix_rows[i][j]) for i, u in weights.items()), meter)
                   for j in range(d)]
        if interval:
            sign_values.append(check_contacts(moments, evidence, meter))
        else:
            check_filter_psd(moments, q, meter)
    if interval:
        require(min(sign_values) == q, "incorrect common bound")
        return {"type": root.rule, "problemSha256": sha256(canonical(p)).hexdigest(),
                "lower": str(q), "upper": str(upper)}
    return {"type": "positiveRealFilterOptimum", "problemSha256": sha256(canonical(p)).hexdigest(), "value": str(q)}


CONCLUSIONS = {
    "positiveRealFilterOptimum": replay_positive_real,
    "positiveRealFilterBoundsV1": replay_positive_real,
    "uniqueGlobalMinimum": replay_affine_minimum,
    "negativeQuadraticForm": replay_signed_gram,
    "negativeGramCoordinate": replay_signed_gram,
    "positiveByShiftedFactor": replay_shifted_factor,
    "positiveByLdl": replay_ldl,
    "spectralCoreShift": replay_spectral_shift,
    "wholeComplementBudgetShift": replay_complement_budget,
    "singularSchurWitness": replay_singular_schur,
    "linearInconsistency": replay_inconsistency,
    "linearProgramCertificate": replay_lp,
    "sumOfSquares": replay_sos,
    "stoppingCover": replay_tree,
    "strictHighPath": replay_tree,
}


def linear_ceiling(policy):
    """Validate a version 2 policy and return its linear dimension ceiling."""
    require(isinstance(policy, dict) and set(policy) == {"format", "allowedAssumptions", "allowedRules", "limits"},
            "invalid linear policy")
    require(policy["format"] == LINEAR_POLICY, "unknown linear policy")
    require(policy["allowedAssumptions"] == [], "only closed goals are supported")
    rules = policy["allowedRules"]
    require(isinstance(rules, list) and len(set(rules)) == len(rules) and set(rules) <= set(LINEAR_RULES),
            "policy version 2 admits only the linear rules")
    limits = policy["limits"]
    require(isinstance(limits, dict) and set(limits) == set(LINEAR_LIMITS), "invalid linear policy limits")
    require(all(type(limits[k]) is int and 1 <= limits[k] <= top for k, top in LINEAR_LIMITS.items()),
            "policy limit outside the supported range")
    require(limits["maxLinearDimension"] >= limits["maxDimension"], "linear ceiling below the general one")
    for key, capability in LINEAR_CAPABILITIES.items():
        if capability in ("ceiling_only", "unsupported") and limits[key] < LINEAR_LIMITS[key]:
            raise PolicyRefusal(f"{key} below {LINEAR_LIMITS[key]} is not enforced by the Python oracle; "
                                "use the Rust verifier for strict admission",
                                category="unsupported", limit=key, phase="policy")
    return limits, set(rules)


def replay(proof, goal, *, allow_filter=False, allow_bounds=False, linear_policy=None):
    if linear_policy is not None:
        limits, allowed = linear_ceiling(linear_policy)
        for value, phase in ((proof, "proof"), (goal, "goal")):
            linear_envelope(value, limits, phase)
            if len(canonical(value)) > limits["maxWireBytes"]:
                raise PolicyRefusal("wire size exceeds the policy", category="resource_limit",
                                    limit="maxWireBytes", phase=phase)
        steps = proof.get("steps") if isinstance(proof, dict) else None
        if isinstance(steps, list) and len(steps) > limits["maxSteps"]:
            raise PolicyRefusal("proof exceeds the step budget", category="resource_limit", limit="maxSteps",
                                phase="replay")
        require(isinstance(steps, list) and all(isinstance(step, dict) and step.get("rule") in allowed
                                                for step in steps),
                "proof rule is disabled by the linear policy")
        token = _linear_dimension.set(limits["maxLinearDimension"])
        try:
            return replay(proof, goal, allow_filter=allow_filter, allow_bounds=allow_bounds)
        finally:
            _linear_dimension.reset(token)
    nodes, root = proof_graph(proof)
    require(root.rule in CONCLUSIONS, "unsupported conclusion rule")
    if root.rule in ("positiveRealFilterOptimum", "positiveRealFilterBoundsV1"):
        enabled = allow_bounds if root.rule == "positiveRealFilterBoundsV1" else allow_filter
        require(enabled is True, "positive-real proof rules require explicit opt-in")
        require(len(canonical(proof)) <= MAX_BYTES and len(canonical(goal)) <= MAX_BYTES, "filter wire too large")
    computed = CONCLUSIONS[root.rule](nodes, root)
    # Python equates True with 1; the portable wire format distinguishes them.
    expected = canonical(computed)
    require(canonical(proof["statement"]) == expected, "declared proposition differs from the exact conclusion")
    require(canonical(goal) == expected, "independently supplied goal differs from the exact conclusion")
    return computed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("proof", type=Path)
    parser.add_argument("goal", type=Path)
    parser.add_argument("--allow-filter", action="store_true", help="permit standalone positive-real filter proofs")
    parser.add_argument("--allow-bounds", action="store_true", help="permit positive-real interval proofs")
    parser.add_argument("--linear-policy", type=Path, help="version 2 policy for linear rules above 24 variables")
    args = parser.parse_args()
    try:
        policy = read_wire(args.linear_policy) if args.linear_policy else None
        result = replay(read_wire(args.proof), read_wire(args.goal), allow_filter=args.allow_filter,
                        allow_bounds=args.allow_bounds, linear_policy=policy)
    except (OSError, ReplayError) as error:
        parser.exit(1, f"proof-v1 replay failed: {error}\n")
    sys.stdout.buffer.write(canonical(result))


if __name__ == "__main__":
    main()
