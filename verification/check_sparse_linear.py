#!/usr/bin/env python3
"""Replay an opt-in sparse linear proof against a separately retained goal and policy."""

import argparse
import hashlib
import json
import sys
from fractions import Fraction
from pathlib import Path

if __package__:
    from . import check_proof_v1 as dense
else:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import check_proof_v1 as dense

PROOF = "encabulator/sparse-linear-proof-v1"
GOAL = "encabulator/sparse-linear-goal-v1"
POLICY = "encabulator/sparse-linear-policy-v1"
RECEIPT = "encabulator/sparse-linear-receipt-v1"
SYSTEM = "linearSystemInconsistent"
INFEASIBLE = "linearProgramInfeasible"
OPTIMAL = "linearProgramOptimal"
UNBOUNDED = "linearProgramUnbounded"
TYPES = [INFEASIBLE, OPTIMAL, UNBOUNDED, SYSTEM]
DEFAULT_POLICY = {"format": POLICY, "allowedTypes": TYPES}
MAX_NNZ = 10000
LIMITS = dense.LINEAR_LIMITS
require, fields, canonical = dense.require, dense.fields, dense.canonical


def _wire(raw, phase):
    require(type(raw) is bytes and len(raw) <= dense.MAX_BYTES, "expected bounded bytes")
    try:
        tree = json.loads(raw.decode("utf-8"), object_pairs_hook=dense.unique_object,
                          parse_int=dense.integer_json, parse_float=dense.numeric_json,
                          parse_constant=dense.numeric_json)
        dense.linear_envelope(tree, LIMITS, phase)
        require(canonical(tree) == raw, "expected canonical JSON")
    except (UnicodeError, RecursionError, json.JSONDecodeError) as error:
        raise dense.ReplayError("invalid wire JSON") from error
    return tree


def _bounded(a, b):
    # Apply the same pre-reduction component bound as the native arithmetic.
    require(max(a.bit_length(), b.bit_length()) <= LIMITS["maxComponentBits"], "component limit")
    return Fraction(a, b)


class _Work:
    def __init__(self):
        self.used = 0

    def charge(self, n=1):
        self.used += n
        require(self.used <= LIMITS["maxWork"], "work limit")

    def vector(self, raw, size):
        self.charge(size)
        return dense.vector(raw, size)

    def add_product(self, value, a, b):
        self.charge(2)
        term = _bounded(a.numerator * b.numerator, a.denominator * b.denominator)
        return _bounded(value.numerator * term.denominator + term.numerator * value.denominator,
                        value.denominator * term.denominator)

    def dot(self, a, b):
        value = Fraction(0)
        for x, y in zip(a, b, strict=True):
            value = self.add_product(value, x, y)
        return value


def _dimension(x):
    require(type(x) is int and 0 <= x <= dense.MAX_LINEAR_DIMENSION, "bad dimension")
    return x


def _verify(s, w, meter):
    kind = s["type"]
    if kind == SYSTEM:
        fields(s, "conclusion", "type", "system")
        problem = fields(s["system"], "system", "variables", "matrix", "rhs")
        columns = _dimension(problem["variables"])
        matrix = problem["matrix"]
    else:
        extra = ["point", "value"] if kind == OPTIMAL else []
        fields(s, "conclusion", "type", "problem", *extra)
        problem = fields(s["problem"], "LP", "objective", "constraints", "rhs")
        matrix = problem["constraints"]
        require(type(problem["objective"]) is list and problem["objective"], "missing cost")
        columns = _dimension(len(problem["objective"]))
        cost = meter.vector(problem["objective"], columns)
    fields(matrix, "matrix", "rows", "columns", "entries")
    m, n = _dimension(matrix["rows"]), _dimension(matrix["columns"])
    require(n == columns, "column mismatch")
    entries = matrix["entries"]
    require(type(entries) is list and len(entries) <= MAX_NNZ, "entry limit")
    rhs = meter.vector(problem["rhs"], m)

    left = point = ray = None
    if kind == SYSTEM:
        fields(w, "contradiction", "left")
        left = meter.vector(w["left"], m)
    elif kind == INFEASIBLE:
        fields(w, "Farkas", "kind", "dual")
        require(w["kind"] == "infeasible", "wrong witness")
        left = meter.vector(w["dual"], m)
    else:
        fields(w, "LP", "kind", "primal", "dual" if kind == OPTIMAL else "ray")
        point = meter.vector(w["primal"], n)
        require(all(x >= 0 for x in point), "negative point")
        if kind == OPTIMAL:
            require(w["kind"] == "optimal" and w["primal"] == s["point"], "wrong point")
            left = meter.vector(w["dual"], m)
            meter.charge()
            require(dense.rational(s["value"]) == meter.dot(point, cost), "wrong value")
        else:
            require(w["kind"] == "unbounded", "wrong witness")
            ray = meter.vector(w["ray"], n)
            require(all(x >= 0 for x in ray) and meter.dot(ray, cost) < 0, "bad ray")

    # Stream all required products together. Empty and trailing rows survive.
    meter.charge(m + n)
    transpose = [Fraction(0)] * n
    applied = [Fraction(0)] * m
    direction = [Fraction(0)] * m
    last = (-1, -1)
    for row in entries:
        meter.charge(2)  # visit and scalar parse
        require(type(row) is list and len(row) == 3, "invalid triplet")
        i, j, q = row
        require(type(i) is int and type(j) is int and 0 <= i < m and 0 <= j < n
                and last < (i, j), "unordered, repeated or out-of-range entry")
        last = i, j
        value = dense.rational(q)
        require(value != 0, "explicit zero")
        if left is not None:
            transpose[j] = meter.add_product(transpose[j], value, left[i])
        if point is not None:
            applied[i] = meter.add_product(applied[i], value, point[j])
        if ray is not None:
            direction[i] = meter.add_product(direction[i], value, ray[j])

    if point is not None:
        require(applied == rhs, "infeasible point")
    if kind == SYSTEM:
        require(not any(transpose) and meter.dot(left, rhs) != 0, "no contradiction")
    elif kind == INFEASIBLE:
        require(min(transpose) >= 0 and meter.dot(left, rhs) < 0, "invalid Farkas multiplier")
    elif kind == UNBOUNDED:
        require(not any(direction), "direction outside kernel")
    else:
        for i, t in enumerate(transpose):
            meter.charge()
            slack = _bounded(cost[i].numerator * t.denominator - t.numerator * cost[i].denominator,
                             cost[i].denominator * t.denominator)
            require(slack >= 0 and (not slack or not point[i]), "bad dual or complementarity")
    return problem


def verify(proof, goal, policy):
    """Bytes only. The caller must supply both the goal and its rule allowlist."""
    p = fields(_wire(policy, "policy"), "policy", "format", "allowedTypes")
    allowed = p["allowedTypes"]
    require(p["format"] == POLICY and type(allowed) is list
            and all(k in TYPES for k in allowed) and allowed == sorted(set(allowed)), "invalid policy")
    expected = fields(_wire(goal, "goal"), "goal", "format", "statement")
    doc = fields(_wire(proof, "proof"), "proof", "format", "statement", "witness")
    require(doc["format"] == PROOF and expected["format"] == GOAL, "wrong format")
    s = doc["statement"]
    require(type(s) is dict and s.get("type") in allowed, "unauthorized claim")
    meter = _Work()
    problem = _verify(s, doc["witness"], meter)
    # Byte comparison also distinguishes true from 1.
    require(canonical(s) == canonical(expected["statement"]), "independent goal mismatch")
    digests = {k + "Sha256": hashlib.sha256(data).hexdigest() for k, data in
               [("proof", proof), ("goal", goal), ("policy", policy), ("problem", canonical(problem))]}
    return {"format": RECEIPT, "status": "established", "work": meter.used, **digests}


def _sparsify(statement):
    key, name = ("system", "matrix") if statement["type"] == SYSTEM else ("problem", "constraints")
    p = statement[key]
    n = p["variables"] if key == "system" else len(p["objective"])
    rows = p[name]
    entries = [[i, j, q] for i, row in enumerate(rows) for j, q in enumerate(row) if q != "0"]
    return {**statement, key: {**p, name: {"rows": len(rows), "columns": n, "entries": entries}}}


def from_dense(proof, goal, policy):
    """Accept only a replayed proof-v1 with its independent retained dense target."""
    packet = _wire(proof, "proof")
    target = _wire(goal, "goal")
    dense.replay(packet, target, linear_policy={
        "format": dense.LINEAR_POLICY, "allowedAssumptions": [],
        "allowedRules": list(dense.LINEAR_RULES), "limits": LIMITS})
    _, root = dense.proof_graph(packet)
    candidate = canonical({"format": PROOF, "statement": _sparsify(packet["statement"]), "witness": root.witness})
    expected = canonical({"format": GOAL, "statement": _sparsify(target)})
    verify(candidate, expected, policy)
    return candidate, expected


def _read(path):
    with path.open("rb") as f:
        return f.read(dense.MAX_BYTES + 1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("proof", type=Path)
    parser.add_argument("goal", type=Path)
    parser.add_argument("policy", type=Path)
    parser.add_argument("--from-dense", type=Path, metavar="NEW_DIR")
    args = parser.parse_args()
    try:
        proof, goal, policy = map(_read, (args.proof, args.goal, args.policy))
        if args.from_dense:
            proof, goal = from_dense(proof, goal, policy)
            # Publish only a complete, reopened and verified packet.
            root = Path(__file__).resolve().parents[1]
            sys.path.insert(0, str(root / "companions/mcp/src"))
            from encabulator_mcp.linear_export import Bundle
            with Bundle(args.from_dense, args) as tx:
                tx.write("proof.json", proof)
                tx.write("goal.json", goal)
                tx.write("policy.json", policy)
                verify(*(tx.read(f + ".json") for f in ("proof", "goal", "policy")))
                tx.publish()
        sys.stdout.buffer.write(canonical(verify(proof, goal, policy)))
    except (ValueError, KeyError, TypeError, OSError, RuntimeError) as error:
        parser.exit(1, f"sparse replay failed: {error}\n")


if __name__ == "__main__":
    main()
