"""Discover a target-preserving exact rational quotient or an observation witness."""
from argparse import ArgumentParser
from dataclasses import dataclass
from fractions import Fraction
from hashlib import sha256
from pathlib import Path
from time import perf_counter_ns
import json
import re
import subprocess
import sys

MAX_BYTES = 262144
MAX_CERTIFICATE_BYTES = 1048576
CERTIFICATE_DECIMAL_LIMIT = 10 ** 4096
RATIONAL = re.compile(r"(?:0|-?[1-9][0-9]{0,255})(?:/[1-9][0-9]{0,255})?\Z")
ZERO = Fraction(0)
ONE = Fraction(1)


class InvalidProblem(ValueError):
    """The input fails a published domain or shape requirement."""


class LimitReached(ArithmeticError):
    """A search stopped before producing evidence."""


def require(condition, reason):
    if not condition:
        raise InvalidProblem(reason)


def parse_vector(values, size):
    require(type(values) is list and len(values) == size, "wrong vector length")
    result = []
    for value in values:
        require(type(value) is str and RATIONAL.fullmatch(value), "expected a rational string")
        number = Fraction(value)
        require(str(number) == value, "rational is not in reduced canonical form")
        result.append(number)
    return result


def read_problem(path):
    def keyed(pairs):
        result = dict(pairs)
        require(len(result) == len(pairs), "duplicate JSON key")
        return result

    def index(token):
        require(len(token) <= 9, "oversize JSON integer")
        return int(token)

    def wrong_numeric(token):
        raise InvalidProblem("use strings for exact rational values")

    with path.open("rb") as stream:
        data = stream.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise LimitReached("input bytes")
    raw = json.loads(data.decode("utf8"), object_pairs_hook=keyed,
                     parse_int=index, parse_constant=wrong_numeric, parse_float=wrong_numeric)
    require(type(raw) is dict, "problem must be an object")
    expected = {"kind", "dimension", "operators"}
    if raw.get("kind") == "quotient":
        expected |= {"outputs"}
    elif raw.get("kind") == "observable":
        expected |= {"rows", "rhs", "target", "word"}
    else:
        raise InvalidProblem("unsupported problem kind")
    require(raw.keys() == expected, "fields do not match problem kind")
    n = raw["dimension"]
    require(type(n) is int and 1 <= n <= 24, "dimension must be in [1,24]")

    def matrix(rows, maximum, exact=False):
        require(type(rows) is list and len(rows) <= maximum, "wrong matrix height")
        require(not exact or len(rows) == maximum, "operator is not square")
        return [parse_vector(row, n) for row in rows]

    require(type(raw["operators"]) is list and len(raw["operators"]) <= 6, "too many operators")
    data = {"dimension": n, "operators": [matrix(a, n, exact=True) for a in raw["operators"]]}
    if raw["kind"] == "quotient":
        data["outputs"] = matrix(raw["outputs"], 24)
    else:
        rows = matrix(raw["rows"], 24)
        word = raw["word"]
        require(type(word) is list and len(word) <= 128 and
                all(type(i) is int and 0 <= i < len(data["operators"]) for i in word),
                "word must contain up to 128 valid operator indices")
        data.update(rows=rows, rhs=parse_vector(raw["rhs"], len(rows)), word=word,
                    target=parse_vector(raw["target"], n))
    return raw, data


@dataclass
class Work:
    max_work: int
    max_bits: int
    operations: int = 0
    peak_bits: int = 0

    def measure(self, value):
        width = max(abs(value.numerator).bit_length(), value.denominator.bit_length())
        self.peak_bits = max(self.peak_bits, width)
        if width > self.max_bits:
            raise LimitReached("normalized rational width")
        return value

    def apply(self, operation, left, right):
        if self.operations >= self.max_work:
            raise LimitReached("rational operation budget")
        self.operations += 1
        if operation == "mul":
            result = left * right
        elif operation == "add":
            result = left + right
        elif operation == "sub":
            result = left - right
        else:
            result = left / right
        return self.measure(result)

    def scaled_subtract(self, vector, scalar, other):
        return [self.apply("sub", a, self.apply("mul", scalar, b))
                for a, b in zip(vector, other, strict=True)]

    def dot(self, left, right):
        result = ZERO
        for a, b in zip(left, right, strict=True):
            if a and b:
                result = self.apply("add", result, self.apply("mul", a, b))
        return result

    def action(self, row, matrix, width):
        # Column-wise exact multiplication, with explicit zero-row shape.
        return [self.dot(row, [v[j] for v in matrix]) for j in range(width)]


class Span:
    """Incremental echelon vectors and their coordinates in accepted raw rows."""

    def __init__(self, width, arithmetic):
        self.width = width
        self.arithmetic = arithmetic
        self.basis = []
        self.echelon = []

    def reduce(self, row):
        residual = list(row)
        coefficients = [ZERO] * len(self.basis)
        for pivot, direction, coordinates in self.echelon:
            scale = residual[pivot]
            if not scale:
                continue
            residual = self.arithmetic.scaled_subtract(residual, scale, direction)
            for i, value in enumerate(coordinates):
                if value:
                    delta = self.arithmetic.apply("mul", scale, value)
                    coefficients[i] = self.arithmetic.apply("add", coefficients[i], delta)
        return residual, coefficients

    def insert(self, row):
        independent, _ = self.insert_with_coordinates(row)
        return independent

    def insert_with_coordinates(self, row):
        residual, coefficients = self.reduce(row)
        pivot = next((i for i, value in enumerate(residual) if value), None)
        if pivot is None:
            return False, coefficients
        divisor = residual[pivot]
        direction = [self.arithmetic.apply("div", value, divisor) for value in residual]
        coordinates = [self.arithmetic.apply("div", -value, divisor) for value in coefficients]
        coordinates.append(self.arithmetic.apply("div", ONE, divisor))
        self.echelon.append((pivot, direction, coordinates))
        self.basis.append(list(row))
        return True, [ZERO] * (len(self.basis) - 1) + [ONE]


def native_coordinates(span, rows, executable, trace):
    """Solve against the pivot columns. Replay checks all original coordinates."""
    rank = len(span.basis)
    if not rank or not rows:
        return None
    columns = [p for p, _, _ in span.echelon]
    minor = [row[p] for p in columns for row in span.basis]
    before = perf_counter_ns()
    try:
        bound = 1 << 127
        right_sides = [[row[p] for p in columns] for row in rows]
        for values in [minor, *right_sides]:
            if any(not (-bound <= q.numerator < bound and q.denominator < bound) for q in values):
                raise ValueError("native input exceeds signed 128-bit capacity")
        prefix = " ".join(map(str, [rank, rank, *minor]))
        # Keep each line within the native 50,000-byte frame cap. A single
        # right-hand side retains the original protocol.
        frames = []
        batch = []
        frame_size = len(prefix) + len("batch 168 ") + 1
        length = frame_size
        for row in right_sides:
            encoded = " " + " ".join(map(str, row))
            if batch and length + len(encoded) > 50_000:
                frames.append(batch)
                batch = []
                length = frame_size
            batch.append(encoded)
            length += len(encoded)
        frames.append(batch)
        payload = "".join((f"batch {len(rows)} " if len(rows) > 1 else "")
                          + prefix + "".join(rows) + "\n" for rows in frames)
        run = subprocess.run([executable], input=payload, text=True, capture_output=True,
                             timeout=5, check=True)
        responses = run.stdout.splitlines()
        if len(responses) != len(rows):
            raise ValueError("invalid native response count")
        results = []
        for reply in responses:
            status, *tokens = reply.split()
            if status != "consistent":
                raise ValueError(reply[:160])
            if len(tokens) != rank or any(len(token) > 85 for token in tokens):
                raise ValueError("invalid native coordinates")
            results.append([span.arithmetic.measure(Fraction(token)) for token in tokens])
        trace.append({"step": "native_coordinate_solve", "status": "constructed",
                      "dimension": rank, "systems": len(rows), "matrix_frames": len(frames),
                      "wall_ns": perf_counter_ns() - before})
        return results
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        trace.append({"step": "native_coordinate_solve", "status": "refused",
                      "reason": str(error)[:160], "wall_ns": perf_counter_ns() - before})
        return None


def quotient(outputs, operators, n, work, trace, native=None):
    start = perf_counter_ns()
    work_start = work.operations
    span = Span(n, work)
    origins = []
    output_coordinates = []
    for j, row in enumerate(outputs):
        independent, coordinates = span.insert_with_coordinates(row)
        output_coordinates.append(coordinates)
        if independent:
            origins.append(["output", j])
    attempted = len(outputs)
    image_coordinates = [[] for _ in operators]
    images = [[] for _ in operators] if native else None
    cursor = 0
    while cursor < len(span.basis):
        row = span.basis[cursor]
        for j, a in enumerate(operators):
            candidate = work.action(row, a, n)
            if images is not None:
                images[j].append(candidate)
            attempted += 1
            independent, coordinates = span.insert_with_coordinates(candidate)
            image_coordinates[j].append(coordinates)
            if independent:
                origins.append(["step", cursor, j])
        cursor += 1
    trace.append({"step": "close_output_span", "relation": "minimal linear quotient",
                  "dimension": len(span.basis), "ambient": n, "tested_rows": attempted,
                  "dependent_rows": attempted - len(span.basis),
                  "operations": work.operations - work_start,
                  "wall_ns": perf_counter_ns() - start})
    start = perf_counter_ns()
    work_start = work.operations
    rank = len(span.basis)
    coordinates = None
    if images is not None:
        all_rows = [row for group in images for row in group] + outputs
        coordinates = native_coordinates(span, all_rows, native, trace)
    if coordinates is None:
        rows = [row for group in image_coordinates for row in group] + output_coordinates
        coordinates = [row + [ZERO] * (rank - len(row)) for row in rows]
    actions = [coordinates[i * rank:(i + 1) * rank] for i in range(len(operators))]
    certificate = {"kind": "quotient", "basis": span.basis, "origins": origins,
                   "actions": actions, "output_map": coordinates[len(operators) * rank:]}
    trace.append({"step": "assemble_intertwining", "operations": work.operations - work_start,
                  "wall_ns": perf_counter_ns() - start})
    return certificate


def lift_word(q, word, n, work, trace):
    before = perf_counter_ns()
    rank = len(q["basis"])
    coordinates = q["output_map"][0]
    for i in word:
        coordinates = work.action(coordinates, q["actions"][i], rank)
    lifted = work.action(coordinates, q["basis"], n)
    trace.append({"step": "lift_word_target", "length": len(word), "coordinates": rank,
                  "wall_ns": perf_counter_ns() - before})
    return lifted


def effective_target(data, route, work, trace, native=None, reused=None):
    operators = data["operators"]
    h = data["target"]
    word = data["word"]
    n = data["dimension"]
    if reused is not None:
        return lift_word(reused, word, n, work, trace), reused
    # A size-based heuristic only. Cost of rejected construction is charged.
    if word and (route == "quotient" or (route == "auto" and len(word) > len(operators) * n)):
        try:
            q = quotient([h], operators, n, work, trace, native)
            r = len(q["basis"])
            if route == "quotient" or r < n:
                return lift_word(q, word, n, work, trace), q
            trace.append({"step": "reject_full_dimension_quotient", "dimension": r})
        except LimitReached as error:
            if route != "auto" or work.operations >= work.max_work:
                raise
            trace.append({"step": "abandon_quotient", "reason": str(error)})
    start = perf_counter_ns()
    for i in word:
        h = work.action(h, operators[i], n)
    trace.append({"step": "evaluate_original_word", "length": len(word), "dimension": n,
                  "wall_ns": perf_counter_ns() - start})
    return h, None


class ObservationFactor:
    """RREF of [A | b], retaining row operations for on-demand duals."""

    def __init__(self, rows, rhs, n, work, trace=None):
        self.n, self.m = n, len(rows)
        self.work = work
        self.rhs = rhs
        self.table = [list(row) + [value] for row, value in zip(rows, rhs, strict=True)]
        self.pivots = []
        self.operations = []
        self.point = [ZERO] * n
        start = perf_counter_ns()
        before = work.operations
        for j in range(n):
            k = len(self.pivots)
            pivot = next((i for i in range(k, self.m) if self.table[i][j]), None)
            if pivot is None:
                continue
            if pivot != k:
                self.table[k], self.table[pivot] = self.table[pivot], self.table[k]
                self.operations.append(("swap", k, pivot))
            divisor = self.table[k][j]
            if divisor != ONE:
                self.table[k] = [work.apply("div", v, divisor) for v in self.table[k]]
                self.operations.append(("scale", k, divisor))
            for i, row in enumerate(self.table):
                if i != k and row[j]:
                    self.table[i] = work.scaled_subtract(row, row[j], self.table[k])
                    self.operations.append(("subtract", i, k, row[j]))
            self.pivots.append(j)
        self.obstruction = next((i for i in range(len(self.pivots), self.m)
                                 if self.table[i][n]), None)
        for i, pivot in enumerate(self.pivots):
            self.point[pivot] = self.table[i][n]
        if trace is not None:
            trace.append({"step": "eliminate_observations", "rank": len(self.pivots),
                          "ambient": n, "operations": work.operations - before,
                          "wall_ns": perf_counter_ns() - start})

    def dual(self, weights):
        """Apply the left operator to one row, walking the elimination backward."""
        work = self.work
        for op, i, *args in reversed(self.operations):
            if op == "swap":
                j, = args
                weights[i], weights[j] = weights[j], weights[i]
            elif weights[i]:
                if op == "scale":
                    divisor, = args
                    weights[i] = work.apply("div", weights[i], divisor)
                else:
                    j, scale = args
                    weights[j] = work.apply("sub", weights[j], work.apply("mul", weights[i], scale))
        return weights

    def unit_dual(self, i):
        weights = [ZERO] * self.m
        weights[i] = ONE
        return self.dual(weights)

    def direction(self, j):
        direction = [ZERO] * self.n
        direction[j] = ONE
        for i, p in enumerate(self.pivots):
            direction[p] = -self.table[i][j]
        return direction

    def observe(self, target):
        if self.obstruction is not None:
            return {"kind": "inconsistent", "left": self.unit_dual(self.obstruction)}
        residual = list(target)
        weights = [ZERO] * self.m
        for i, j in enumerate(self.pivots):
            if target[j]:
                residual = self.work.scaled_subtract(residual, target[j], self.table[i][:self.n])
                weights[i] = target[j]
        free = next((j for j, v in enumerate(residual) if v), None)
        if free is not None:
            return {"kind": "ambiguous", "point": self.point, "direction": self.direction(free)}
        lam = self.dual(weights)
        return {"kind": "forced", "point": self.point, "lambda": lam,
                "value": self.work.dot(lam, self.rhs)}

    def solve(self):
        if self.obstruction is not None:
            return self.observe(None)
        if len(self.pivots) == self.n:
            return {"kind": "unique", "solution": self.point,
                    "inverse": [self.unit_dual(i) for i in range(self.m)]}
        free = next(j for j in range(self.n) if j not in self.pivots)
        return {"kind": "nonunique", "solution": self.point, "direction": self.direction(free)}


def evidence_for_observation(rows, rhs, h, n, work, trace):
    return ObservationFactor(rows, rhs, n, work, trace).observe(h)

def pack(raw, certificate):
    def encode_rational(value):
        if (abs(value.numerator) >= CERTIFICATE_DECIMAL_LIMIT or
                value.denominator >= CERTIFICATE_DECIMAL_LIMIT):
            raise LimitReached("certificate rational digits")
        return str(value)

    digest = sha256(json.dumps(raw, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
                    .encode("ascii")).hexdigest()
    result = json.loads(json.dumps({"problem_sha256": digest, "certificate": certificate},
                                   default=encode_rational, separators=(",", ":")))
    if len(json.dumps(result, separators=(",", ":")).encode("ascii")) + 1 > MAX_CERTIFICATE_BYTES:
        raise LimitReached("certificate bytes")
    return result


def observe_inputs(data, arithmetic):
    def walk(node):
        if isinstance(node, Fraction):
            arithmetic.measure(node)
        elif isinstance(node, list):
            for element in node:
                walk(element)
    for value in data.values():
        walk(value)


def quotient_goal(raw):
    subgoal = {k: raw[k] for k in ("dimension", "operators")}
    subgoal.update(kind="quotient", outputs=[raw["target"]])
    return subgoal


def reuse_quotient(raw, path, work, trace):
    """Explicit, caller-supplied evidence. The verifier retains admission authority."""
    import verify

    before = perf_counter_ns()
    subgoal = quotient_goal(raw)
    try:
        evidence = verify.read_json(path, MAX_CERTIFICATE_BYTES)
        verify.verify(subgoal, evidence)
    except (OSError, verify.VerificationError) as error:
        trace.append({"step": "review_reuse", "status": "rejected", "reason": str(error),
                      "wall_ns": perf_counter_ns() - before})
        return None
    trace.append({"step": "review_reuse", "status": "accepted",
                  "wall_ns": perf_counter_ns() - before})
    cert = evidence["certificate"]
    restored = {**cert}
    for key in ("basis", "output_map"):
        restored[key] = [[Fraction(x) for x in row] for row in cert[key]]
    restored["actions"] = [[[Fraction(x) for x in row] for row in matrix] for matrix in cert["actions"]]
    observe_inputs(restored, work)
    return restored


def main(argv=None):
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("problem", type=Path)
    cli.add_argument("--max-work", type=int, default=1_000_000)
    cli.add_argument("--max-bits", type=int, default=16384)
    cli.add_argument("--route", choices=("direct", "quotient", "auto"), default="auto")
    cli.add_argument("--native-helper", type=Path, help="opt-in checked coordinate solver")
    cli.add_argument("--reuse", type=Path, help="reviewed quotient envelope for the same operators and target")
    cli.add_argument("--write-evidence", type=Path, help="write the candidate envelope to a new file")
    config = cli.parse_args(argv)
    if not (0 <= config.max_work <= 10_000_000 and 1 <= config.max_bits <= 16384):
        cli.error("budgets must satisfy 0<=max-work<=10000000 and 1<=max-bits<=16384")
    work = Work(config.max_work, config.max_bits)
    trace = []
    report = {"status": "open", "trace": trace}
    start = perf_counter_ns()
    try:
        raw, data = read_problem(config.problem)
        observe_inputs(data, work)
        native = str(config.native_helper.resolve()) if config.native_helper else None
        report["parse_ns"] = perf_counter_ns() - start
        if raw["kind"] == "quotient":
            require(config.reuse is None, "--reuse is supported for observation problems")
            cert = quotient(data["outputs"], data["operators"], data["dimension"], work, trace, native)
        else:
            factor = ObservationFactor(data["rows"], data["rhs"], data["dimension"], work, trace)
            if factor.obstruction is not None:
                cert = factor.observe(None)
            else:
                reused = reuse_quotient(raw, config.reuse, work, trace) if config.reuse else None
                target, q = effective_target(data, config.route, work, trace, native, reused)
                if q is not None:
                    subgoal = quotient_goal(raw)
                    report["route_evidence"] = {"problem": subgoal, "evidence": pack(subgoal, q)}
                cert = factor.observe(target)
        evidence = pack(raw, cert)
        if config.write_evidence:
            with config.write_evidence.open("x", encoding="utf-8") as stream:
                json.dump(evidence, stream, sort_keys=True, separators=(",", ":"))
                stream.write("\n")
        report["evidence"] = evidence
        report["status"] = "candidate"
    except LimitReached as error:
        report["reason"] = str(error)
        report["trace"].append({"step": "resource_stop", "obligation": "original target"})
        report.pop("route_evidence", None)
    except (InvalidProblem, OSError, UnicodeError, json.JSONDecodeError, RecursionError) as error:
        report.update(status="unsupported", reason=str(error))
    report.update(metrics={"operations": work.operations, "peak_bits": work.peak_bits,
                           "wall_ns": perf_counter_ns() - start})
    print(json.dumps(report, sort_keys=True))
    return 2 if report["status"] == "unsupported" else 0


if __name__ == "__main__":
    sys.exit(main())
