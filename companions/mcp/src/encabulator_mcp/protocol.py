"""MCP JSON-RPC binding for per-request metadata and legacy initialization."""
import base64
import binascii
import json
import math
import re

from .service import CAPABILITIES, INFO, INSTRUCTIONS, RPCError
from .worker import REQUEST_LIMIT

MODERN = "2026-07-28"
LEGACY = ("2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05")
VERSIONS = [MODERN, *LEGACY]
PREFIX = "io.modelcontextprotocol/"
VERSION = PREFIX + "protocolVersion"


class InvalidEnvelope(RPCError):
    """Keep the request ID when the JSON decoded but its envelope was invalid."""
    def __init__(self, message):
        super().__init__(-32600, "Invalid JSON-RPC request")
        key = message.get("id") if type(message) is dict else None
        self.request_id = key if type(key) in (str, int) else None


def failure(error, request_id=None):
    if isinstance(error, InvalidEnvelope):
        request_id = error.request_id
    response = {"jsonrpc": "2.0", "error": error.error}
    if request_id is not None:
        response["id"] = request_id
    return response


def unique(items):
    result = dict(items)
    if len(result) != len(items):
        raise ValueError("Duplicate JSON keys")
    return result


def finite(token):
    result = float(token)
    if not math.isfinite(result):
        raise ValueError("Non-finite number")
    return result


def parse(raw):
    if len(raw) > REQUEST_LIMIT:
        raise RPCError(-32600, "Message exceeds 256 KiB", status=413)
    try:
        message = json.loads(raw.decode("utf-8"), object_pairs_hook=unique,
                             parse_constant=finite, parse_float=finite)
        # Reject unpaired Unicode surrogates, including those in IDs.
        json.dumps(message, ensure_ascii=False).encode("utf-8")
    except (ValueError, RecursionError):
        raise RPCError(-32700, "Invalid JSON") from None
    if (type(message) is not dict or message.get("jsonrpc") != "2.0"
            or type(message.get("method")) is not str
            or not message["method"] or "result" in message or "error" in message
            or ("id" in message and type(message["id"]) not in (str, int))):
        raise InvalidEnvelope(message)
    return message


def valid_info(obj):
    return isinstance(obj, dict) and all(isinstance(obj.get(k), str) for k in ("name", "version"))


def unsupported(version):
    return RPCError(-32022, "Unsupported protocol version",
                    {"supported": VERSIONS, "requested": version})


def decode_name(value):
    if value.startswith("=?base64?") and value.endswith("?="):
        try:
            return base64.b64decode(value[9:-2], validate=True).decode("utf-8")
        except (ValueError, binascii.Error):
            raise RPCError(-32020, "Malformed MCP name header") from None
    return value


def check_headers(headers, method, params, version, modern):
    wire = headers.get("mcp-protocol-version")
    named = {"tools/call": "name", "prompts/get": "name", "resources/read": "uri"}
    route = headers.get("mcp-method")
    name = headers.get("mcp-name")
    # Validate the wire representation first. Mcp-Name can represent Unicode
    # or surrounding whitespace only via the UTF-8 Base64 sentinel.
    for value in (wire, route, name):
        if value is not None and (value != value.strip(" \t") or
                                  not re.fullmatch(r"[\x20-\x7e\t]+", value)):
            raise RPCError(-32020, "Malformed MCP header")
    if modern or (wire is not None and wire not in LEGACY):
        if wire is None or wire != version:
            if wire and wire not in VERSIONS and version is None:
                raise unsupported(wire)
            raise RPCError(-32020, "MCP version header and body must match")
    if (modern or route is not None) and route != method:
        raise RPCError(-32020, "MCP method header and body must match")
    if method in named and (modern or name is not None):
        if name is None or decode_name(name) != params.get(named[method]):
            raise RPCError(-32020, "MCP name header and body must match")
    elif name is not None:
        raise RPCError(-32020, "Unexpected MCP name header")


class Protocol:
    def __init__(self, service):
        self.service = service
        self.initialized = False

    async def handle(self, msg, headers=None):
        notification = "id" not in msg
        method = msg["method"]
        try:
            params = msg.get("params", {})
            if type(params) is not dict or type(params.get("_meta", {})) is not dict:
                raise RPCError(-32602, "Expected params and _meta objects")
            meta = params.get("_meta", {})
            version = meta.get(VERSION)
            modern = (VERSION in meta or method == "server/discover" or
                      (headers is not None and headers.get("mcp-protocol-version") == MODERN))
            if headers is not None:
                check_headers(headers, method, params, version, modern)
            if modern:
                if not isinstance(version, str) or not isinstance(meta.get(PREFIX + "clientCapabilities"), dict):
                    raise RPCError(-32602, "Provide protocolVersion and clientCapabilities in _meta")
                if PREFIX + "clientInfo" in meta and not valid_info(meta[PREFIX + "clientInfo"]):
                    raise RPCError(-32602, "Invalid clientInfo")
            if modern and version != MODERN:
                raise unsupported(version)
            if notification:
                return None, 202
            if method == "initialize" and not modern:
                requested = params.get("protocolVersion")
                if (not isinstance(requested, str) or not isinstance(params.get("capabilities"), dict)
                        or not valid_info(params.get("clientInfo"))):
                    raise RPCError(-32602, "Invalid initialize parameters")
                self.initialized = True
                result = {"protocolVersion": requested if requested in LEGACY else LEGACY[0],
                          "serverInfo": INFO, "capabilities": CAPABILITIES,
                          "instructions": INSTRUCTIONS}
            elif method == "server/discover":
                result = {"supportedVersions": VERSIONS, "capabilities": CAPABILITIES,
                          "instructions": INSTRUCTIONS}
            else:
                if headers is None and not modern and not self.initialized and method != "ping":
                    raise RPCError(-32600, "Initialize first or provide per-request MCP metadata")
                result = await self.service.dispatch(method, params)
            if modern:
                result.update(resultType="complete", _meta={PREFIX + "serverInfo": INFO})
            return {"jsonrpc": "2.0", "id": msg["id"], "result": result}, 200
        except RPCError as exc:
            err = exc
        except Exception:
            err = RPCError(-32603, "Internal error", status=500)
        if notification:
            return None, err.status
        return failure(err, msg["id"]), err.status
