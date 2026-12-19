"""Static inventory and bounded calls to the packaged JavaScript domains."""

from functools import lru_cache
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Annotated, Any

from pydantic import Field, StrictStr

from .composition import Runs, _write_weights
from .proofs import _node
from .failures import Code, ToolFailure
from .registry import ROOT, tool
from .worker import REQUEST_LIMIT, RESULT_LIMIT, encode

Domain = Annotated[StrictStr, Field(pattern=r"^[a-z][a-z-]{0,47}$")]
Operation = Annotated[StrictStr, Field(pattern=r"^[a-z][a-zA-Z0-9]{0,63}$")]
Arguments = Annotated[list[Any], Field(max_length=8)]
_RUNTIME = ROOT / "companions/proof-runtime"
_ADAPTER = Path(__file__).with_suffix(".mjs")
# The JavaScript adapter also checks the chosen function against this exact manifest.
_MANIFEST = json.loads(_ADAPTER.with_suffix(".json").read_bytes())
_EXAMPLES = json.loads(_ADAPTER.with_name("domain_examples.json").read_bytes())


@tool
def domain_catalog(domain: Domain | None = None) -> dict[str, Any]:
    """List the public exact JavaScript operations by domain, with positional
    argument names. A trailing ? marks an optional argument. Choose one domain
    for runnable domain_call arguments. No JavaScript runtime needed to browse.
    """
    if domain is not None and domain not in _MANIFEST:
        raise ToolFailure(Code.INVALID, "Unknown domain. Read domain_catalog for supported names.")
    selected = _MANIFEST if domain is None else {domain: _MANIFEST[domain]}
    out = {"domains": selected, "count": sum(map(len, selected.values()))}
    if domain is not None:
        out["example"] = {"domain": domain, **_EXAMPLES[domain]}
    return out


def _validate(value, depth=0):
    if depth > 64:
        raise ToolFailure(Code.INVALID, "Domain input nested too deeply")
    if type(value) is list:
        for item in value:
            _validate(item, depth + 1)
    elif type(value) is dict:
        for name, child in value.items():
            if type(name) is not str or name in {"__proto__", "prototype", "constructor", "weightsFile"}:
                raise ToolFailure(Code.INVALID, "Reserved domain field")
            _validate(child, depth + 1)
    elif type(value) is int:
        if abs(value) >= 2**53:
            raise ToolFailure(Code.INVALID, "Use exact strings for integers outside the safe JavaScript range")
    elif type(value) not in (str, bool, type(None)):
        raise ToolFailure(Code.INVALID, "Use JSON integers and canonical rational strings")


@lru_cache(maxsize=1)
def _check_node():
    version = _node("--version").strip().split(b".")[0]
    if not version.startswith(b"v") or not version[1:].isdigit() or int(version[1:]) < 22:
        raise ToolFailure(Code.UNAVAILABLE, "Install Node.js 22+ on the server PATH for domain calls")


def _run(request, path=None):
    data = encode(request)
    if len(data) > REQUEST_LIMIT:
        raise ToolFailure(Code.LIMIT, "Domain arguments exceed 256 KiB")
    _check_node()
    command = ["--jitless", "--max-old-space-size=96", str(_ADAPTER), str(_RUNTIME)]
    if path is not None:
        command.append(str(path))
    raw = _node(*command, data=data)
    if len(raw) > RESULT_LIMIT:
        raise ToolFailure(Code.LIMIT, "Domain result exceeds 512 KiB")
    reply = json.loads(raw)
    if "error" in reply:
        code = Code.LIMIT if reply.get("kind") == "resource_limit" else Code.FAILED
        raise ToolFailure(code, reply["error"])
    return {"domain": request["domain"], "operation": request["operation"], "result": reply["result"]}


@tool
def domain_call(domain: Domain, operation: Operation, args: Arguments,
                weight_runs: Runs | None = None) -> dict[str, Any]:
    """Run one operation listed by domain_catalog. Supply positional args in order,
    reduced rational strings and safe integer indices. Inspect result, including
    false or open outcomes. For dense word operations supply [count, rational] runs
    separately. No client file paths or code are evaluated.
    """
    signature = _MANIFEST.get(domain, {}).get(operation)
    if signature is None:
        raise ToolFailure(Code.INVALID, "Unknown domain operation. See domain_catalog.")
    required = sum(not name.endswith("?") for name in signature)
    if type(args) is not list or not required <= len(args) <= len(signature):
        raise ToolFailure(Code.INVALID, f"Expected positional args {signature}")
    _validate(args)
    request = {"domain": domain, "operation": operation, "args": args}
    if weight_runs is None:
        if operation == "readStream":
            raise ToolFailure(Code.INVALID, "readStream requires weight_runs")
        return _run(request)
    if operation not in {"evaluateWordSum", "verifyWordSum", "readStream"}:
        raise ToolFailure(Code.INVALID, "weight_runs requires a dense word operation")
    with TemporaryDirectory() as directory:
        path = Path(directory) / "weights"
        request["stream"] = _write_weights(path, weight_runs)
        return _run(request, path)


EXAMPLES = {
    "domain_catalog": {"domain": "algebra"},
    "domain_call": {"domain": "finite", **_EXAMPLES["finite"]},
}
OPTIONAL = {"domain_call": "Node.js 22+"}
