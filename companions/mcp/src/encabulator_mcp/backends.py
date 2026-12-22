"""Trusted runtime configuration. No client-supplied paths or shell commands."""
from importlib.util import find_spec
import json
import os
from pathlib import Path
import sys

KEYS = tuple("ENCABULATOR_" + key for key in
             ("NATIVE", "VERIFIER", "ACCUMULATE", "SPARSE", "REFERENCE", "LEAN", "SOURCE"))


def configure():
    # The installer owns this private venv. Never search the caller's working directory.
    path = Path(sys.prefix) / "encabulator.json"
    if sys.prefix == sys.base_prefix or not path.is_file():
        return
    config = json.loads(path.read_bytes())
    for key in KEYS:
        if not Path(config[key]).is_absolute():
            raise SystemExit(f"Invalid installation setting {key}")
        os.environ[key] = config[key]
    node = Path(config["node"])
    if not node.is_absolute():
        raise SystemExit("Invalid installation setting for Node")
    os.environ["PATH"] = str(node.parent) + os.pathsep + os.environ.get("PATH", "")


def available():
    from . import formal, studies
    from .proofs import _node
    try:
        major = _node("--version").split(b".")[0]
        node = major.startswith(b"v") and int(major[1:]) >= 22
    except ValueError:
        node = False

    def binary(key):
        p = Path(os.environ.get("ENCABULATOR_" + key, ""))
        return p.is_absolute() and p.is_file() and os.access(p, os.X_OK)

    path = Path(os.environ.get("ENCABULATOR_SOURCE", ""))
    source = path.is_absolute()
    receipts = source and all((path / "verification" / name).is_file()
                              for name in (*formal.RECEIPTS, "formal/registry.json"))
    research = source and all((path / name).is_file() for name in studies.required_sources())
    stability = all(
        find_spec(m) is not None for m in ("numpy", "scipy"))
    return {"base": True, "native": binary("NATIVE"), "reference": binary("REFERENCE"),
            "Node.js 22+": node, "ENCABULATOR_VERIFIER": binary("VERIFIER"),
            "NumPy and SciPy": stability, "source": receipts,
            "SymPy or python-flint": find_spec("flint") is not None or find_spec("sympy") is not None,
            "lean": source and binary("LEAN") and formal.ready(),
            "research": sys.platform.startswith("linux") and research and stability and node and binary("ACCUMULATE")
                        and binary("SPARSE") and find_spec("sympy") is not None}
