"""Portable exact operations. These use Python companions and Fraction arithmetic."""

from fractions import Fraction
from functools import lru_cache
import sys
from typing import Annotated, Literal

from pydantic import ConfigDict, Field, StrictInt, StrictStr, with_config
from typing_extensions import TypedDict

from .failures import Code, ToolFailure
from .registry import ROOT, tool

# Require a string outside the exact integer range of common JSON clients.
_SAFE = (1 << 53) - 1
Scalar = Annotated[StrictInt, Field(ge=-_SAFE, le=_SAFE)] | Annotated[
    StrictStr, Field(max_length=514, pattern=r"^(0|-?[1-9][0-9]{0,255})(/[1-9][0-9]{0,255})?$")
]
Operands = Annotated[list[Scalar], Field(min_length=1, max_length=256)]
Interval = Annotated[list[Scalar], Field(min_length=2, max_length=2)]
Polynomial = Annotated[list[Scalar], Field(min_length=1, max_length=128)]
Vector = Annotated[list[Scalar], Field(min_length=1, max_length=24)]
Matrix = Annotated[list[Vector], Field(min_length=1, max_length=24)]
Nodes = Annotated[list[Scalar], Field(max_length=4096)]
Positive32 = Annotated[StrictInt, Field(ge=1, lt=2**32)]


@lru_cache
def _engine():
    for path in (ROOT / "companions/discovery", ROOT / "verification"):
        if str(path) not in sys.path:
            sys.path.insert(0, str(path))
    from strategy import common

    return common


def _number(value):
    if type(value) is int and abs(value) <= _SAFE:
        return Fraction(value)
    try:
        return _engine().number(value)
    except ValueError as exc:
        raise ToolFailure(Code.INVALID, str(exc)) from exc


def _vector(raw, low, high):
    if type(raw) is not list or not low <= len(raw) <= high:
        raise ToolFailure(Code.INVALID, f"expected a list with {low} to {high} elements")
    return [_number(x) for x in raw]


def _strings(values):
    return [str(v) for v in values]


def _budget():
    return _engine().Budget(max_bits=4096, max_work=500_000)


ArithmeticOperation = Literal["add", "subtract", "multiply", "divide", "min", "max", "compare", "power"]


@with_config(ConfigDict(extra="forbid", strict=True))
class Calculation(TypedDict):
    operation: ArithmeticOperation
    operands: Operands


@tool
def exact_arithmetic_batch(items: Annotated[list[Calculation], Field(min_length=1, max_length=128)]) -> dict:
    """Evaluate up to 128 independent exact arithmetic requests in one worker, in order.
    Use the same operation and operands as exact_arithmetic. A refused row fails the batch.
    """
    if not 1 <= len(items) <= 128:
        raise ToolFailure(Code.INVALID, "Expected 1 to 128 calculations")
    return {"values": [exact_arithmetic(**item)["value"] for item in items]}


@tool
def exact_arithmetic(
    operation: ArithmeticOperation,
    operands: Operands,
) -> dict:
    """Calculate with 1–256 rational operands. Use safe integers or reduced strings like '-3/5'.
    Use two operands for subtract, divide, compare (-1/0/1) or power (integer exponent ±256).
    Values are reduced strings. Python companion arithmetic limits intermediate widths to 4096 bits.
    """
    binary = operation in ("subtract", "divide", "compare", "power")
    values = _vector(operands, 2 if binary else 1, 2 if binary else 256)
    value = values[0]
    work = _budget()
    try:
        if operation in ("min", "max"):
            value = (min if operation == "min" else max)(values)
        elif operation == "compare":
            value = (value > values[1]) - (value < values[1])
        elif operation == "power":
            exponent = values[1]
            if exponent.denominator != 1 or abs(exponent) > 256 or value == exponent == 0:
                raise ToolFailure(Code.INVALID, "use an integer exponent from -256 to 256 and avoid 0^0")
            value = work.observe(value ** int(exponent))
        else:
            actions = {"add": work.add, "subtract": work.sub, "multiply": work.mul, "divide": work.div}
            if operation not in actions:
                raise ToolFailure(Code.INVALID, "unknown arithmetic operation")
            for item in values[1:]:
                value = actions[operation](value, item)
    except ZeroDivisionError as exc:
        raise ToolFailure(Code.INVALID, "division by zero") from exc
    except _engine().BudgetStop as exc:
        raise ToolFailure(Code.CAPACITY, "rational arithmetic limit") from exc
    return {"value": str(value)}


@tool
def exact_interval(
    operation: Literal["add", "subtract", "multiply", "divide", "intersect"],
    left: Interval,
    right: Interval,
) -> dict:
    """Combine two closed rational intervals [lower, upper] using Python Fraction.
    Use safe integers or reduced fractions as strings. A divisor containing zero is invalid.
    A disjoint intersection gives an empty list.
    """
    a, b = _vector(left, 2, 2)
    c, d = _vector(right, 2, 2)
    if a > b or c > d:
        raise ToolFailure(Code.INVALID, "interval endpoints must be nondecreasing")
    if operation == "intersect":
        lo, hi = max(a, c), min(b, d)
        return {"interval": _strings([lo, hi]) if lo <= hi else []}
    if operation == "add":
        bounds = [a + c, b + d]
    elif operation == "subtract":
        bounds = [a - d, b - c]
    elif operation in ("multiply", "divide"):
        if operation == "divide":
            if c <= 0 <= d:
                raise ToolFailure(Code.INVALID, "divisor interval contains zero")
            c, d = 1 / d, 1 / c
        products = (a*c, a*d, b*c, b*d)
        bounds = [min(products), max(products)]
    else:
        raise ToolFailure(Code.INVALID, "unknown interval operation")
    return {"interval": _strings(bounds)}


@tool
def exact_polynomial(
    operation: Literal["evaluate", "derivative", "add", "subtract", "multiply", "divmod", "gcd"],
    coefficients: Polynomial,
    other: Polynomial | None = None,
    point: Scalar | None = None,
) -> dict:
    """Compute over Q using the Python block-discovery routines. Coefficients ascend in degree.
    Supply 1–128 safe integers or reduced fraction strings. Give point only for evaluate,
    neither extra input for derivative, otherwise give other. GCD is monic. Zero uses ['0'].
    """
    work = _budget()
    from strategy import blocks

    a = blocks.trim(_vector(coefficients, 1, 128))
    if (operation == "evaluate") != (point is not None):
        raise ToolFailure(Code.INVALID, "only evaluation requires a point")
    if (operation not in ("evaluate", "derivative")) != (other is not None):
        raise ToolFailure(Code.INVALID, "provide other only for binary polynomial operations")
    try:
        if operation == "evaluate":
            return {"value": str(blocks.value(a, _number(point), work))}
        if operation == "derivative":
            result = [i * x for i, x in enumerate(a) if i]
        else:
            b = blocks.trim(_vector(other, 1, 128))
            if operation in ("add", "subtract"):
                result = blocks.poly_sub(a, [-x for x in b] if operation == "add" else b, work)
            elif operation == "multiply":
                result = blocks.poly_multiply(a, b, work)
            elif operation == "divmod":
                if not b:
                    raise ToolFailure(Code.INVALID, "zero polynomial divisor")
                quotient, remainder = blocks.poly_divmod(a, b, work)
                return {"quotient": _strings(quotient) or ["0"], "remainder": _strings(remainder) or ["0"]}
            elif operation == "gcd":
                while b:
                    a, b = b, blocks.poly_divmod(a, b, work)[1]
                if not a:
                    raise ToolFailure(Code.INVALID, "monic gcd of two zero polynomials is undefined")
                result = [work.div(x, a[-1]) for x in a]
            else:
                raise ToolFailure(Code.INVALID, "unknown polynomial operation")
    except _engine().BudgetStop as exc:
        raise ToolFailure(Code.CAPACITY, "polynomial arithmetic budget exceeded") from exc
    except ArithmeticError as exc:
        raise ValueError("polynomial arithmetic failed") from exc
    return {"coefficients": _strings(result) or ["0"]}


def _matrix(raw):
    if type(raw) is not list or not 1 <= len(raw) <= 24:
        raise ToolFailure(Code.INVALID, "matrix must have 1–24 rows")
    rows = [_vector(row, 1, 24) for row in raw]
    if any(len(row) != len(rows[0]) for row in rows):
        raise ToolFailure(Code.INVALID, "ragged matrix")
    return rows


def _symmetric(rows):
    n = len(rows)
    if len(rows[0]) != n or any(rows[i][j] != rows[j][i] for i in range(n) for j in range(i)):
        raise ToolFailure(Code.INVALID, "Expected a square symmetric matrix")


def _inertia(rows, work):
    """Counts by symmetric Schur complements. Consumes the parsed rows."""
    _symmetric(rows)
    active = list(range(len(rows)))
    positive = negative = 0
    while active:
        # A nonzero diagonal is a scalar pivot. Otherwise any nonzero
        # off-diagonal b gives [[0,b],[b,0]], with signs (+,-).
        i = next((i for i in active if rows[i][i]), None)
        if i is not None:
            pivot = rows[i][i]
            positive += int(pivot > 0)
            negative += int(pivot < 0)
            block = (i,)
        else:
            pair = next(((i, j) for i in active for j in active if j < i and rows[i][j]), None)
            if pair is None:
                break  # The entire remaining form is zero.
            i, j = pair
            pivot = rows[i][j]
            positive += 1
            negative += 1
            block = pair
        for index in block:
            active.remove(index)
        # Congruence splits off B and leaves C - X B^-1 X^T.
        # B^-1 is the identity or exchange matrix divided by pivot.
        for r in active:
            factors = [work.div(rows[r][k], pivot) for k in reversed(block)]
            for c in active:
                if c > r:
                    break
                entry = rows[r][c]
                for k, factor in zip(block, factors, strict=True):
                    if factor and rows[k][c]:
                        entry = work.sub(entry, work.mul(factor, rows[k][c]))
                rows[r][c] = rows[c][r] = entry
    return {"positive": positive, "negative": negative, "zero": len(active)}


def _gram(rows, work):
    # Compute each column pair once. Retain the same summation order and
    # width checks as the general product, including for rectangular input.
    columns = list(zip(*rows, strict=True))
    result = [[] for _ in columns]
    for i, column in enumerate(columns):
        for j in range(i):
            entry = str(work.dot(column, columns[j]))
            result[i].append(entry)
            result[j].append(entry)
        result[i].append(str(work.dot(column, column)))
    return result


@tool
def exact_matrix(
    operation: Literal["determinant", "rank", "inverse", "gram", "multiply", "solve", "observe", "inertia"],
    matrix: Matrix,
    rhs: Vector | None = None,
    other: Matrix | None = None,
    target: Vector | None = None,
) -> dict:
    """Exact Python linear algebra on 1–24 rows and columns. Use safe integers or reduced strings.
    Gram means AᵀA. Inertia counts signs of a symmetric form by exact block congruence.
    Give other for multiplication. For solve and observe give rhs for Ax = rhs.
    Observe tests whether target dot x is forced. Inconsistent results include a left witness.
    Nonunique solutions include one direction. Pivot indices are zero-based.
    """
    work = _budget()
    import check_proof_v1
    from discover import ObservationFactor

    a = _matrix(matrix)
    m, n = len(a), len(a[0])
    if (operation in ("solve", "observe")) != (rhs is not None):
        raise ToolFailure(Code.INVALID, "provide rhs only for solve or observe")
    if (operation == "observe") != (target is not None):
        raise ToolFailure(Code.INVALID, "provide target only for observe")
    if (operation == "multiply") != (other is not None):
        raise ToolFailure(Code.INVALID, "provide other only for multiply")
    if operation in ("determinant", "inverse") and m != n:
        raise ToolFailure(Code.INVALID, "square matrix required")
    try:
        if operation == "determinant":
            return {"value": str(work.observe(check_proof_v1.determinant(a)))}
        if operation == "inertia":
            return _inertia(a, work)
        if operation == "gram":
            return {"matrix": _gram(a, work)}
        if operation == "multiply":
            right = _matrix(other)
            if n != len(right):
                raise ToolFailure(Code.INVALID, "incompatible matrix dimensions")
            return {"matrix": [_strings(row) for row in
                               _engine().rows_times(a, right, len(right[0]), work)]}
        b = _vector(rhs, m, m) if rhs is not None else [Fraction()] * m
        factor = ObservationFactor(a, b, n, work)
        info = {"rank": len(factor.pivots), "pivots": factor.pivots}
        if operation == "rank":
            return info
        if operation == "inverse":
            if len(factor.pivots) < n:
                return {**info, "kind": "singular"}
            inverse = [factor.unit_dual(i) for i in range(n)]
            return {**info, "kind": "invertible", "matrix": [_strings(row) for row in inverse]}
        if operation == "observe":
            result = factor.observe(_vector(target, n, n))
        elif operation == "solve":
            # solve() also constructs an inverse in the full-rank case. A rectangular
            # system may have more equations than unknowns, so only return its point.
            result = ({"kind": "unique", "solution": factor.point}
                      if len(factor.pivots) == n and factor.obstruction is None else factor.solve())
        else:
            raise ToolFailure(Code.INVALID, "unknown matrix operation")
        return {**info, **{k: _strings(v) if isinstance(v, list) else str(v) for k, v in result.items()}}
    except _engine().BudgetStop as exc:
        raise ToolFailure(Code.CAPACITY, "matrix arithmetic budget exceeded") from exc
    except ArithmeticError as exc:
        raise ValueError("matrix arithmetic failed") from exc


@tool
def threshold_determinant(x: Nodes, y: Nodes) -> dict:
    """Test det([1 if y[j] < x[i] else 0]) by exact interlacing in Python.
    Both nonincreasing lists must have equal length up to 4096. Use safe integers or
    reduced rational strings. The empty determinant is one.
    """
    a = _vector(x, 0, 4096)
    b = _vector(y, len(a), len(a))
    if any(u < v for row in (a, b) for u, v in zip(row, row[1:])):
        raise ToolFailure(Code.INVALID, "both lists must be nonincreasing")
    # Row i must have exactly i zeros followed by ones. Duplicate rows
    # or a zero row/column make every other staircase singular.
    valid = all(b[i] < v and (i == 0 or v <= b[i - 1]) for i, v in enumerate(a))
    return {"value": int(valid), "size": len(a)}


@tool
def signed_mobius_sums(
    height: Annotated[StrictInt, Field(ge=4, le=4096)], p: Positive32 = 9, q: Positive32 = 8,
) -> dict:
    """Python signed cells for k = 0 to height − 1. Each sums μ(n) for k² < n < p·k²/q.
    Use a power of two from 4 to 4096 and 1 < p/q ≤ 5/4 with positive 32-bit integers.
    """
    if type(height) is not int or not 4 <= height <= 4096 or height & (height - 1):
        raise ToolFailure(Code.INVALID, "height must be a power of two from 4 to 4096")
    if type(p) is not int or type(q) is not int or not 0 < q < p < 2**32 or 4*p > 5*q:
        raise ToolFailure(Code.INVALID, "expected positive 32-bit p and q with 1 < p/q <= 5/4")
    cells = [(k*k, (p*k*k - 1) // q) for k in range(1, height)]
    limit = cells[-1][1]
    prime = bytearray(b"\x01") * (limit + 1)
    mu = prime.copy()
    mu[0] = 0
    # Encode +1 as byte 1 and −1 as byte 2. Each prime flips its multiples
    # and kills all multiples of its square. Byte zero stays zero.
    flip = bytes.maketrans(b"\x01\x02", b"\x02\x01")
    k = 2
    while k != -1:
        square = k*k
        if square <= limit:
            prime[square::k] = bytes((limit - square) // k + 1)
            mu[square::square] = bytes(limit // square)
        mu[k::k] = mu[k::k].translate(flip)
        k = prime.find(1, k + 1)
    # Integrate only to distinct requested endpoints. Cells can overlap.
    prefix = {}
    total = start = 0
    for end in sorted({i for cell in cells for i in cell}):
        total += mu.count(1, start, end + 1) - mu.count(2, start, end + 1)
        prefix[end] = total
        start = end + 1
    return {"scale": str(Fraction(p, q)), "sums": [0] + [prefix[b] - prefix[a] for a, b in cells]}


EXAMPLES = {
    "exact_arithmetic_batch": {"items": [{"operation": "add", "operands": ["1/2", "1/3"]},
                                          {"operation": "divide", "operands": [-3, 2]}]},
    "exact_arithmetic": {"operation": "add", "operands": ["1/2", "1/3"]},
    "exact_interval": {"operation": "multiply", "left": [-1, 2], "right": ["1/2", 3]},
    "exact_polynomial": {"operation": "divmod", "coefficients": [-1, 0, 1], "other": [-1, 1]},
    "exact_matrix": {"operation": "solve", "matrix": [[2, 1], [1, -1]], "rhs": [7, 2]},
    "threshold_determinant": {"x": [3, 1], "y": [1, 0]},
    "signed_mobius_sums": {"height": 8},
}
