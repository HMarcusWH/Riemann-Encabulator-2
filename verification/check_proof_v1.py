#!/usr/bin/env python3
"""Independent exact replay for the signed Gram and shifted-factor proof-v1 rules."""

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
    raise ReplayError("this proof subset uses rational strings, not JSON numbers")


def read_wire(path):
    with path.open("rb") as stream:
        raw = stream.read(MAX_BYTES + 1)
    require(len(raw) <= MAX_BYTES, "wire size exceeds the byte limit")
    try:
        value = json.loads(
            raw.decode("utf-8"),
            object_pairs_hook=unique_object,
            parse_int=numeric_json,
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


def replay(proof, goal):
    nodes, root = proof_graph(proof)
    if root.rule == "negativeQuadraticForm":
        computed = replay_signed_gram(nodes, root)
    elif root.rule == "positiveByShiftedFactor":
        computed = replay_shifted_factor(nodes, root)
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
