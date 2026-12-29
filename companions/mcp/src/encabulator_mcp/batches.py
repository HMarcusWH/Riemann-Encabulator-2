"""Small independent calls in one isolated worker. No state survives the call."""
from contextvars import ContextVar
from functools import wraps
from hashlib import sha256
import json
from typing import Annotated, Any

from pydantic import BaseModel, ConfigDict, Field, RootModel, ValidationError

from .failures import Code, ToolFailure
from .limits import REQUEST_LIMIT, RESULT_LIMIT, call_bytes, encode

MAX_BATCH = 8
_context = ContextVar("batch_context", default=None)


def shared_import(loader):
    """Reuse installed code only. Every item has its own goals and replay session."""
    @wraps(loader)
    def load():
        cache = _context.get()
        if cache is None:
            return loader()
        if loader not in cache:
            cache[loader] = loader()
        return cache[loader]
    return load


def checker_imports():
    cache = _context.get()
    return None if cache is None else cache.setdefault("checkers", {})


def proposal_cache():
    cache = _context.get()
    return None if cache is None else cache.setdefault("proposals", {})


class Envelope(BaseModel):
    # Item validation happens inside the loop so one malformed objective or
    # parent list cannot suppress a neighbouring receipt.
    model_config = ConfigDict(extra="forbid", strict=True)
    batch: Annotated[list[Any], Field(min_length=1, max_length=MAX_BATCH)]


def input_model(single):
    class Arguments(RootModel[single | Envelope]):
        @classmethod
        def model_json_schema(cls, **kwargs):
            # Keep MCP's top-level object and the original single-call fields.
            schema = single.model_json_schema(**kwargs)
            item = {k: v for k, v in schema.items() if k != "$defs"}
            schema["properties"] = dict(schema["properties"], batch={
                "type": "array", "items": item, "minItems": 1, "maxItems": MAX_BATCH,
            })
            schema["oneOf"] = [
                {"required": schema.pop("required"), "not": {"required": ["batch"]}},
                {"required": ["batch"], "maxProperties": 1},
            ]
            return schema

    return Arguments


def _canonical(item):
    return json.dumps(item, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode() + b"\n"


def _subject(name, args):
    if name == "goal_solve":
        return _canonical(args["goal"])
    if name == "shtuka":
        return _canonical({"operation": args.get("operation"), "data": args.get("data")})
    # Node order is significant even when two cases have the same set of adapters.
    return _canonical([(node["adapter"], node["goal"]) for node in args["nodes"]])


def _batch(fn, items):
    from .registry import single_model

    name = fn.__name__
    if call_bytes(name, {"batch": items}) > REQUEST_LIMIT:
        raise ToolFailure(Code.LIMIT, "Batch exceeds the worker request limit")
    groups, rows = {}, []
    model = single_model(name)
    for i, item in enumerate(items):
        row = dict(index=i, request_sha256=sha256(_canonical(item)).hexdigest())
        rows.append(row)
        try:
            args = model.model_validate(item, strict=True).model_dump()
        except ValidationError as exc:
            issue = exc.errors(include_input=False, include_context=False)[0]
            row["failure"] = ToolFailure(Code.INVALID, issue["msg"]).result(name, item)["structuredContent"]
            continue
        groups.setdefault(_subject(name, args), []).append((row, args))

    # Reserve each item a share, including failures and envelope overhead.
    share = (RESULT_LIMIT - 512) // len(rows) - 256
    for group in groups.values():
        for row, args in group:
            try:
                result = fn(**args)
                if name != "shtuka" and len(encode(result)) > share:
                    raise ToolFailure(Code.LIMIT, "Result exceeds its batch share. Submit this item individually.")
                row["result"] = result
                continue
            except ToolFailure as exc:
                error = exc
            except (MemoryError, RecursionError, OverflowError):
                error = ToolFailure(Code.LIMIT, "Item capacity exhausted")
            except (ImportError, OSError):
                error = ToolFailure(Code.UNAVAILABLE, "Required provider unavailable")
            except (KeyError, TypeError, ValueError, ArithmeticError, IndexError, AttributeError):
                error = ToolFailure(Code.INVALID, "Invalid item")
            row["failure"] = error.result(name, args)["structuredContent"]
    batch = dict(kind="batch", tool=name, items=rows)
    if name == "shtuka" and len(encode({"ok":batch})) > RESULT_LIMIT:
        # Keep complete evidence together. Defer whole items, preserving the
        # input order and index so clients can submit the listed sub-batches.
        deferred, groups = [], []
        for row in sorted(rows,key=lambda x:(len(encode(x)),x["index"]),reverse=True):
            if "result" not in row:
                continue
            old = row.copy()
            size = len(encode(old))
            failure = ToolFailure(Code.LIMIT, f"Batch output limit. Retry index {row['index']} in a smaller batch.",
                                  stage="batch_output").result(name, items[row["index"]])["structuredContent"]
            if size <= len(encode(failure)) + 128:
                continue
            del row["result"]
            row["failure"] = failure
            deferred.append((old["index"], size))
            if len(encode({"ok":batch})) <= RESULT_LIMIT - 512:
                break
        used = RESULT_LIMIT
        for index, size in sorted(deferred):
            if used + size + 1 > RESULT_LIMIT - 512:
                groups.append([])
                used = 0
            groups[-1].append(index)
            used += size + 1
        batch["retry_batches"] = groups
    return batch


def batched(fn):
    @wraps(fn)
    def dispatch(*args, **kwargs):
        if "batch" not in kwargs:
            return fn(*args, **kwargs)
        if args:
            raise ToolFailure(Code.INVALID, "Use either one request or a batch")
        items = Envelope.model_validate(kwargs, strict=True).batch
        token = _context.set({})
        try:
            return _batch(fn, items)
        finally:
            _context.reset(token)

    dispatch.accepts_batch = True
    return dispatch
