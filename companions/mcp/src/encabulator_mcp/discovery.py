"""Finite models, scalar proposals and verified strategy search."""

from collections import deque
from fractions import Fraction
from itertools import islice
import json
import sys
from typing import Annotated, Any, Literal

from pydantic import Field, StrictInt, StrictStr

from .failures import Code, ToolFailure
from .registry import ROOT, tool
from .worker import encode, REQUEST_LIMIT

Vector = Annotated[list[StrictStr], Field(max_length=32)]
Matrix = Annotated[list[Vector], Field(min_length=1, max_length=24)]
WorkLimit = Annotated[StrictInt, Field(ge=1, le=2_000_000)]
Steps = Annotated[StrictInt, Field(ge=1, le=128)]
Samples = Annotated[list[StrictStr], Field(min_length=2, max_length=128)]
Mode = Literal["auto", "direct", "structured", "compose", "classical", "fixed"]
_SEED_CAP = 10**2048


def _engine():
    # The source CLI uses absolute sibling imports. Only a fixed, bundled
    # directory is added, inside the single-request worker.
    path = str(ROOT / "companions" / "discovery")
    if path not in sys.path:
        sys.path.insert(0, path)
    import discover
    import verify
    return discover, verify


def _vector(verify, values, n, digits=256):
    if type(values) is not list or len(values) != n:
        raise ValueError(f"expected a vector of length {n}")
    if any(type(x) is not str or len(x) > 2 * digits + 2 for x in values):
        raise ValueError("use bounded canonical rational strings such as '2' or '-1/3'")
    return verify.vector(values, n, digits)


def _model(verify, matrix, output, initial):
    if type(matrix) is not list or not 1 <= len(matrix) <= 24:
        raise ValueError("model dimension must be 1 through 24")
    n = len(matrix)
    return ([_vector(verify, row, n) for row in matrix],
            _vector(verify, output, n),
            None if initial is None else _vector(verify, initial, n))


def _orbit_rows(matrix, output, initial, action, dot):
    """Generate only the requested Krylov rows or length-n Hankel windows."""
    n = len(matrix)
    row = output if initial is None or any(initial) else [Fraction(0)] * n
    window = deque(maxlen=n)
    while True:
        if initial is None:
            yield row
        else:
            window.append(dot(row, initial))
            if len(window) == n:
                yield list(window)
        row = action(row, matrix)


def _check(verify, model, coefficients):
    matrix, output, initial = model
    n, d = len(matrix), len(coefficients)
    # For one trajectory, the d-lag residual is another output of the
    # n-dimensional model. Its first n zeros suffice by Cayley-Hamilton.
    rows = list(islice(_orbit_rows(*model, verify.right_action, verify.dot), d + 1))
    actual = verify.row_combination(coefficients, rows[:d], n)
    result = {"scope": "all_initial_states" if initial is None else "given_initial_state",
              "coefficients": list(map(str, coefficients)), "order": d}
    for i, (predicted, expected) in enumerate(zip(actual, rows[d], strict=True)):
        if predicted != expected:
            field = "state_coordinate" if initial is None else "residual_index"
            return {**result, "status": "rejected", field: i}
    if initial is not None:
        seed = [x[0] for x in rows[:d]]
        if any(abs(x.numerator) >= _SEED_CAP or x.denominator >= _SEED_CAP for x in seed):
            result["seed_omitted"] = "seed exceeds forecast_recurrence input precision"
        else:
            result["seed"] = list(map(str, seed))
    return {**result, "status": "verified", "minimal": verify.independent_rows(rows[:d]),
            "equalities_checked": n}


@tool
def discover_recurrence(matrix: Matrix, output: Vector, initial: Vector | None = None) -> dict[str, Any]:
    """Find a minimal law for output * matrix^t * initial. Omit initial to cover all starts.
    Use square matrices up to 24 and reduced rational strings. Coefficients are oldest first.
    Verification recomputes the identity and independence from the supplied model.
    """
    discover, verify = _engine()
    try:
        model = _model(verify, matrix, output, initial)
        n = len(matrix)
        work = discover.Work(2_000_000, 4096)
        span = discover.Span(n, work)
        columns = list(zip(*model[0], strict=True))
        rows = _orbit_rows(*model, lambda row, _: [work.dot(row, col) for col in columns], work.dot)
        for row in islice(rows, n + 1):
            independent, coefficients = span.insert_with_coordinates(row)
            if not independent:
                result = _check(verify, model, coefficients)
                if result.get("minimal") is not True:
                    raise ValueError("model verification disagrees with discovery")
                return result
    except (discover.LimitReached, verify.VerificationCapacity) as exc:
        return {"status": "open", "reason": str(exc)}
    raise ValueError("model dimension exceeded without a dependence")


@tool
def check_recurrence(matrix: Matrix, output: Vector, coefficients: Vector,
                     initial: Vector | None = None) -> dict[str, Any]:
    """Replay or reuse an oldest-first law on a separately supplied rational model.
    Omit initial to test every initial state. A valid nonminimal law is marked minimal=false.
    An empty coefficient list tests the identically zero output.
    """
    _, verify = _engine()
    if type(coefficients) is not list or len(coefficients) > 32:
        raise ValueError("order must be 0 through 32")
    try:
        model = _model(verify, matrix, output, initial)
        return _check(verify, model, _vector(verify, coefficients, len(coefficients), 2048))
    except verify.VerificationCapacity as exc:
        return {"status": "open", "reason": str(exc)}


def _sample_law(values, limit, work):
    """Berlekamp–Massey over Q. Track the order even when the oldest tap is zero."""
    one = Fraction(1)
    current, previous, prior_error = [one], [one], one
    order, gap = 0, 1
    for i in range(len(values)):
        error = work.dot(current, reversed(values[i-order:i+1]))
        if not error:
            gap += 1
            continue
        # A nonzero discrepancy forces order >= i+1-order. Prefix complexity
        # cannot decrease, so a failed bound needs no larger Hankel systems.
        new_order = max(order, i + 1 - order)
        if new_order > limit:
            return None
        ratio = work.apply("div", error, prior_error)
        old = current
        current = old + [Fraction(0)] * (new_order - order)
        for j, tap in enumerate(previous, gap):
            current[j] = work.apply("sub", current[j], work.apply("mul", ratio, tap))
        if new_order > order:
            previous, prior_error, gap = old, error, 1
            order = new_order
        else:
            gap += 1
    return [-tap for tap in current[:0:-1]]


@tool
def fit_recurrence(terms: Samples) -> dict[str, Any]:
    """Fit 2 to 128 rational strings with a constant-coefficient recurrence of order
    at most min(32, sample count / 2). A sample match is a proposal only. Supply
    coefficients to check_recurrence with a model to test it for all times.
    """
    discover, verify = _engine()
    if type(terms) is not list or not 2 <= len(terms) <= 128:
        raise ValueError("supply 2 to 128 terms")
    work = discover.Work(2_000_000, 4096)
    try:
        values = _vector(verify, terms, len(terms))
        coefficients = _sample_law(values, min(32, len(terms) // 2), work)
        if coefficients is not None:
            d = len(coefficients)
            width = len(terms) - d
            if any(verify.dot(coefficients, values[j:j+d]) != values[j+d] for j in range(width)):
                raise ValueError("proposal failed independent residual checks")
            return {"status": "proposed", "scope": "sample_only", "order": d,
                    "coefficients": list(map(str, coefficients)), "seed": terms[:d],
                    "equalities_checked": width}
    except (discover.LimitReached, verify.VerificationCapacity) as exc:
        return {"status": "open", "reason": str(exc)}
    return {"status": "open", "reason": "no fit within the order limit"}


@tool
def forecast_recurrence(coefficients: Vector, seed: Vector, steps: Steps) -> dict[str, Any]:
    """Compute 1 to 128 new terms assuming a law. Use reduced rational strings.
    Supply one seed term per coefficient, oldest first, up to 32. Each new term
    is the coefficient dot product with the preceding window. This does not prove a law.
    """
    discover, verify = _engine()
    if type(steps) is not int or not 1 <= steps <= 128:
        raise ValueError("steps must be 1 to 128")
    if type(coefficients) is not list or len(coefficients) > 32:
        raise ValueError("order must be 0 through 32")
    d = len(coefficients)
    work = discover.Work(2_000_000, 4096)
    try:
        c = _vector(verify, coefficients, d, 2048)
        series = _vector(verify, seed, d, 2048)
        for i in range(steps):
            series.append(work.dot(c, series[i:i+d]))
        return {"status": "conditional", "scope": "supplied_law_and_seed",
                "terms": list(map(str, series[d:]))}
    except (discover.LimitReached, verify.VerificationCapacity) as exc:
        return {"status": "open", "reason": str(exc)}


def _strategy_inputs(problem, max_work):
    if type(problem) is not dict or type(problem.get("kind")) is not str:
        raise ValueError("expected a strategy problem with a kind")
    if "weightStream" in problem:
        raise ValueError("supply inline word weights only")
    if type(max_work) is not int or not 1 <= max_work <= 2_000_000:
        raise ValueError("max_work must be 1 through 2000000")
    _engine()


@tool
def solve_strategy(problem: dict[str, Any], mode: Mode = "auto",
                   max_work: WorkLimit = 2_000_000) -> dict[str, Any]:
    """Search and independently check an Encabulator strategy problem. Provide kind,
    dimension and its inline fields with rational strings. Supports linear_solve, quotient,
    observable, tangent_observable, polynomial, polynomial_blocks, block_decomposition,
    positiveRealHingeV1 and orderedWordSumV1. An open search proves nothing.
    """
    _strategy_inputs(problem, max_work)
    from strategy import engine, research_budget
    if mode not in engine.MODES:
        raise ValueError("unsupported strategy mode")
    policy = "research" if problem["kind"] in research_budget.KINDS else "qualified"
    report = engine.solve(problem, mode, max_work, 4096, policy=policy, max_total_work=max_work)
    if report["status"] == "unsupported":
        raise ValueError(report["reason"])
    if report["status"] != "verified":
        return {"status": "open", "reason": report.get("reason", "no evidence admitted")}
    result = {k: report[k] for k in ("status", "result", "evidence")}
    replay = {"problem": problem, "evidence": report["evidence"], "max_work": max_work}
    if len(encode(["check_strategy", replay])) > REQUEST_LIMIT:
        raise ToolFailure(Code.LIMIT, "Strategy proof and original problem exceed the replay request budget")
    proof = report["evidence"]["proof"]
    if problem["kind"] == "positiveRealHingeV1" and proof["rule"] == "filter_optimum":
        from analysis.positive_real import encode_optimum
        from strategy.problems import filter_problem
        encoded = encode_optimum(filter_problem(problem), proof["certificate"], report["result"])
        result["portable_proof"] = json.loads(encoded)
    return result


@tool
def check_strategy(problem: dict[str, Any], evidence: dict[str, Any],
                   max_work: WorkLimit = 2_000_000) -> dict[str, Any]:
    """Replay the evidence field from solve_strategy against the caller's own inline problem.
    A rejected proof leaves the underlying mathematical question undecided.
    """
    _strategy_inputs(problem, max_work)
    from strategy.check import admit
    from strategy.common import Budget, BudgetStop
    try:
        return admit(problem, evidence, Budget(max_work, 4096))
    except BudgetStop as exc:
        return {"status": "open", "reason": str(exc)}
    except ValueError as exc:
        return {"status": "rejected", "reason": str(exc)}


_FIB = {"matrix": [["1", "1"], ["1", "0"]], "output": ["1", "0"], "initial": ["0", "1"]}
_FILTER = {"columns": 2, "dimension": 2, "kind": "positiveRealHingeV1",
           "rowMajor": ["2", "1", "-2", "1"], "rows": 2, "signs": ["-1", "1"]}
_TIE = {"format": "encabulator/discovery-strategy/1",
        "subject": {"kind": "positiveRealHingeV1", "domain": "Q",
                    "original_sha256": "2deb24945c0ace8722d2905e165191cb86880207ed82c8b9b0cffc7f1728c50b"},
        "proof": {"rule": "filter_optimum",
                  "certificate": {"a": ["1", "-1"], "boundary": "l1", "value": "1", "sign": "1",
                                  "lower": [{"sign": "-1", "box": [[1, "1"]]},
                                            {"sign": "1", "box": [[0, "1"]]}]}}}

Ident = Annotated[StrictStr, Field(pattern=r"^[A-Za-z0-9_.:-]{1,64}$")]
Exact = Annotated[StrictStr, Field(max_length=4200, pattern=r"^-?(0|[1-9][0-9]*)(/[1-9][0-9]*)?$")]


@tool
def distinguish_models(prefix: Annotated[list[Exact], Field(max_length=4096)],
                       candidates: Annotated[list[dict[str, Any]], Field(min_length=2, max_length=64)],
                       menu: Annotated[list[dict[str, Any]], Field(min_length=1, max_length=128)],
                       observations: Annotated[list[list[Any]], Field(max_length=4096)] | None = None,
                       detail: bool = False) -> dict[str, Any]:
    """Choose the next observation that separates candidates that fit the data so far.

    Candidates are all monic laws {id, taps} (ascending, ending in 1, seeded by the prefix) or all
    finite models {id, model: {matrix, output, initial}}. menu entries are {id, index, cost}.
    Candidates are replayed on prefix and observations ([index, value]); the first mismatch
    eliminates. Two survivors: the cheapest separating query. More: the query with the smallest
    largest group. A law's predictions are conditional on that law. Agreement on the menu is not
    equivalence, and no interpolating model is ever added.
    """
    problem = {"format": "encabulator/distinguish-models-problem-v1", "prefix": prefix,
               "candidates": candidates, "menu": menu}
    if observations is not None:
        problem["observations"] = observations
    checker = _engine_file("_encabulator_distinguish_check", "verification/check_distinguish_models.py")
    proposer = _engine_file("_encabulator_distinguish", "companions/discovery/distinguish_models.py")
    try:
        checker.read_problem(problem)
        evidence = proposer.propose(problem)
    except checker.Rejected as error:
        raise ToolFailure(Code.LIMIT if "exceeds" in str(error) else Code.INVALID, str(error)) from None
    try:
        replay = checker.check(problem, evidence)
    except checker.Rejected as error:
        raise ToolFailure(Code.REJECTED, f"The proposed evidence did not replay: {error}") from None
    import hashlib
    wire = checker.canonical(evidence)
    result = {"status": evidence["status"], "verified": True, "replay": replay,
              "problem_sha256": evidence["problem_sha256"], "evidence_sha256": hashlib.sha256(wire).hexdigest()}
    if detail and len(wire) <= 384 * 1024:
        result["evidence"] = evidence
    return result


def _engine_file(name, relative):
    import importlib.util
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    if not spec or not spec.loader:
        raise ToolFailure(Code.UNAVAILABLE, f"{relative} is missing from this installation")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


EXAMPLES = {
    "distinguish_models": {"prefix": ["0", "1"],
                           "candidates": [{"id": "a", "taps": ["-1", "0", "1"]}, {"id": "b", "taps": ["-2", "0", "1"]}],
                           "menu": [{"id": "q2", "index": 2, "cost": "1"}, {"id": "q3", "index": 3, "cost": "7"},
                                    {"id": "q4", "index": 4, "cost": "0"}, {"id": "q5", "index": 5, "cost": "2"}]},
    "discover_recurrence": _FIB,
    "check_recurrence": {**_FIB, "coefficients": ["1", "1"]},
    "fit_recurrence": {"terms": ["0", "1", "1", "2", "3", "5", "8", "13"]},
    "forecast_recurrence": {"coefficients": ["1", "1"], "seed": ["0", "1"], "steps": 8},
    "solve_strategy": {"problem": _FILTER},
    "check_strategy": {"problem": _FILTER, "evidence": _TIE},
}
OPTIONAL = {}
