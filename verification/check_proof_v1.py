#!/usr/bin/env python3
"""Independent Fraction replay for three closed proof-v1 workflows."""

import argparse
import json
import re
import sys
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path

FORMAT = "riemann-encabulator/proof-v1"
MAX_BYTES = 1_048_576
MAX_DIMENSION = 24
MAX_STEPS = 64
IDENTIFIER = re.compile(r"[A-Za-z][A-Za-z0-9_-]{0,47}")
RATIONAL = re.compile(r"(?:0|-?[1-9][0-9]{0,255})(?:/[1-9][0-9]{0,255})?")
PREMISES = {
    "rationalVector": (),
    "rationalScalar": (),
    "rationalSymmetricMatrix": (),
    "signedGramBlock": ("rationalVector", "rationalVector", "rationalScalar"),
    "explicitGramWitness": ("signedGramBlock",),
    "negativeQuadraticForm": ("signedGramBlock", "explicitGramWitness"),
    "positiveByShiftedFactor": ("rationalSymmetricMatrix",),
    "quadraticProblem": (),
    "affineFeasibility": ("quadraticProblem",),
    "kernelBasis": ("quadraticProblem",),
    "positiveOnKernel": ("kernelBasis",),
    "stationaryOnKernel": ("affineFeasibility", "kernelBasis"),
    "uniqueGlobalMinimum": ("affineFeasibility", "positiveOnKernel", "stationaryOnKernel"),
}


class ReplayError(ValueError):
    """The supplied portable proof did not establish the supplied goal."""


@dataclass(frozen=True)
class Step:
    rule: str
    premises: tuple[str, ...]
    witness: object


def require(condition, reason):
    if not condition:
        raise ReplayError(reason)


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
    require(len(text) <= 3, "overlong integer index")
    return int(text)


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


def vector(values, size=None):
    require(isinstance(values, list), "expected a rational vector")
    if size is None:
        require(1 <= len(values) <= MAX_DIMENSION, "vector dimension outside bounds")
    else:
        require(len(values) == size, "wrong vector dimension")
    return [rational(value) for value in values]


def matrix(values, rows, columns):
    require(isinstance(values, list) and len(values) == rows, "wrong matrix row count")
    return [vector(row, columns) for row in values]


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
    block_id, explicit_id = root.premises
    block_step, explicit_step = nodes[block_id], nodes[explicit_id]
    require(explicit_step.premises == (block_id,), "Gram witness is bound to another block")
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
        "quadraticValue": str(energy),
    }


def replay_shifted_factor(nodes, root):
    supplied = nodes[root.premises[0]].witness
    require(isinstance(supplied, list) and 1 <= len(supplied) <= MAX_DIMENSION, "invalid symmetric matrix size")
    n = len(supplied)
    a = matrix(supplied, n, n)
    require(all(a[i][j] == a[j][i] for i in range(n) for j in range(i)), "source matrix is not symmetric")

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
            ratio = below[column] / scale
            for entry in range(column + 1, len(rows)):
                below[entry] -= ratio * row[entry]
    return value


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

    restricted = [[dot(left, [dot(row, right) for row in hessian]) for right in directions]
                  for left in directions]
    # Independent Sylvester test, alongside replay of the supplied congruence.
    require(all(determinant([row[:k] for row in restricted[:k]]) > 0
                for k in range(1, width + 1)), "nonpositive restricted Hessian")
    factor = fields(positive.witness, "restricted congruence", "lower", "diagonal")
    lower = matrix(factor["lower"], width, width)
    diagonal = vector(factor["diagonal"], width)
    require(all(value > 0 for value in diagonal), "nonpositive congruence diagonal")
    require(all(lower[i][i] == 1 and not any(lower[i][i + 1:]) for i in range(width)),
            "non-unit lower factor")
    require(all(sum(lower[i][k] * diagonal[k] * lower[j][k] for k in range(width))
                == restricted[i][j] for i in range(width) for j in range(width)),
            "wrong restricted congruence")

    applied = [dot(row, point) for row in hessian]
    gradient = [a + b for a, b in zip(applied, linear, strict=True)]
    require(all(not dot(direction, gradient) for direction in directions), "nonstationary point")
    value = dot(point, applied) / 2 + dot(linear, point)
    return {"type": "uniqueGlobalMinimum", "problem": problem,
            "point": list(map(str, point)), "value": str(value)}


def replay(proof, goal):
    nodes, root = proof_graph(proof)
    if root.rule == "negativeQuadraticForm":
        computed = replay_signed_gram(nodes, root)
    elif root.rule == "positiveByShiftedFactor":
        computed = replay_shifted_factor(nodes, root)
    elif root.rule == "uniqueGlobalMinimum":
        computed = replay_affine_minimum(nodes, root)
    else:
        raise ReplayError("unsupported conclusion rule")
    require(proof["statement"] == computed, "declared proposition differs from the exact conclusion")
    require(goal == computed, "independently supplied goal differs from the exact conclusion")
    return computed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("proof", type=Path)
    parser.add_argument("goal", type=Path)
    args = parser.parse_args()
    try:
        result = replay(read_wire(args.proof), read_wire(args.goal))
    except (OSError, ReplayError) as error:
        parser.exit(1, f"proof-v1 replay failed: {error}\n")
    sys.stdout.buffer.write(canonical(result))


if __name__ == "__main__":
    main()
