"""Transport limits and exact encoded sizes, shared by the worker and the tools (issue #52, U3).

Dependency-free, so tool modules can size their replies without importing the worker. The
size of an artifact is the UTF-8 length of the actual next invocation or response, with
the worker's compact encoding. Equality with a limit fits; one byte more does not.
"""
import json
import math

MODERN = "2026-07-28"
PREFIX = "io.modelcontextprotocol/"
VERSION = PREFIX + "protocolVersion"
CAPABILITIES_KEY = PREFIX + "clientCapabilities"
MESSAGE_LIMIT = 256 * 1024   # complete HTTP JSON body or stdio line before its delimiter
CLIENT_RESERVE = 1024        # extra client metadata, id growth or whitespace for the next call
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


def _frame(tool, arguments, modern, request_id, metadata):
    if (type(tool) is not str or not tool or type(arguments) is not dict or
            type(request_id) not in (int, str) or type(modern) is not bool or
            (metadata is not None and type(metadata) is not dict)):
        raise ValueError("Invalid MCP call envelope")
    params = {"name": tool, "arguments": arguments}
    meta = dict(metadata or {})
    if modern:
        if meta.setdefault(VERSION, MODERN) != MODERN or type(meta.setdefault(CAPABILITIES_KEY, {})) is not dict:
            raise ValueError("Invalid modern protocol metadata")
        if PREFIX + "clientInfo" in meta:
            info = meta[PREFIX + "clientInfo"]
            if type(info) is not dict or any(type(info.get(k)) is not str for k in ("name", "version")):
                raise ValueError("Invalid modern clientInfo")
    elif any(key in meta for key in (VERSION, CAPABILITIES_KEY, PREFIX + "clientInfo")):
        raise ValueError("Legacy calls cannot set per-request protocol metadata")
    if meta or metadata is not None:
        params["_meta"] = meta
    return encode({"jsonrpc": "2.0", "id": request_id, "method": "tools/call", "params": params})


def check_message(raw):
    """Check the final serialized JSON body, before HTTP headers or a stdio line ending."""
    if type(raw) is not bytes:
        raise TypeError("Pass exact UTF-8 bytes")
    if len(raw) > MESSAGE_LIMIT:
        raise ValueError("MCP body exceeds 256 KiB. Use the offline route without truncating evidence.")
    return raw


def client_call(tool, arguments, *, modern=True, request_id=0, metadata=None):
    """Return size-checked JSON-RPC bytes. Send verbatim, without further serialization."""
    raw = _frame(tool, arguments, modern, request_id, metadata)
    if call_bytes(tool, arguments) > REQUEST_LIMIT:
        raise ValueError("Worker input too large. Use the offline route without truncating evidence.")
    return check_message(raw)


def replay_budget(tool, arguments, worker_limit=None):
    """Measure worker and JSON-RPC separately. Only delivery reserves client headroom.

    Both templates use numeric id 0. Compute their exact lengths by replacing
    the empty argument object, avoiding repeated encoding of a large proof.
    A custom cap can reduce the worker budget but never enlarge it.
    """
    cap = REQUEST_LIMIT if worker_limit is None else min(REQUEST_LIMIT, worker_limit)
    worker = call_bytes(tool, arguments)
    extra = worker - call_bytes(tool, {})
    legacy = len(_frame(tool, {}, False, 0, None)) + extra
    modern = len(_frame(tool, {}, True, 0, None)) + extra
    largest = max(legacy, modern)
    sizes = dict(tool=tool, worker_bytes=worker, worker_limit=cap, legacy_bytes=legacy,
                 modern_bytes=modern, message_limit=MESSAGE_LIMIT, reserve_bytes=CLIENT_RESERVE,
                 max_extra_bytes=max(0, MESSAGE_LIMIT - largest))
    if worker > cap:
        return sizes, ("request_limit", worker, cap)
    if largest > MESSAGE_LIMIT - CLIENT_RESERVE:
        return sizes, ("client_limit", largest, MESSAGE_LIMIT - CLIENT_RESERVE)
    return sizes, None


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
