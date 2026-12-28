"""Trusted runtime configuration. No client-supplied paths or shell commands."""
from importlib.util import find_spec
import json
import os
from pathlib import Path
import sys

KEYS = tuple("ENCABULATOR_" + key for key in
             ("NATIVE", "VERIFIER", "ACCUMULATE", "SPARSE", "REFERENCE", "LEAN", "SOURCE"))


# Validated non-path options. Unlike KEYS they never name a file; they are forwarded only to
# the groups that read them.
OPTIONS = {"ENCABULATOR_POLYNOMIAL_PROPOSER": ("algebra", ("", "sympy", "flint"))}


def option_values(group):
    """The validated options a worker of this group receives, or ValueError for a bad value."""
    out = {}
    for key, (owner, allowed) in OPTIONS.items():
        if key in os.environ and owner == group:
            if os.environ[key] not in allowed:
                raise ValueError(f"{key} must be one of {', '.join(repr(a) for a in allowed)}")
            out[key] = os.environ[key]
    return out


def polynomial_provider():
    """(provider or None, reason): the same resolution for readiness and execution.

    Unset or empty is automatic: python-flint, else SymPy. A forced provider is never
    replaced by the other one.
    """
    forced = os.environ.get("ENCABULATOR_POLYNOMIAL_PROPOSER", "")
    if forced not in ("", "flint", "sympy"):
        return None, "invalid"
    if forced:
        return (forced, "forced") if find_spec(forced) is not None else (None, f"{forced} forced but not installed")
    for name in ("flint", "sympy"):
        if find_spec(name) is not None:
            return name, "automatic"
    return None, "neither python-flint nor SymPy is installed"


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


def solver_available():
    from .bridge import native
    try:
        cap = native("solver", "capabilities", {}, timeout=2)
        return cap == {"version":1,"routes":52,"goals":39} and all(type(x) is int for x in cap.values())
    except (ValueError, KeyError, TypeError, OSError):
        return False


def available():
    from . import formal, studies  # noqa: F811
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
    solver = binary("NATIVE") and solver_available()
    return {"base": True, "native solver": solver, "native": binary("NATIVE"), "reference": binary("REFERENCE"),
            "Node.js 22+": node, "ENCABULATOR_VERIFIER": binary("VERIFIER"),
            "NumPy and SciPy": stability, "source": receipts,
            "SymPy or python-flint": polynomial_provider()[0] is not None,
            "study tables": any(studies.readable_collections().values()),
            "lean": source and binary("LEAN") and formal.ready(),
            "research": sys.platform.startswith("linux") and research and stability and node and binary("ACCUMULATE")
                        and binary("SPARSE") and find_spec("sympy") is not None}
