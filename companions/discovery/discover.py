"""Discover a target-preserving exact rational quotient or an observation witness."""
from argparse import ArgumentParser
from contextlib import contextmanager
from dataclasses import dataclass
from fractions import Fraction
from hashlib import sha256
from pathlib import Path
from time import perf_counter_ns, process_time_ns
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
    integer_dots: bool = False
    prepared_columns: bool = False
    peak_numerator_bits: int = 0
    peak_denominator_bits: int = 0

    @property
    def work(self):
        return self.operations

    def tick(self, units=1):
        if self.operations + units > self.max_work:
            raise LimitReached("rational operation budget")
        self.operations += units

    def measure(self, value):
        num_bits, den_bits = value.numerator.bit_length(), value.denominator.bit_length()
        self.peak_numerator_bits = max(self.peak_numerator_bits, num_bits)
        self.peak_denominator_bits = max(self.peak_denominator_bits, den_bits)
        width = max(num_bits, den_bits)
        self.peak_bits = max(self.peak_bits, width)
        if width > self.max_bits:
            raise LimitReached("normalized rational width")
        return value

    observe = measure

    def apply(self, operation, left, right):
        self.tick()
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
        # In the integer trial Python ints are already normalized. Charge
        # and check each product before adding, even under cancellation.
        integral = self.integer_dots
        result = 0 if integral else ZERO
        for a, b in zip(left, right, strict=True):
            if a and b:
                if integral and a.denominator == b.denominator == 1:
                    a, b = a.numerator, b.numerator
                elif integral:
                    result = Fraction(result)
                    integral = False
                result = self.apply("add", result, self.apply("mul", a, b))
        return Fraction(result) if integral else result

    def action(self, row, matrix, width):
        # Column-wise exact multiplication, with explicit zero-row shape.
        return [self.dot(row, [v[j] for v in matrix]) for j in range(width)]


def prepare_columns(matrix, width):
    """Freeze each column once, preserving the width of zero-row matrices."""
    return tuple(tuple(row[j] for row in matrix) for j in range(width))


def propagate(target, operators, word, width, work, prepared=False):
    """Evaluate the exact ordered word. Column preparation is local to this word."""
    seen = {}
    for i in word:
        if prepared:
            if i not in seen:
                seen[i] = prepare_columns(operators[i], width)
            target = [work.dot(target, col) for col in seen[i]]
        else:
            target = work.action(target, operators[i], width)
    return target


@contextmanager
def measured(trace, name, work, **info):
    """Log disjoint stage deltas, including partial work on a stop."""
    if trace is None:
        yield info
        return
    start, cpu, before = perf_counter_ns(), process_time_ns(), work.work
    status = "complete"
    try:
        yield info
    except (ValueError, ArithmeticError) as error:
        status = "open" if isinstance(error, ArithmeticError) else "rejected"
        info["reason"] = str(error)
        raise
    finally:
        trace.append({"step": name, "status": status, "operations": work.work - before,
                      "peak_numerator_bits": work.peak_numerator_bits,
                      "peak_denominator_bits": work.peak_denominator_bits,
                      "wall_ns": perf_counter_ns() - start, "cpu_ns": process_time_ns() - cpu,
                      **info})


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
    with measured(trace, "close_output_span", work, relation="minimal linear quotient",
                  ambient=n) as stage:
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
        stage.update(dimension=len(span.basis), tested_rows=attempted,
                     dependent_rows=attempted - len(span.basis))
    with measured(trace, "assemble_intertwining", work):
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
    return certificate


def lift_word(q, word, n, work, trace, *, prepared=False):
    rank = len(q["basis"])
    with measured(trace, "propagate_quotient_word", work, length=len(word), coordinates=rank):
        coordinates = propagate(q["output_map"][0], q["actions"], word, rank, work,
                                prepared or getattr(work, "prepared_columns", False))
    with measured(trace, "lift_word_target", work, length=len(word), coordinates=rank):
        return work.action(coordinates, q["basis"], n)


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
    with measured(trace, "evaluate_original_word", work, length=len(word), dimension=n):
        return propagate(h, operators, word, n, work, getattr(work, "prepared_columns", False)), None


class ObservationFactor:
    """RREF of [A | b], retaining row operations for on-demand duals."""

    def __init__(self, rows, rhs, n, work, trace=None, *, pivot="first", free_columns=False):
        require(pivot in ("first", "ordered", "growth"), "unsupported pivot rule")
        self.n, self.m = n, len(rows)
        self.work, self.trace = work, trace
        self.free_columns = free_columns
        self.rhs = rhs
        self.table = [list(row) + [value] for row, value in zip(rows, rhs, strict=True)]
        self.order = list(range(self.m))
        self.pivots = []
        self.operations = []
        self.point = [ZERO] * n
        if pivot == "ordered":
            with measured(trace, "order_equations", work):
                self.order_equations()
        pivot_ids = []
        with measured(trace, "eliminate_observations", work, ambient=n, pivot=pivot,
                      pivot_ids=pivot_ids) as stage:
            for j in range(n):
                k = len(self.pivots)
                candidates = (i for i in range(k, self.m) if self.table[i][j])
                if pivot == "growth":
                    work.tick(self.m - k)
                    row_id = min(candidates, key=lambda i: self.growth_key(i, j), default=None)
                else:
                    row_id = next(candidates, None)
                if row_id is None:
                    continue
                self.swap(k, row_id)
                pivot_ids.append(self.order[k])
                divisor = self.table[k][j]
                if divisor != ONE:
                    self.table[k] = [work.apply("div", v, divisor) for v in self.table[k]]
                    self.operations.append(("scale", k, divisor))
                for i, row in enumerate(self.table):
                    if i != k and row[j]:
                        self.table[i] = work.scaled_subtract(row, row[j], self.table[k])
                        self.operations.append(("subtract", i, k, row[j]))
                self.pivots.append(j)
            stage["rank"] = len(self.pivots)
        self.obstruction = next((i for i in range(len(self.pivots), self.m)
                                 if self.table[i][n]), None)
        for i, col in enumerate(self.pivots):
            self.point[col] = self.table[i][n]

    def swap(self, i, j):
        if i != j:
            self.table[i], self.table[j] = self.table[j], self.table[i]
            self.order[i], self.order[j] = self.order[j], self.order[i]
            # Reverse this swap too when transporting either kind of dual.
            self.operations.append(("swap", i, j))

    def equation_key(self, i):
        self.work.tick(self.n + 1)
        return tuple((v.numerator, v.denominator) for v in self.table[i])

    def order_equations(self):
        # Selection sort makes the comparison charge independent of the
        # input permutation. Keys include the right side, even on ties.
        keys = [self.equation_key(i) for i in range(self.m)]
        for k in range(self.m):
            self.work.tick(self.m - k)  # comparisons plus one placement
            self.swap(k, min(range(k, self.m), key=lambda i: keys[self.order[i]]))

    def growth_key(self, i, j):
        # A proxy for growth, never form trial ratios outside the meter.
        key = self.equation_key(i)
        bits = [max(num.bit_length(), den.bit_length()) for num, den in key]
        return self.table[i][j] != ONE, bits[j], max(bits), sum(bits), key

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

    def first_free_residual(self, target, weights):
        # RREF already proves all pivot identities. Evaluate free columns
        # left to right, retaining the original first failing direction.
        if self.free_columns:
            for j in range(self.n):
                if j in self.pivots:
                    continue
                value = target[j]
                for i in range(len(self.pivots)):
                    if weights[i] and self.table[i][j]:
                        term = self.work.apply("mul", weights[i], self.table[i][j])
                        value = self.work.apply("sub", value, term)
                if value:
                    return j
            return None
        residual = list(target)
        for i, j in enumerate(self.pivots):
            if target[j]:
                residual = self.work.scaled_subtract(residual, target[j], self.table[i][:self.n])
        return next((j for j, v in enumerate(residual) if v), None)

    def observe(self, target):
        if self.obstruction is not None:
            with measured(self.trace, "construct_dual", self.work):
                return {"kind": "inconsistent", "left": self.unit_dual(self.obstruction)}
        with measured(self.trace, "test_residual", self.work, free_columns=self.free_columns):
            weights = [target[j] for j in self.pivots] + [ZERO] * (self.m - len(self.pivots))
            free = self.first_free_residual(target, weights)
            if free is not None:
                return {"kind": "ambiguous", "point": self.point, "direction": self.direction(free)}
        with measured(self.trace, "construct_dual", self.work):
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
            arithmetic.observe(node)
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
    return restore_quotient(evidence["certificate"], work)


def restore_quotient(cert, work):
    """Decode a checked envelope and remeasure its values in this search."""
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
    cli.add_argument("--pivot", choices=("first", "ordered", "growth"), default="first")
    cli.add_argument("--free-columns", action="store_true")
    cli.add_argument("--integer-dots", action="store_true")
    cli.add_argument("--prepared-columns", action="store_true")
    cli.add_argument("--native-helper", type=Path, help="opt-in checked coordinate solver")
    cli.add_argument("--reuse", type=Path, help="reviewed quotient envelope for the same operators and target")
    cli.add_argument("--write-evidence", type=Path, help="write the candidate envelope to a new file")
    config = cli.parse_args(argv)
    if not (0 <= config.max_work <= 10_000_000 and 1 <= config.max_bits <= 16384):
        cli.error("budgets must satisfy 0<=max-work<=10000000 and 1<=max-bits<=16384")
    work = Work(config.max_work, config.max_bits, integer_dots=config.integer_dots,
                prepared_columns=config.prepared_columns)
    trace = []
    report = {"status": "open", "trace": trace}
    start, cpu = perf_counter_ns(), process_time_ns()
    try:
        raw, data = read_problem(config.problem)
        with measured(trace, "observe_inputs", work):
            observe_inputs(data, work)
        native = str(config.native_helper.resolve()) if config.native_helper else None
        report["parse_ns"] = perf_counter_ns() - start
        if raw["kind"] == "quotient":
            require(config.reuse is None, "--reuse is supported for observation problems")
            cert = quotient(data["outputs"], data["operators"], data["dimension"], work, trace, native)
        else:
            factor = ObservationFactor(data["rows"], data["rhs"], data["dimension"], work, trace,
                                       pivot=config.pivot, free_columns=config.free_columns)
            if factor.obstruction is not None:
                cert = factor.observe(None)
            else:
                reused = reuse_quotient(raw, config.reuse, work, trace) if config.reuse else None
                target, q = effective_target(data, config.route, work, trace, native, reused)
                if q is not None:
                    subgoal = quotient_goal(raw)
                    report["route_evidence"] = {"problem": subgoal, "evidence": pack(subgoal, q)}
                cert = factor.observe(target)
        with measured(trace, "pack_evidence", work):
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
        report.pop("route_evidence", None)
        report.update(status="unsupported", reason=str(error))
    stop = next((s["step"] for s in reversed(trace) if s.get("status") == "open"), "parse_or_pack")
    report.update(metrics={"operations": work.operations, "peak_bits": work.peak_bits,
                           "peak_numerator_bits": work.peak_numerator_bits,
                           "peak_denominator_bits": work.peak_denominator_bits,
                           "evidence_bytes": len(json.dumps(report["evidence"], separators=(",", ":")))
                           if "evidence" in report else 0,
                           "stop_stage": stop if report["status"] == "open" else None,
                           "cpu_ns": process_time_ns() - cpu, "wall_ns": perf_counter_ns() - start})
    print(json.dumps(report, sort_keys=True))
    return 2 if report["status"] == "unsupported" else 0


if __name__ == "__main__":
    sys.exit(main())
