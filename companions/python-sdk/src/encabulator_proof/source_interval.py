"""Check an exact finite integral against independently pinned source bytes."""

import hashlib
import re
from dataclasses import dataclass
from fractions import Fraction
from operator import add, mul, sub, truediv

from ._client import VerificationStatus
from ._wire import MAX_WIRE_BYTES, decode_canonical_object, rational


_FORMAT = "riemann-encabulator/polynomial-source-v1"
_COORDINATE = "normalized-cell-ascending-power"
_SOURCE_FIELDS = {"format", "coordinate", "knots", "polynomials"}
_DIGEST = re.compile(r"[0-9a-f]{64}")
_RATIONAL = re.compile(r"-?(?:0|[1-9][0-9]*)(?:/[1-9][0-9]*)?")
_INVALID = VerificationStatus.INVALID_INPUT
_UNSUPPORTED = VerificationStatus.UNSUPPORTED
_RESOURCE = VerificationStatus.RESOURCE_LIMIT
_REJECTED = VerificationStatus.REJECTED
_Interval = tuple[int | Fraction, int | Fraction]


@dataclass(frozen=True, slots=True)
class SourceIntegralLimits:
    """Independent limits on parsed and computed source evidence."""

    max_cells: int = 64
    max_degree: int = 16
    max_input_digits: int = 64
    max_component_bits: int = 2048
    max_work: int = 20_000

    def __post_init__(self):
        checks = (
            (self.max_cells, 1, 256),
            (self.max_degree, 0, 64),
            (self.max_input_digits, 1, 256),
            (self.max_component_bits, 1, 16_384),
            (self.max_work, 0, 250_000),
        )
        if any(type(value) is not int or not lower <= value <= upper
               for value, lower, upper in checks):
            raise ValueError("source limits exceed their supported ranges")


@dataclass(frozen=True, slots=True)
class VerifiedSourceIntegral:
    """The exact finite integral checked within a caller-supplied enclosure."""

    source_sha256: str
    window: tuple[Fraction, Fraction]
    enclosure: tuple[Fraction, Fraction]
    integral: Fraction
    work: int


@dataclass(frozen=True, slots=True)
class SourceIntegralResult:
    status: VerificationStatus
    evidence: VerifiedSourceIntegral | None = None
    phase: str | None = None
    message: str | None = None


class _CheckFailure(Exception):
    def __init__(self, status, phase, message):
        super().__init__(message)
        self.status = status
        self.phase = phase


class _Work:
    def __init__(self, limits):
        self.limits = limits
        self.used = 0

    def take(self, phase):
        if self.used >= self.limits.max_work:
            raise _CheckFailure(_RESOURCE, phase, "source work limit exceeded")
        self.used += 1

    def check_component(self, value, phase):
        if max(value.numerator.bit_length(), value.denominator.bit_length()) > (
            self.limits.max_component_bits
        ):
            raise _CheckFailure(_RESOURCE, phase, "rational component bit limit exceeded")
        return value

    def operation(self, operator, left, right):
        self.take("integral")
        return self.check_component(operator(left, right), "integral")


def _source_value(text, work):
    work.take("source")
    if type(text) is not str:
        raise _CheckFailure(_INVALID, "source", "expected a reduced rational string")
    numerator, _, denominator = text.partition("/")
    if max(len(numerator.removeprefix("-")), len(denominator)) > work.limits.max_input_digits:
        raise _CheckFailure(_RESOURCE, "source", "source rational exceeds input digit limit")
    if _RATIONAL.fullmatch(text) is None:
        raise _CheckFailure(_INVALID, "source", "expected a reduced rational string")
    value = Fraction(text)
    if rational(value) != text:
        raise _CheckFailure(_INVALID, "source", "expected a reduced rational string")
    return work.check_component(value, "source")


def _goal_interval(supplied, work):
    if type(supplied) is not tuple or len(supplied) != 2:
        raise _CheckFailure(_INVALID, "goal", "expected an exact closed interval pair")
    result = []
    for value in supplied:
        if type(value) is not int and not isinstance(value, Fraction):
            raise _CheckFailure(_INVALID, "goal", "interval endpoints must be int or Fraction")
        work.take("goal")
        checked = work.check_component(value, "goal")
        result.append(Fraction(checked))
    lower, upper = result
    if lower > upper:
        raise _CheckFailure(_INVALID, "goal", "interval endpoints are reversed")
    return lower, upper


def _open_source(source, expected_digest, work):
    if type(expected_digest) is not str or _DIGEST.fullmatch(expected_digest) is None:
        raise _CheckFailure(_INVALID, "source", "expected an independent lowercase SHA-256 pin")
    if type(source) is not bytes:
        raise _CheckFailure(_INVALID, "source", "source must be immutable canonical bytes")
    if len(source) > MAX_WIRE_BYTES:
        raise _CheckFailure(_RESOURCE, "source", "source byte limit exceeded")
    if hashlib.sha256(source).hexdigest() != expected_digest:
        raise _CheckFailure(_REJECTED, "source", "source bytes do not match the independent pin")
    try:
        table = decode_canonical_object(source)
    except (ValueError, TypeError, RecursionError) as exc:
        raise _CheckFailure(_INVALID, "source", "source is not a canonical UTF-8 object") from exc
    if table.keys() != _SOURCE_FIELDS:
        raise _CheckFailure(_INVALID, "source", "unexpected polynomial source fields")
    if table["format"] != _FORMAT or table["coordinate"] != _COORDINATE:
        raise _CheckFailure(_UNSUPPORTED, "source", "unsupported source format or coordinate rule")
    knots, polynomials = table["knots"], table["polynomials"]
    if (
        type(knots) is not list
        or type(polynomials) is not list
        or not polynomials
        or len(knots) != len(polynomials) + 1
    ):
        raise _CheckFailure(_INVALID, "source", "source cells do not cover the declared partition")
    if len(polynomials) > work.limits.max_cells:
        raise _CheckFailure(_RESOURCE, "source", "source cell limit exceeded")
    knots = tuple(_source_value(knot, work) for knot in knots)
    if any(left >= right for left, right in zip(knots, knots[1:])):
        raise _CheckFailure(_INVALID, "source", "source knots must increase strictly")
    cells = []
    for polynomial in polynomials:
        work.take("source")
        if type(polynomial) is not list:
            raise _CheckFailure(_INVALID, "source", "expected an ascending coefficient array")
        if len(polynomial) > work.limits.max_degree + 1:
            raise _CheckFailure(_RESOURCE, "source", "source polynomial degree limit exceeded")
        cells.append(tuple(_source_value(coefficient, work) for coefficient in polynomial))
    return knots, cells


def _primitive(polynomial, coordinate, work):
    value = Fraction(0)
    for degree in reversed(range(len(polynomial))):
        coefficient = work.operation(truediv, polynomial[degree], degree + 1)
        value = work.operation(add, work.operation(mul, value, coordinate), coefficient)
    return work.operation(mul, value, coordinate)


def _integral(knots, cells, window, work):
    lower, upper = window
    total = Fraction(0)
    for left, right, polynomial in zip(knots[:-1], knots[1:], cells, strict=True):
        work.take("integral")
        start, stop = max(lower, left), min(upper, right)
        if start >= stop or not polynomial:
            continue
        width = work.operation(sub, right, left)
        u = work.operation(truediv, work.operation(sub, start, left), width)
        v = work.operation(truediv, work.operation(sub, stop, left), width)
        left_primitive = _primitive(polynomial, u, work)
        right_primitive = _primitive(polynomial, v, work)
        difference = work.operation(sub, right_primitive, left_primitive)
        total = work.operation(add, total, work.operation(mul, width, difference))
    return total


def verify_polynomial_source_integral(
    source: bytes,
    *,
    source_sha256: str,
    window: _Interval,
    enclosure: _Interval,
    limits: SourceIntegralLimits = SourceIntegralLimits(),
) -> SourceIntegralResult:
    """Recompute a finite rational integral and verify its closed enclosure.

    The caller supplies the approved source identity, target window, and
    enclosure separately. The source supplies a complete finite rational
    partition. Each cell polynomial uses u=(x-left)/(right-left) and
    ascending coefficients. Windows beyond the partition are rejected.
    """
    if not isinstance(limits, SourceIntegralLimits):
        raise TypeError("expected SourceIntegralLimits")
    work = _Work(limits)
    try:
        knots, cells = _open_source(source, source_sha256, work)
        requested = _goal_interval(window, work)
        bound = _goal_interval(enclosure, work)
        if not knots[0] <= requested[0] <= requested[1] <= knots[-1]:
            raise _CheckFailure(_REJECTED, "goal", "requested window extends beyond the source partition")
        value = _integral(knots, cells, requested, work)
        if not bound[0] <= value <= bound[1]:
            raise _CheckFailure(_REJECTED, "integral", "exact integral lies outside the claimed enclosure")
    except _CheckFailure as err:
        return SourceIntegralResult(err.status, phase=err.phase, message=str(err))
    return SourceIntegralResult(
        VerificationStatus.ESTABLISHED,
        evidence=VerifiedSourceIntegral(source_sha256, requested, bound, value, work.used),
    )
