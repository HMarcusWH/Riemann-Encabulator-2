"""Transport limits and exact encoded sizes, shared by the worker and the tools (issue #52, U3).

Dependency-free, so tool modules can size their replies without importing the worker. The
size of an artifact is the UTF-8 length of the actual next invocation or response, with
the worker's compact encoding. Equality with a limit fits; one byte more does not.
"""
import json
import math

REQUEST_LIMIT = 256 * 1024   # a whole worker request: [tool, arguments]
RESULT_LIMIT = 512 * 1024    # a whole worker response: {"ok": result}
DETAIL_LIMIT = 384 * 1024    # an optional inline artifact
OFFLINE_ROUTE = "python -m encabulator_mcp.linear_export --request REQUEST.json --out NEW_DIR"


def encode(value):
    return json.dumps(value, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode()


def _unique(items):
    result = dict(items)
    if len(result) != len(items):
        raise ValueError("Duplicate JSON keys")
    return result


def _finite(token):
    result = float(token)
    if not math.isfinite(result):
        raise ValueError("Non-finite number")
    return result


def decode(raw):
    """Unambiguous UTF-8 JSON across the client, worker and native boundaries."""
    value = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique,
                       parse_constant=_finite, parse_float=_finite)
    # Reject unpaired Unicode surrogates, including those in IDs.
    encode(value)
    return value


def call_bytes(tool, arguments):
    """Encoded size of the worker request that would replay an artifact."""
    return len(encode([tool, arguments]))


def result_bytes(result):
    return len(encode({"ok": result}))


def offline(reason, size, limit, route=OFFLINE_ROUTE):
    """A delivery record for an artifact left out of the reply; its digest stays in the result."""
    return {"status": "offline", "reason": reason, "bytes": size, "limit": limit, "route": route}


def fit_result(result, optional):
    """Remove optional artifacts, in order, until the whole response fits RESULT_LIMIT.

    `optional` lists (path, delivery_key) pairs: path is a tuple of keys to the artifact and
    delivery_key names where to record its omission. Returns the result. Raises ValueError
    when even the required summary does not fit.
    """
    for path, key in optional:
        size = result_bytes(result)
        if size <= RESULT_LIMIT:
            return result
        holder = result
        for part in path[:-1]:
            holder = holder.get(part, {}) if isinstance(holder, dict) else {}
        if isinstance(holder, dict) and path[-1] in holder:
            del holder[path[-1]]
            target = result
            for part in key[:-1]:
                target = target.setdefault(part, {})
            target[key[-1]] = offline("result_limit", size, RESULT_LIMIT)
    if result_bytes(result) > RESULT_LIMIT:
        raise ValueError("the required summary exceeds the result limit")
    return result
