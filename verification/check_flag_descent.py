"""Finite two-rank additive flags, following ADDITIVE-FLAGS §4 and ACTIVE-CUBES §4.

    python3 -IB verification/check_flag_descent.py compile GOAL.json
    python3 -IB verification/check_flag_descent.py propose GOAL.json
    python3 -IB verification/check_flag_descent.py check GOAL.json EVIDENCE.json

Rebuild every signed face, including exterior rows, then replay an ordinary RE2
solve certificate. The optional proposal uses a separate exact solver. Nothing
here decides isomorphism of bundles, completeness of a dictionary or vanishing.
See docs/beilinson-soule-investigation.md for the model and its scope.
"""
import argparse
from collections import Counter
from fractions import Fraction
import importlib.util
import json
from math import lcm
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent


def _load(path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


linear = _load(HERE / "check_linear.py")
Rejected, exact_keys, index, require = linear.Rejected, linear.exact_keys, linear.index, linear.require

GOAL = "encabulator/flag-descent-goal-v1"
PREMISE = "flag-decompositions-and-orbit-labels-as-supplied"
MAX_BYTES = 16 << 20


def _label(name):
    require(type(name) is str and 0 < len(name) <= 128 and name.isprintable(), "invalid flag label")
    return name


def _terms(terms, size, limit):
    """Bound sizes before parsing rationals and control common-denominator growth."""
    require(type(terms) is list and len(terms) <= limit, "term limit")
    scale = 1
    for term in terms:
        require(type(term) is list and len(term) == size, "wrong term width")
        q = term[-1]
        require((type(q) is int and q.bit_length() <= 256) or
                (type(q) is str and len(q) <= 256), "coefficient size or type")
        value = linear.rational(q)
        require(value != 0, "explicit zero term")
        scale = lcm(scale, value.denominator)
        require(scale.bit_length() <= 4096, "common denominator limit")
        yield term, value


def line_sign(rank, omitted, step, offset=0):
    """Signed lower face in constant time. Inputs use zero-based cyclic positions."""
    if not (type(rank) is int and 4 <= rank <= 64 and
            type(omitted) is int and 0 <= omitted < rank and
            type(step) is int and 0 <= step < rank and
            type(offset) is int and 0 <= offset < rank - 1):
        raise Rejected("invalid rank, omission, step or offset")
    if (omitted - step) % rank > 1:
        return 0
    # The retained vertex types form a rotation of 0..rank-2. Only the
    # deletion across the wrap adds a place to the starting offset.
    rotation = offset + int(omitted == 0 and step == rank - 1)
    return -1 if (omitted + rotation * (rank - 2)) % 2 else 1


def _column(rank, module, faces):
    require(type(faces) is list and len(faces) == rank, "need one face per omission")
    col = Counter()
    for i, face in enumerate(faces):
        require(type(face) is list and face, "invalid face")
        if face[0] == "panel" and len(face) == 2:
            col["upper", module, i, _label(face[1])] += (-1) ** i
        elif face[0] == "split" and len(face) == 2:
            parts = face[1]
            require(type(parts) is list and 2 <= len(parts) <= rank and
                    all(type(p) is int and 1 <= p <= rank - 2 for p in parts)
                    and sum(parts) == rank, "invalid split or missing line data")
        elif face[0] == "line" and len(face) == 5:
            _, step, lower_module, offset, orbit = face
            sign = line_sign(rank, i, step, offset)
            _label(lower_module)
            if sign:
                col["lower", lower_module, _label(orbit)] += sign
            else:
                require(orbit is None, "degenerate projection has no chamber")
        else:
            raise Rejected("unknown face or wrong arity")
    return col


def compile_system(goal):
    """Build the stacked system Mx=(0,b), with the original order of columns."""
    exact_keys(goal, ("format", "rank", "columns", "target"), "flag goal")
    require(goal["format"] == GOAL, "unknown flag goal")
    r, columns = goal["rank"], goal["columns"]
    require(type(r) is int and 4 <= r <= 64, "rank outside 4..64")
    require(type(columns) is list and len(columns) <= 4096 and len(columns) * r <= 40000,
            "column or face limit")
    seen, entries, rows, target = set(), [], set(), {}
    for j, column in enumerate(columns):
        require(type(column) is list and len(column) == 3, "column needs module, id and faces")
        module, name, faces = column
        key = _label(module), _label(name)
        require(key not in seen, "duplicate chamber")
        seen.add(key)
        for row, value in _column(r, module, faces).items():
            rows.add(row)
            if value:
                entries.append((row, j, str(value)))
    for (module, orbit, _), q in _terms(goal["target"], 3, 4096):
        row = "lower", _label(module), _label(orbit)
        require(row not in target, "duplicate target row")
        rows.add(row)
        target[row] = str(q)
    labels = sorted(rows, key=lambda row: (row[0] == "lower", row))
    ids = {row: i for i, row in enumerate(labels)}
    matrix = dict(format=linear.MATRIX_FORMAT, rows=len(ids), columns=len(columns),
                  entries=sorted([ids[row], j, v] for row, j, v in entries))
    return dict(labels=[list(row) for row in labels], matrix=matrix,
                rhs=[target.get(row, "0") for row in labels], goal_sha256=linear.sha256(goal))


def check(goal, evidence):
    """Verify a finite filling or a dual separator without any search."""
    system = compile_system(goal)
    exact_keys(evidence, ("goal_sha256", "solve"), "flag evidence")
    require(evidence["goal_sha256"] == system["goal_sha256"], "flag goal mismatch")
    cert = exact_keys(evidence["solve"], ("format", "kind", "matrix_sha256", "rhs_sha256",
                                         "certificate"), "solve")
    require(cert["kind"] == "solve", "expected solve certificate")
    body = exact_keys(cert["certificate"], ("solution", "witness"), "solve body")
    matrix = system["matrix"]
    for key, bound in (("solution", matrix["columns"]), ("witness", matrix["rows"])):
        if body[key] is not None:
            for (i, _), _value in _terms(body[key], 2, bound):
                index(i, bound)
    result = linear.check(cert, matrix=matrix, rhs=system["rhs"])
    filled = result["verdict"] == "solution"
    upper = sum(row[0] == "upper" for row in system["labels"])
    return dict(status="filled" if filled else "separated", rank=goal["rank"],
                columns=matrix["columns"], upper_rows=upper, lower_rows=matrix["rows"] - upper,
                support=len(body["solution" if filled else "witness"]), conditional_on=[PREMISE])


class ProposalLimit(Rejected):
    """The flag system is valid but exceeds the optional dense solver's limits."""


def try_propose(goal):
    try:
        return propose(goal)
    except ProposalLimit:
        return None


def propose(goal):
    """Small dense proposal using the existing conflict solver. Replay stays sparse."""
    system = compile_system(goal)
    matrix = linear.Matrix(system["matrix"])
    if matrix.columns > 256 or matrix.rows > 1024:
        raise ProposalLimit("proposal size limit")
    solver = _load(HERE.parent / "companions" / "discovery" / "linear_conflict.py")

    a = [[Fraction(0)] * matrix.columns for _ in range(matrix.rows)]
    for i, j, q in matrix.entries:
        a[i][j] = q
    b = [Fraction(q) for q in system["rhs"]]
    try:
        x, y = solver.solve(a, b, range(matrix.rows), solver.Budget(10_000_000), "flag descent")
    except solver.WorkLimit as error:
        raise ProposalLimit(str(error)) from None
    body = dict(solution=None if x is None else linear.sparse_text(x),
                witness=None if y is None else [[i, str(v)] for i, v in sorted(y.items()) if v])
    cert = dict(format=linear.CERTIFICATE_FORMAT, kind="solve", certificate=body,
                matrix_sha256=matrix.digest(), rhs_sha256=linear.sha256(linear.sparse_text(b)))
    evidence = dict(goal_sha256=system["goal_sha256"], solve=cert)
    check(goal, evidence)
    return evidence


def _read(path):
    def pairs(items):
        result = dict(items)
        require(len(result) == len(items), "duplicate JSON key")
        return result

    with open(path, "rb") as stream:
        raw = stream.read(MAX_BYTES + 1)
    require(len(raw) <= MAX_BYTES, "input size limit")
    return json.loads(raw, object_pairs_hook=pairs)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("compile", "propose", "check"))
    parser.add_argument("goal")
    parser.add_argument("evidence", nargs="?")
    args = parser.parse_args()
    if (args.action == "check") != bool(args.evidence):
        parser.error("only check takes an evidence file")
    try:
        doc = _read(args.goal)
        if args.action == "check":
            output = check(doc, _read(args.evidence))
        else:
            output = (compile_system if args.action == "compile" else propose)(doc)
        print(json.dumps(output, sort_keys=True))
    except ProposalLimit as error:
        print(json.dumps(dict(status="open", reason=str(error))))
        sys.exit(1)
    except (OSError, ValueError, RecursionError) as error:
        sys.exit(f"rejected: {error}")
