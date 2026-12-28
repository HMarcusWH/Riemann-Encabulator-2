"""Build the tool catalogue from the same functions used in workers."""
from functools import lru_cache
import importlib
import inspect
from pathlib import Path
from typing import get_type_hints

from pydantic import ConfigDict, create_model

ROOT = Path(__file__).resolve().parent / "_engine"
if not ROOT.is_dir():
    ROOT = Path(__file__).resolve().parents[4]

GROUPS = ("exact", "discovery", "analytic", "proofs", "research", "composition",
          "research_math", "research_linear", "case_proposals",
          "core_ops", "profiles", "linear", "algebra", "laws", "recurrence_planner",
          "formal", "studies", "contracts", "domains", "solver")
TOOLS = {}


def tool(fn):
    if fn.__name__ in TOOLS:
        raise RuntimeError(f"duplicate tool {fn.__name__}")
    TOOLS[fn.__name__] = fn
    return fn


def load_group(key):
    # The server resolves this key from the registered callable, never from tool arguments.
    if key not in GROUPS:
        raise ValueError("Unknown tool group")
    return importlib.import_module("." + key, __package__)


def group_for(name):
    return TOOLS[name].__module__.rsplit(".", 1)[-1]


def backend_for(name):
    if name not in TOOLS:
        modules()
    return getattr(load_group(group_for(name)), "OPTIONAL", {}).get(name, "base")


@lru_cache
def modules():
    return {key: load_group(key) for key in GROUPS}


@lru_cache(maxsize=None)
def model(name):
    fn = TOOLS[name]
    annotations = get_type_hints(fn, include_extras=True)
    fields = {key: (annotations[key], ... if arg.default is inspect.Signature.empty else arg.default)
              for key, arg in inspect.signature(fn).parameters.items()}
    return create_model(name + "Arguments", __config__=ConfigDict(extra="forbid", strict=True),
                        **fields)


@lru_cache(maxsize=None)
def specification(name):
    """Build the schema once, only when this server advertises the tool."""
    from . import outputs
    backend = backend_for(name)
    desc = inspect.getdoc(TOOLS[name]) or name
    if backend != "base":
        desc += f" Requires {backend}."
    return {
        "name": name,
        "description": desc + f" Example: encabulator://examples/{name}",
        "inputSchema": model(name).model_json_schema(),
        "outputSchema": outputs.schema_for(name),
        "annotations": {"readOnlyHint": True, "destructiveHint": False,
                        "idempotentHint": True, "openWorldHint": False},
    }


@lru_cache
def catalogue():
    return {name: specification(name) for name in advertised()}


# Server-start profiles (issue #52, U7). Each names the groups it advertises; full is every
# tool. Keep checkers and portable fallback targets available to each family. The
# installed registry and probe table cover the full inventory. --check-available
# exercises the ready subset of this profile.
PROFILES = {"full": None, "solver": ("solver",), "linear": ("linear", "algebra"), "laws": ("laws", "discovery", "studies", "recurrence_planner"),
            "analysis": ("analytic", "composition"), "formal": ("proofs", "formal")}
SHARED = ("engine_status", "convert_convention")
CASE_TOOLS = {"case_summary", "case_adapters", "case_replay", "case_propose"}
PROFILE_EXTRAS = {
    "solver": CASE_TOOLS,
    "linear": CASE_TOOLS | {"linear_exactness", "verify_sparse_linear"},
    "laws": CASE_TOOLS | {"exact_polynomial"},  # native_filter recovery
    "analysis": CASE_TOOLS | {"affine_matrix_bound"},
    "formal": CASE_TOOLS | {"verify_sparse_linear", "check_recurrence"},  # lean_recurrence recovery
}


def advertised(profile="full"):
    """The tool names a server started with this profile lists and accepts."""
    if profile not in PROFILES:
        raise ValueError(f"unknown profile {profile!r}; choose one of {', '.join(PROFILES)}")
    modules()
    groups = PROFILES[profile]
    if groups is None:
        return sorted(TOOLS)
    return sorted(name for name in TOOLS if group_for(name) in groups or name in SHARED
                  or name in PROFILE_EXTRAS[profile])


def example(name):
    groups = modules()
    return groups[group_for(name)].EXAMPLES[name]
