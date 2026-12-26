"""One bounded JSON request to the operator-installed native executable."""
import json
import os
from pathlib import Path
import subprocess
import tempfile

from .failures import Code, ToolFailure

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


def native(module, op, args, timeout=18):
    path = Path(os.environ.get("ENCABULATOR_NATIVE", ""))
    if not path.is_absolute() or not path.is_file():
        raise ToolFailure(Code.UNAVAILABLE, "Install the full engine or set ENCABULATOR_NATIVE "
                          "to the absolute binary path")
    data = json.dumps([module, op, args], allow_nan=False, separators=(",", ":")).encode()
    if len(data) > 262144:
        raise ToolFailure(Code.LIMIT, "Native arguments exceed 256 KiB")
    try:
        with tempfile.TemporaryFile() as output:
            result = subprocess.run([str(path)], input=data, stdout=output,
                                    stderr=subprocess.DEVNULL, timeout=timeout, check=False)
            output.seek(0)
            raw = output.read(524289)
    except subprocess.TimeoutExpired as exc:
        raise ToolFailure(Code.TIMEOUT, "Native calculation exceeded its time budget") from exc
    except OSError as exc:
        raise ToolFailure(Code.UNAVAILABLE, "Cannot start native calculation") from exc
    if result.returncode:
        raise ToolFailure(Code.FAILED, "Native calculation failed")
    if len(raw) > 524288:
        raise ToolFailure(Code.LIMIT, "Native calculation exceeded its result budget")
    reply = json.loads(raw)
    if "error" in reply:
        # Legacy executables lack a kind. Never guess capacity from their prose.
        code, stage = _KINDS.get(reply.get("kind"), (Code.FAILED, None))
        raise ToolFailure(code, str(reply["error"]), stage=stage)
    return reply["ok"]
