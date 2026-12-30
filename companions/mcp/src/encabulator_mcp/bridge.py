"""One bounded JSON request to the operator-installed native executable."""
from functools import lru_cache
import os
from pathlib import Path
import subprocess
import tempfile

from .failures import Code, ToolFailure
from .limits import REQUEST_LIMIT, RESULT_LIMIT, decode, encode

_KINDS = {
    "inconclusive": (Code.CAPACITY, "minor_bounds"),
    "capacity_input": (Code.CAPACITY, "input"),
    "capacity_arithmetic": (Code.CAPACITY, "arithmetic"),
    "capacity_elimination": (Code.CAPACITY, "elimination"),
    "capacity_independent_rank": (Code.CAPACITY, "independent_rank"),
    "invalid_input": (Code.INVALID, None),
    "resource_limit": (Code.LIMIT, None),
    "certificate_rejected": (Code.REJECTED, None),
}


def _identity(path):
    stat = path.stat()
    return path, stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns


@lru_cache(maxsize=1)
def _negotiate(binary, catalogues):
    # A worker may construct many leaves for the same call. Cache only a
    # successful probe for the exact executable and installed catalogue files.
    from .backends import native_identity
    native_identity()


def _require_matching_pair(path, module):
    if module not in ("solver", "composition"):
        return
    from .registry import ROOT
    data = ROOT / "companions/solver/data"
    try:
        _negotiate(_identity(path), tuple(_identity(data / file) for file in
                   ("catalogue.json", "calculus.json", "composition.json", "calculus_roles.json")))
    except (ValueError, KeyError, TypeError, OSError) as exc:
        raise ToolFailure(Code.UNAVAILABLE, "Install the worker matching this solver and composition catalogue") from exc


def native(module, op, args, timeout=18):
    path = Path(os.environ.get("ENCABULATOR_NATIVE", ""))
    if not path.is_absolute() or not path.is_file():
        raise ToolFailure(Code.UNAVAILABLE, "Install the full engine or set ENCABULATOR_NATIVE "
                          "to the absolute binary path")
    # The versioned tag also makes pre-negotiation clients fail closed at the
    # worker. It is included in the size check on the complete native message.
    tag = module + "/2" if module in ("solver", "composition") else module
    data = encode([tag, op, args])
    if len(data) > REQUEST_LIMIT:
        raise ToolFailure(Code.LIMIT, "Native arguments exceed 256 KiB")
    _require_matching_pair(path, module)
    try:
        with tempfile.TemporaryFile() as output:
            result = subprocess.run([str(path)], input=data, stdout=output,
                                    stderr=subprocess.DEVNULL, timeout=timeout, check=False)
            output.seek(0)
            raw = output.read(RESULT_LIMIT + 1)
    except subprocess.TimeoutExpired as exc:
        raise ToolFailure(Code.TIMEOUT, "Native calculation exceeded its time budget") from exc
    except OSError as exc:
        raise ToolFailure(Code.UNAVAILABLE, "Cannot start native calculation") from exc
    if result.returncode:
        raise ToolFailure(Code.FAILED, "Native calculation failed")
    if len(raw) > RESULT_LIMIT:
        raise ToolFailure(Code.LIMIT, "Native calculation exceeded its result budget")
    try:
        reply = decode(raw)
    except (ValueError, RecursionError):
        raise ToolFailure(Code.FAILED, "Invalid native reply") from None
    if isinstance(reply, dict) and set(reply) == {"ok"} and isinstance(reply["ok"], dict):
        return reply["ok"]
    if (isinstance(reply, dict) and set(reply) <= {"error", "kind"}
            and isinstance(reply.get("error"), str) and isinstance(reply.get("kind", ""), str)):
        # Legacy executables lack a kind. Never guess capacity from their prose.
        code, stage = _KINDS.get(reply.get("kind"), (Code.FAILED, None))
        raise ToolFailure(code, reply["error"], stage=stage)
    # In particular, never accept capacity advice from a mixed success/error reply.
    raise ToolFailure(Code.FAILED, "Invalid native reply")
