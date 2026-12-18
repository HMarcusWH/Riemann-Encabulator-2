"""One bounded JSON request to the operator-installed native executable."""
import json
import os
from pathlib import Path
import subprocess
import tempfile


def native(module, op, args):
    path = Path(os.environ.get("ENCABULATOR_NATIVE", ""))
    if not path.is_absolute() or not path.is_file():
        raise ValueError("Install the full engine or set ENCABULATOR_NATIVE to the absolute binary path")
    data = json.dumps([module, op, args], allow_nan=False, separators=(",", ":")).encode()
    if len(data) > 262144:
        raise ValueError("Native arguments exceed 256 KiB")
    try:
        with tempfile.TemporaryFile() as output:
            result = subprocess.run([str(path)], input=data, stdout=output,
                                    stderr=subprocess.DEVNULL, timeout=18, check=False)
            output.seek(0)
            raw = output.read(524289)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise ValueError("Native calculation failed or exceeded its time budget") from exc
    if result.returncode or len(raw) > 524288:
        raise ValueError("Native calculation failed or exceeded its result budget")
    reply = json.loads(raw)
    if "error" in reply:
        raise ValueError(str(reply["error"])[:320])
    return reply["ok"]
