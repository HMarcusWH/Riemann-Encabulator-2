#!/usr/bin/env python3
"""Recompute the bounded conditional calculus independently using exact fractions.

The report certifies the mathematical replay. Native arithmetic work and intermediate
component budgets belong to the Rust verifier, which can use different algorithms.
Pass its receipt to compare the two dispositions and all three input identities.
"""

import argparse
import hashlib
import json
import math
import re
import sys
from decimal import Decimal
from pathlib import Path

import check_proof_v1 as closed
from check_proof_v1 import ReplayError, canonical, fields, require

PREFIX = "riemann-encabulator/"
PROOF_FORMAT = PREFIX + "conditional-proof-v1"
GOAL_FORMAT = PREFIX + "conditional-goal-v1"
POLICY_FORMAT = PREFIX + "conditional-policy-v1"
RULES = {"assume", "closedReplay", "addLowerBounds", "weakenLowerBound", "positiveFromLowerBound"}
CEILINGS = {
    "maxWireBytes": closed.MAX_BYTES, "maxDepth": 12, "maxNodes": 131_072,
    "maxSteps": closed.MAX_STEPS, "maxDimension": closed.MAX_DIMENSION,
    "maxInputDigits": 256, "maxComponentBits": 16_384, "maxWork": 1_000_000,
}


def decode(raw, limits):
    require(len(raw) <= limits["maxWireBytes"], "wire byte limit exceeded")
    try:
        value = json.loads(raw.decode("utf-8"), object_pairs_hook=closed.unique_object,
                           parse_int=closed.integer_json, parse_float=closed.numeric_json,
                           parse_constant=closed.numeric_json)
        pending = [(value, 0)]
        count = 0
        while pending:
            item, depth = pending.pop()
            count += 1
            require(count <= limits["maxNodes"] and depth <= limits["maxDepth"],
                    "wire shape limit exceeded")
            require(type(item) is not bool, "boolean is outside the wire vocabulary")
            children = item.values() if isinstance(item, dict) else item if isinstance(item, list) else ()
            pending.extend((child, depth + 1) for child in children)
        require(canonical(value) == raw, "expected canonical UTF-8 bytes with final LF")
    except (UnicodeError, RecursionError, json.JSONDecodeError) as error:
        raise ReplayError("invalid wire JSON") from error
    return value


def document(value, label, expected_format, *names):
    fields(value, label, "format", *names)
    require(value["format"] == expected_format, f"unknown {label} format")


def natural(value, maximum, label):
    require(type(value) is int and 0 <= value <= maximum, f"invalid {label}")
    return value


def unique(values, label, allowed=None):
    require(isinstance(values, list), f"expected {label} list")
    keys = set()
    for value in values:
        if allowed is not None:
            require(isinstance(value, str) and value in allowed, f"unknown {label}")
        key = canonical(value)
        require(key not in keys, f"duplicate {label}")
        keys.add(key)
    return keys


def result_scalar(value, bits):
    # Result coordinates and objective values have the output digit ceiling.
    # Decimal constructs a bounded integer without Python's process-wide int-string limit.
    require(isinstance(value, str) and len(value) <= 9870, "invalid result scalar")
    match = re.fullmatch(r"(0|-?[1-9][0-9]{0,4932})(?:/([1-9][0-9]{0,4932}))?", value)
    require(match is not None, "invalid result scalar")
    numerator = int(Decimal(match[1]))
    denominator = int(Decimal(match[2])) if match[2] else 1
    require(max(abs(numerator).bit_length(), denominator.bit_length()) <= bits, "result bit limit exceeded")
    require(not match[2] or (denominator > 1 and math.gcd(numerator, denominator) == 1),
            "noncanonical result scalar")


def check_tree(problem):
    fields(problem, "tree", "delay", "limit", "nodes")
    natural(problem["delay"], 2**32 - 1, "stopping delay")
    closed.rational(problem["limit"])
    nodes = problem["nodes"]
    n = closed.length(nodes, 1)
    children = []
    for i, node in enumerate(nodes):
        require(isinstance(node, dict), "invalid tree node")
        if node.get("kind") == "fork":
            fields(node, "fork", "kind", "cost", "left", "right")
            pair = closed.indices([node["left"], node["right"]], 2, n)
            require(all(i < j for j in pair), "child must follow its parent")
            children.extend(pair)
        else:
            fields(node, "leaf", "kind", "cost")
            require(node["kind"] == "leaf", "unknown tree node")
        closed.rational(node["cost"])
    require(sorted(children) == list(range(1, n)), "invalid tree parentage")


def check_atom(atom, bits):
    """Validate the grammar of a proposition without requiring a witness for it."""
    require(isinstance(atom, dict) and isinstance(atom.get("type"), str), "invalid atom")
    kind = atom["type"]
    if kind in ("positiveDefinite", "matrixLowerBound", "notPositiveSemidefinite"):
        extra = {"positiveDefinite": (), "matrixLowerBound": ("lowerBound",),
                 "notPositiveSemidefinite": ("witness", "quadraticValue")}[kind]
        fields(atom, "matrix atom", "type", "matrix", *extra)
        size = len(closed.symmetric(atom["matrix"]))
        if kind == "matrixLowerBound":
            closed.rational(atom["lowerBound"])
        if kind == "notPositiveSemidefinite":
            require(isinstance(atom["witness"], list) and len(atom["witness"]) == size,
                    "wrong result witness dimension")
            for value in (*atom["witness"], atom["quadraticValue"]):
                result_scalar(value, bits)
    elif kind in ("uniqueGlobalMinimum", "linearProgramOptimal", "linearProgramUnbounded",
                  "linearProgramInfeasible"):
        has_point = kind in ("uniqueGlobalMinimum", "linearProgramOptimal")
        fields(atom, "optimization atom", "type", "problem", *(("point", "value") if has_point else ()))
        p = atom["problem"]
        if kind == "uniqueGlobalMinimum":
            fields(p, "quadratic problem", "constraints", "rhs", "hessian", "linear")
            n = len(closed.vector(p["linear"]))
            require(len(closed.symmetric(p["hessian"])) == n, "wrong Hessian dimension")
        else:
            fields(p, "linear program", "constraints", "rhs", "objective")
            n = len(closed.vector(p["objective"]))
        m = closed.length(p["constraints"])
        closed.matrix(p["constraints"], m, n)
        closed.vector(p["rhs"], m)
        if has_point:
            closed.vector(atom["point"], n)
            result_scalar(atom["value"], bits)
    elif kind == "linearSystemInconsistent":
        fields(atom, "linear system atom", "type", "system")
        p = fields(atom["system"], "linear system", "matrix", "variables", "rhs")
        n = natural(p["variables"], closed.MAX_DIMENSION, "variable count")
        m = closed.length(p["matrix"])
        closed.matrix(p["matrix"], m, n)
        closed.vector(p["rhs"], m)
    elif kind == "polynomialNonnegative":
        fields(atom, "polynomial atom", "type", "coefficients")
        coefficients = closed.vector(atom["coefficients"])
        require(len(coefficients) == 1 or coefficients[-1] != 0, "redundant polynomial leading zero")
    elif kind in ("stoppingCoverExists", "strictHighPathExists"):
        fields(atom, "tree atom", "type", "problem")
        check_tree(atom["problem"])
    else:
        raise ReplayError("unknown goal proposition")


FILTER_RULES = {"positiveRealFilterProblem", "positiveRealFilterOptimum", "positiveRealFilterBoundsV1"}


def check_policy(policy):
    document(policy, "conditional policy", POLICY_FORMAT, "allowedAssumptions", "allowedRules", "closedPolicy")
    unique(policy["allowedRules"], "conditional rule", RULES)
    allowed = unique(policy["allowedAssumptions"], "policy assumption")
    require(len(allowed) <= closed.MAX_STEPS, "too many policy assumptions")
    inner = policy["closedPolicy"]
    document(inner, "closed policy", PREFIX + "rust-proof-policy-v1", "allowedAssumptions", "allowedRules", "limits")
    require(inner["allowedAssumptions"] == [], "closed policy must allow no assumptions")
    unique(inner["allowedRules"], "closed rule", closed.PREMISES)
    require(FILTER_RULES.isdisjoint(inner["allowedRules"]), "filter rules require standalone closed replay")
    limits = fields(inner["limits"], "limits", *CEILINGS)
    for name, ceiling in CEILINGS.items():
        require(type(limits[name]) is int and 1 <= limits[name] <= ceiling, f"invalid {name}")
    # The independent closed replay has fixed shape and rational ceilings. A narrower
    # native arithmetic/shape profile must never be reported as a successful replay.
    for name in ("maxDimension", "maxInputDigits", "maxComponentBits", "maxWork"):
        require(limits[name] == CEILINGS[name], f"independent replay does not implement custom {name}")
    for atom in policy["allowedAssumptions"]:
        check_atom(atom, limits["maxComponentBits"])
    return inner, limits, allowed


def lower_bound(atom):
    require(atom["type"] == "matrixLowerBound", "premise must be a matrix lower bound")
    return closed.rational(atom["lowerBound"])


def replay(proof_raw, goal_raw, policy_raw):
    policy = decode(policy_raw, CEILINGS)
    inner_policy, limits, allowed = check_policy(policy)
    goal = decode(goal_raw, limits)
    document(goal, "conditional goal", GOAL_FORMAT, "antecedents", "consequent")
    antecedents = goal["antecedents"]
    require(unique(antecedents, "goal antecedent") <= allowed, "unauthorized goal antecedent")
    check_atom(goal["consequent"], limits["maxComponentBits"])
    proof = decode(proof_raw, limits)
    document(proof, "conditional proof", PROOF_FORMAT, "steps")
    steps = proof["steps"]
    require(isinstance(steps, list) and steps, "expected nonempty proof steps")
    total = len(steps)
    require(total <= limits["maxSteps"], "aggregate step limit exceeded")
    atoms, parents, hypotheses = [], [], {}
    retained = 0
    for position, step in enumerate(steps):
        require(isinstance(step, dict) and isinstance(step.get("rule"), str), "invalid proof step")
        rule = step["rule"]
        require(rule in policy["allowedRules"], "unknown or denied conditional rule")
        refs = []
        if rule == "assume":
            fields(step, "assume", "rule", "hypothesis")
            i = natural(step["hypothesis"], len(antecedents) - 1, "hypothesis index")
            atom = antecedents[i]
            hypotheses[position] = i
        elif rule == "closedReplay":
            fields(step, "closed replay", "rule", "proof")
            require(isinstance(step["proof"], str), "closed proof must contain exact canonical bytes")
            child = decode(step["proof"].encode("utf-8"), limits)
            nodes, _ = closed.proof_graph(child)
            total += len(nodes)
            require(total <= limits["maxSteps"], "aggregate step limit exceeded")
            require(all(node.rule in inner_policy["allowedRules"] for node in nodes.values()), "denied closed rule")
            atom = closed.replay(child, child["statement"])
        else:
            if rule == "addLowerBounds":
                fields(step, "addition", "rule", "left", "right")
                refs = [step["left"], step["right"]]
            else:
                extra = ("lowerBound",) if rule == "weakenLowerBound" else ()
                fields(step, "unary inference", "rule", "premise", *extra)
                refs = [step["premise"]]
            for i in refs:
                natural(i, position - 1, "backward premise")
            left = atoms[refs[0]]
            bound = lower_bound(left)
            if rule == "addLowerBounds":
                right = atoms[refs[1]]
                combined = bound + lower_bound(right)
                a, b = closed.symmetric(left["matrix"]), closed.symmetric(right["matrix"])
                require(len(a) == len(b), "matrix dimensions differ")
                matrix = [[str(x + y) for x, y in zip(row, other, strict=True)]
                          for row, other in zip(a, b, strict=True)]
                atom = {"type": "matrixLowerBound", "matrix": matrix, "lowerBound": str(combined)}
            elif rule == "weakenLowerBound":
                require(closed.rational(step["lowerBound"]) <= bound, "lower bound strengthened")
                atom = {**left, "lowerBound": step["lowerBound"]}
            else:
                require(bound > 0, "strict positive lower bound required")
                atom = {"type": "positiveDefinite", "matrix": left["matrix"]}
        check_atom(atom, limits["maxComponentBits"])
        retained += len(canonical(atom))
        require(retained <= limits["maxWireBytes"], "aggregate retained statement bytes exceeded")
        atoms.append(atom)
        parents.append(refs)

    pending = [len(steps) - 1]
    reachable = set()
    while pending:
        i = pending.pop()
        if i not in reachable:
            reachable.add(i)
            pending.extend(parents[i])
    require(len(reachable) == len(steps), "unreachable conditional step")
    require(canonical(atoms[-1]) == canonical(goal["consequent"]), "independent target mismatch")
    used = sorted({hypotheses[i] for i in reachable if i in hypotheses})
    return {
        "format": PREFIX + "conditional-python-replay-v1",
        "status": "conditional" if used else "established",
        "statement": atoms[-1],
        "usedAssumptions": [antecedents[i] for i in used],
        "usedAntecedentIndices": used,
        "proofSha256": hashlib.sha256(proof_raw).hexdigest(),
        "goalSha256": hashlib.sha256(goal_raw).hexdigest(),
        "policySha256": hashlib.sha256(policy_raw).hexdigest(),
    }


def compare_receipt(report, receipt):
    require(isinstance(receipt, dict) and receipt.get("format") == PREFIX + "conditional-receipt-v1",
            "expected native conditional receipt")
    for field in ("status", "statement", "usedAssumptions", "usedAntecedentIndices",
                  "proofSha256", "goalSha256", "policySha256"):
        require(field in receipt and canonical(report[field]) == canonical(receipt[field]),
                f"native receipt disagrees on {field}")


def read(path):
    with path.open("rb") as stream:
        return stream.read(closed.MAX_BYTES + 1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("proof", "goal", "policy"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--native-receipt", type=Path)
    args = parser.parse_args()
    try:
        report = replay(read(args.proof), read(args.goal), read(args.policy))
        if args.native_receipt:
            compare_receipt(report, decode(read(args.native_receipt), CEILINGS))
    except (OSError, ValueError) as error:
        parser.exit(1, f"conditional replay failed: {error}\n")
    sys.stdout.buffer.write(canonical(report))


if __name__ == "__main__":
    main()
