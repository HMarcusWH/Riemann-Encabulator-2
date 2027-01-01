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


def native_identity():
    """Compare the complete advertised protocol against installed data, including schemas."""
    from hashlib import sha256
    from .bridge import native
    from .registry import ROOT
    data = ROOT / "companions/solver/data"

    def pin(obj):
        raw = json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode() + b"\n"
        return sha256(raw).hexdigest()

    table = json.loads((data / "catalogue.json").read_bytes())
    spec = json.loads((data / "calculus.json").read_bytes())
    expected = dict(version=2, native="0.6.0",
                    modules=["core_ops", "laws", "linear", "profiles", "solver", "composition", "shtuka"],
                    solver=dict(version=2, solver="0.3.0", routes=table["route_count"], goals=table["goal_count"],
                                catalogue_sha256=pin(table), calculus_sha256=pin(spec),
                                composition_sha256=pin(json.loads((data / "composition.json").read_bytes())),
                                roles_sha256=pin(json.loads((data / "calculus_roles.json").read_bytes()))))
    observed = native("runtime", "capabilities", {}, timeout=3)
    if pin(observed) != pin(expected):
        raise ValueError("ENCABULATOR_NATIVE version, catalogue or calculus schema mismatch")
    return expected


def solver_available():
    try:
        native_identity()
        return True
    except (ValueError, KeyError, TypeError, OSError):
        return False


def available(required=None):
    """Probe only the selected backends. None is the installation diagnostic."""
    def node():
        from .proofs import _node
        try:
            major = _node("--version").split(b".")[0]
            return major.startswith(b"v") and int(major[1:]) >= 22
        except ValueError:
            return False

    def binary(key):
        p = Path(os.environ.get("ENCABULATOR_" + key, ""))
        return p.is_absolute() and p.is_file() and os.access(p, os.X_OK)

    path = Path(os.environ.get("ENCABULATOR_SOURCE", ""))

    def source():
        from . import formal
        return path.is_absolute() and all((path / "verification" / name).is_file()
                         for name in (*formal.RECEIPTS, "formal/registry.json"))

    def lean():
        from . import formal
        return path.is_absolute() and binary("LEAN") and formal.ready()

    def research():
        from . import studies
        return (sys.platform.startswith("linux") and path.is_absolute()
                and all((path / name).is_file() for name in studies.required_sources())
                and check("NumPy and SciPy") and check("Node.js 22+")
                and binary("ACCUMULATE") and binary("SPARSE") and find_spec("sympy") is not None)

    def tables():
        from . import studies
        return any(studies.readable_collections().values())

    probes = {"base": lambda: True, "native solver": lambda: check("native"),
              "native": lambda: binary("NATIVE") and solver_available(), "reference": lambda: binary("REFERENCE"),
              "Node.js 22+": node, "ENCABULATOR_VERIFIER": lambda: binary("VERIFIER"),
              "NumPy and SciPy": lambda: all(find_spec(m) is not None for m in ("numpy", "scipy")),
              "source": source, "SymPy or python-flint": lambda: polynomial_provider()[0] is not None,
              "study tables": tables, "lean": lean, "research": research}
    checked = {}

    def check(key):
        if key not in checked:
            checked[key] = probes[key]()
        return checked[key]

    return {key: check(key) for key in probes if required is None or key in required}
