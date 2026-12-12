#!/usr/bin/env python3
"""Replay certificates for the exact discovery companion against caller-owned inputs.

This module uses an independent standard-library arithmetic path. It has no
discovery-engine imports and does not consult the engine's claims about its search.
"""

import argparse
from fractions import Fraction
import hashlib
import json
import re
import sys
from time import perf_counter_ns


MAX_PROBLEM_BYTES = 256 * 1024
MAX_EVIDENCE_BYTES = 1024 * 1024
MAX_DIMENSION = 24
MAX_OPERATORS = 6
MAX_WORD = 128
PROBLEM_DIGITS = 256
EVIDENCE_DIGITS = 4096
MAX_BITS = 16384
RATIONAL = re.compile(r"(?:0|-?[1-9][0-9]*)(?:/[1-9][0-9]*)?", re.ASCII)


class VerificationError(ValueError):
    """Malformed inputs or a failed mathematical check."""


class VerificationCapacity(VerificationError):
    """The check is unfinished because a configured bound was reached."""


def require(condition, reason):
    if not condition:
        raise VerificationError(reason)


def fields(obj, *expected):
    require(type(obj) is dict and obj.keys() == set(expected),
            "unexpected object fields")


def index(value, lower, upper, label):
    require(type(value) is int and lower <= value < upper,
            f"{label} is outside the permitted range")
    return value


def items(value, count, label):
    require(type(value) is list and len(value) == count,
            f"{label} has incorrect length or type")
    return value


def length_at_most(value, count, label):
    require(type(value) is list and len(value) <= count,
            f"{label} has incorrect length or type")
    return len(value)


def rational(value, digit_cap, meter=None):
    require(type(value) is str and RATIONAL.fullmatch(value),
            "expected a canonical rational string")
    if any(len(part.lstrip("-")) > digit_cap for part in value.split("/")):
        raise VerificationCapacity("rational input exceeds the digit cap")
    result = Fraction(value)
    require(str(result) == value, "noncanonical fraction")
    return meter.observe(result) if meter is not None else result


def vector(value, n, digits, meter=None):
    return [rational(entry, digits, meter) for entry in items(value, n, "vector")]


def matrix(value, rows, columns, digits, meter=None):
    return [vector(row, columns, digits, meter) for row in items(value, rows, "matrix")]


def bounded(value):
    if value.numerator.bit_length() > MAX_BITS or value.denominator.bit_length() > MAX_BITS:
        raise VerificationCapacity("checked arithmetic exceeds the bit cap")
    return value


def dot(left, right, meter=None):
    # Keep integral terms as exact integers. Each product and partial sum is
    # still checked in order, and metered replay still charges zero terms.
    result = 0
    for x, y in zip(left, right, strict=True):
        if x.denominator == y.denominator == 1:
            x, y = x.numerator, y.numerator
        if meter is None:
            if x and y:
                result = bounded(result + bounded(x * y))
        else:
            result = meter.add(result, meter.mul(x, y))
    return Fraction(result) if type(result) is int else result


def right_action(row, operator, meter=None):
    return [dot(row, column, meter) for column in zip(*operator, strict=True)]


def row_combination(weights, rows, width, meter=None):
    if not rows:
        return [Fraction(0)] * width
    return [dot(weights, column, meter) for column in zip(*rows, strict=True)]


def independent_rows(rows, meter=None):
    """Check full row rank by forward elimination on a private copy."""
    if not rows:
        return True
    active = [row[:] for row in rows]
    pivot_row = 0
    for column in range(len(active[0])):
        pivot = next((i for i in range(pivot_row, len(active))
                      if active[i][column]), None)
        if pivot is None:
            continue
        active[pivot_row], active[pivot] = active[pivot], active[pivot_row]
        top = active[pivot_row]
        for i in range(pivot_row + 1, len(active)):
            row = active[i]
            if not row[column]:
                continue
            scale = (bounded(row[column] / top[column]) if meter is None
                     else meter.div(row[column], top[column]))
            row[column] = Fraction(0)
            for j in range(column + 1, len(top)):
                if meter is None:
                    row[j] = bounded(row[j] - bounded(scale * top[j]))
                else:
                    row[j] = meter.sub(row[j], meter.mul(scale, top[j]))
        pivot_row += 1
        if pivot_row == len(active):
            return True
    return False


def problem_digest(problem):
    canonical = json.dumps(problem, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(canonical.encode("ascii")).hexdigest()


def parse_problem(problem, meter=None):
    require(type(problem) is dict, "problem must be an object")
    kind = problem.get("kind")
    if kind == "observable":
        fields(problem, "kind", "dimension", "operators", "rows", "rhs", "target", "word")
    elif kind == "quotient":
        fields(problem, "kind", "dimension", "operators", "outputs")
    else:
        raise VerificationError("unknown problem kind")
    n = index(problem["dimension"], 1, MAX_DIMENSION + 1, "dimension")
    operator_count = length_at_most(problem["operators"], MAX_OPERATORS, "operators")
    operators = [matrix(op, n, n, PROBLEM_DIGITS, meter) for op in problem["operators"]]
    if kind == "quotient":
        output_count = length_at_most(problem["outputs"], MAX_DIMENSION, "outputs")
        return kind, n, operators, matrix(problem["outputs"], output_count, n, PROBLEM_DIGITS, meter)
    row_count = length_at_most(problem["rows"], MAX_DIMENSION, "observation rows")
    rows = matrix(problem["rows"], row_count, n, PROBLEM_DIGITS, meter)
    rhs = vector(problem["rhs"], row_count, PROBLEM_DIGITS, meter)
    target = vector(problem["target"], n, PROBLEM_DIGITS, meter)
    length_at_most(problem["word"], MAX_WORD, "operator word")
    word = [index(i, 0, operator_count, "word index") for i in problem["word"]]
    return kind, n, operators, rows, rhs, target, word


def verify_observable(parsed, cert, meter=None):
    _, n, operators, rows, rhs, target, word = parsed
    kind = cert.get("kind")
    if kind == "inconsistent":
        fields(cert, "kind", "left")
        left = vector(cert["left"], len(rows), EVIDENCE_DIGITS, meter)
        require(not any(row_combination(left, rows, n, meter)), "left vector does not annihilate A")
        require(dot(left, rhs, meter) != 0, "left vector does not contradict b")
        return kind
    if kind == "forced":
        fields(cert, "kind", "point", "lambda", "value")
    elif kind == "ambiguous":
        fields(cert, "kind", "point", "direction")
    else:
        raise VerificationError("unknown observable certificate kind")
    point = vector(cert["point"], n, EVIDENCE_DIGITS, meter)
    require([dot(row, point, meter) for row in rows] == rhs, "point does not satisfy original observations")
    for i in word:
        target = right_action(target, operators[i], meter)
    if kind == "forced":
        left = vector(cert["lambda"], len(rows), EVIDENCE_DIGITS, meter)
        value = rational(cert["value"], EVIDENCE_DIGITS, meter)
        require(row_combination(left, rows, n, meter) == target,
                "estimator does not reproduce the effective target")
        require(dot(left, rhs, meter) == value, "incorrect certified value")
    else:
        direction = vector(cert["direction"], n, EVIDENCE_DIGITS, meter)
        require(not any(dot(row, direction, meter) for row in rows),
                "direction changes an observation")
        require(dot(target, direction, meter) != 0, "direction leaves the effective target fixed")
    return kind


def verify_quotient(parsed, cert, meter=None):
    _, n, operators, outputs = parsed
    fields(cert, "kind", "basis", "actions", "output_map", "origins")
    require(cert["kind"] == "quotient", "wrong certificate kind for quotient problem")
    d = length_at_most(cert["basis"], n, "basis")
    basis = matrix(cert["basis"], d, n, EVIDENCE_DIGITS, meter)
    origins = items(cert["origins"], d, "origins")
    output_map = matrix(cert["output_map"], len(outputs), d, EVIDENCE_DIGITS, meter)
    actions = [matrix(op, d, d, EVIDENCE_DIGITS, meter)
               for op in items(cert["actions"], len(operators), "actions")]
    require(independent_rows(basis, meter), "basis rows are dependent")
    for j, origin in enumerate(origins):
        require(type(origin) is list and origin, "origin must be a nonempty array")
        if origin[0] == "output":
            _, k = items(origin, 2, "output origin")
            reconstructed = outputs[index(k, 0, len(outputs), "origin output")]
        elif origin[0] == "step":
            _, row, op = items(origin, 3, "step origin")
            row = index(row, 0, j, "parent row")
            op = index(op, 0, len(operators), "origin operator")
            reconstructed = right_action(basis[row], operators[op], meter)
        else:
            raise VerificationError("unknown origin kind")
        require(basis[j] == reconstructed, "basis row does not match its origin")
    for row, weights in zip(outputs, output_map, strict=True):
        require(row_combination(weights, basis, n, meter) == row,
                "output map loses an original output")
    for operator, action in zip(operators, actions, strict=True):
        for row, weights in zip(basis, action, strict=True):
            require(right_action(row, operator, meter) == row_combination(weights, basis, n, meter),
                    "reduced action fails the intertwining identity")
    return "quotient"


def verify(problem, evidence):
    start = perf_counter_ns()
    parsed = parse_problem(problem)
    fields(evidence, "problem_sha256", "certificate")
    digest = problem_digest(problem)
    require(evidence["problem_sha256"] == digest, "evidence belongs to a different original problem")
    cert = evidence["certificate"]
    require(type(cert) is dict, "certificate must be an object")
    if parsed[0] == "observable":
        kind = verify_observable(parsed, cert)
    else:
        kind = verify_quotient(parsed, cert)
    return {"status": "accepted", "kind": kind, "problem_sha256": digest,
            "verify_wall_ns": perf_counter_ns() - start}


def read_json(path, byte_cap):
    def unique_keys(pairs):
        result = {}
        for key, value in pairs:
            require(key not in result, "duplicate JSON object key")
            result[key] = value
        return result

    def no_number(_):
        raise VerificationError("rational values must be strings")

    def small_index(token):
        require(len(token) <= 9, "JSON integer is too large for a dimension or an index")
        return int(token)

    with open(path, "rb") as stream:
        data = stream.read(byte_cap + 1)
    if len(data) > byte_cap:
        raise VerificationCapacity("JSON exceeds the byte cap")
    try:
        return json.loads(data.decode("utf-8"), object_pairs_hook=unique_keys,
                          parse_float=no_number, parse_constant=no_number,
                          parse_int=small_index)
    except (UnicodeError, json.JSONDecodeError, RecursionError) as error:
        raise VerificationError("invalid bounded UTF-8 JSON") from error


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("problem", help="original problem JSON")
    parser.add_argument("evidence", help="candidate evidence JSON")
    args = parser.parse_args(argv)
    try:
        problem = read_json(args.problem, MAX_PROBLEM_BYTES)
        evidence = read_json(args.evidence, MAX_EVIDENCE_BYTES)
        result = verify(problem, evidence)
    except (VerificationError, OSError) as error:
        category = "capacity" if isinstance(error, VerificationCapacity) else "malformed/invalid"
        print(json.dumps({"status": "rejected", "category": category, "reason": str(error)}))
        return 2
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
