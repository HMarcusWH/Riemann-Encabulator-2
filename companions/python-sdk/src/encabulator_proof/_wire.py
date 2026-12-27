"""Canonical UTF-8 bytes for the standalone verifier's exact JSON wire."""

import hashlib
import json
from decimal import Decimal
from fractions import Fraction


MAX_WIRE_BYTES = 1_048_576
_MAX_METADATA_INTEGER = 9_007_199_254_740_991
_MAX_DEPTH = 12
_MAX_NODES = 131_072
_MAX_COMPONENT_BITS = 16_384


def _component(value: int) -> str:
    if value.bit_length() > _MAX_COMPONENT_BITS:
        raise ValueError("rational component exceeds the verifier bit ceiling")
    # A proof result can have 4,933 digits. Decimal(int) is exact regardless
    # of context precision and leaves Python's global digit guard untouched.
    # Up through 2,048 bits even the minimum active guard permits str(int).
    return str(value) if value.bit_length() <= 2048 else str(Decimal(value))


def rational(value: int | Fraction) -> str:
    """Return one reduced rational string from exact Python arithmetic."""
    if type(value) is int:
        return _component(value)
    if isinstance(value, Fraction):
        numerator = _component(value.numerator)
        if value.denominator == 1:
            return numerator
        return f"{numerator}/{_component(value.denominator)}"
    raise TypeError("expected int or Fraction for an exact rational")


def canonical_bytes(value: object) -> bytes:
    """Encode an exact tree with sorted keys, two-space indentation and one LF.

    Fractions become reduced strings. Ordinary JSON integers are reserved
    for bounded wire metadata. Use rational(value) for mathematical integers.
    """
    nodes = 0

    def normalize(item, depth):
        nonlocal nodes
        nodes += 1
        if depth > _MAX_DEPTH or nodes > _MAX_NODES:
            raise ValueError("JSON shape exceeds the verifier wire ceiling")
        if item is None or type(item) is str:
            return item
        if isinstance(item, Fraction):
            return rational(item)
        if type(item) is int:
            if abs(item) > _MAX_METADATA_INTEGER:
                raise ValueError("wire metadata integer exceeds the safe range")
            return item
        if type(item) is dict:
            if any(type(key) is not str for key in item):
                raise TypeError("wire object keys must be strings")
            return {key: normalize(child, depth + 1) for key, child in item.items()}
        if type(item) in (list, tuple):
            return [normalize(child, depth + 1) for child in item]
        raise TypeError("unsupported exact wire value")

    out = (
        json.dumps(
            normalize(value, 0), ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False
        )
        + "\n"
    ).encode("utf-8")
    if len(out) > MAX_WIRE_BYTES:
        raise ValueError("encoded bytes exceed the verifier wire ceiling")
    return out


def _forbid_number(value):
    raise ValueError(f"noninteger JSON number in verifier output: {value[:48]}")


def _metadata_integer(value):
    if len(value) > 17:
        raise ValueError("wire metadata integer exceeds the safe range")
    parsed = int(value)
    if abs(parsed) > _MAX_METADATA_INTEGER:
        raise ValueError("wire metadata integer exceeds the safe range")
    return parsed


def decode_canonical_object(data: bytes) -> dict:
    """Accept an exact JSON object only when its byte representation is canonical."""
    if len(data) > MAX_WIRE_BYTES:
        raise ValueError("verifier output exceeds the wire ceiling")
    parsed = json.loads(
        data.decode("utf-8"),
        parse_int=_metadata_integer,
        parse_float=_forbid_number,
        parse_constant=_forbid_number,
    )
    if type(parsed) is not dict or canonical_bytes(parsed) != data:
        raise ValueError("expected a canonical JSON object")
    return parsed


def filter_goal(problem: bytes, *, value: int | Fraction) -> bytes:
    """Bind the caller's canonical matrix problem and requested minimum.

    Retain the problem before search. This constructor only checks framing.
    The verifier checks the actual entries, bounds, and witness.
    """
    return canonical_bytes({
        "type": "positiveRealFilterOptimum",
        "problemSha256": _filter_digest(problem),
        "value": rational(value),
    })


def filter_bounds_goal(problem: bytes, *, lower: int | Fraction, upper: int | Fraction) -> bytes:
    """Bind the caller's problem and both rational endpoints, including equality."""
    lo, hi = rational(lower), rational(upper)
    if not 0 <= lower <= upper:
        raise ValueError("expected nonnegative ordered bounds")
    return canonical_bytes({
        "type": "positiveRealFilterBoundsV1",
        "problemSha256": _filter_digest(problem),
        "lower": lo,
        "upper": hi,
    })


def _filter_digest(problem: bytes) -> str:
    if type(problem) is not bytes:
        raise TypeError("expected canonical filter problem bytes")
    data = decode_canonical_object(problem)
    if (data.keys() != {"kind", "columns", "rows", "rowMajor", "signs"}
            or data["kind"] != "positiveRealHingeV1"
            or data["signs"] not in (["-1"], ["1"], ["-1", "1"])
            or type(data["rows"]) is not int or not 1 <= data["rows"] <= 4096
            or type(data["columns"]) is not int or not 1 <= data["columns"] <= 24
            or type(data["rowMajor"]) is not list
            or len(data["rowMajor"]) != data["rows"] * data["columns"]
            or any(type(entry) is not str for entry in data["rowMajor"])):
        raise ValueError("invalid positive-real filter problem")
    return hashlib.sha256(problem).hexdigest()
