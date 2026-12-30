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
          "formal", "studies", "contracts", "domains", "solver", "shtuka")
OPT_IN_GROUPS = ("solver_composition",)
TOOLS = {}


def tool(fn):
    if fn.__name__ in TOOLS:
        raise RuntimeError(f"duplicate tool {fn.__name__}")
    TOOLS[fn.__name__] = fn
    return fn


def load_group(key):
    # The server resolves this key from the registered callable, never from tool arguments.
    if key not in GROUPS + OPT_IN_GROUPS:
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
    return {key: load_group(key) for key in GROUPS + OPT_IN_GROUPS}


@lru_cache(maxsize=None)
def single_model(name):
    fn = TOOLS[name]
    annotations = get_type_hints(fn, include_extras=True)
    fields = {key: (annotations[key], ... if arg.default is inspect.Signature.empty else arg.default)
              for key, arg in inspect.signature(fn).parameters.items()}
    return create_model(name + "Arguments", __config__=ConfigDict(extra="forbid", strict=True),
                        **fields)


@lru_cache(maxsize=None)
def model(name):
    single = single_model(name)
    if getattr(TOOLS[name], "accepts_batch", False):
        from .batches import input_model
        return input_model(single)
    return single


@lru_cache(maxsize=None)
def specification(name):
    """Build the schema once, only when this server advertises the tool."""
    from . import outputs
    backend = backend_for(name)
    desc = inspect.getdoc(TOOLS[name]) or name
    if backend != "base":
        desc += f" Requires {backend}." if name != "composition_solve" else " Solve and resume require a producer."
    schema = model(name).model_json_schema()
    if name == "shtuka":
        # Advertise the same action shapes on a single call and on
        # every item of a batch. Only a replay carries prior evidence.
        subject = {"operation": {"type": "string", "minLength": 1}, "data": {"type": "object"}}
        actions = [
            {"properties": {"action": {"const": "catalogue"}, "data": {"type": "null"},
                            "evidence": {"type": "null"}}},
            {"required": ["operation", "data"], "properties": {
                **subject, "action": {"enum": ["solve","plan","compose"]}, "evidence": {"type": "null"}}},
            {"required": ["operation", "data", "evidence"], "properties": {
                **subject, "action": {"enum": ["check","review"]}, "evidence": {"type": "object"}}},
            {"required": ["operation","data","evidence","objectives"],"properties":{
                **subject,"action":{"const":"evaluate"},"evidence":{"type":"object"},
                "objectives":{"type":"array","minItems":1,"maxItems":64}}},
        ]
        for branch in actions[:-1]:
            branch["properties"]["objectives"] = {"type": "null"}
        schema["oneOf"][0]["oneOf"] = actions
        schema["properties"]["batch"]["items"]["oneOf"] = actions
    if name == "composition_solve":
        schema["oneOf"] = [
            {"properties": {"action": {"enum": ["solve","adaptive"]}, "proof": {"type": "null"}, "checkpoint":{"type":"null"}}},
            {"required":["action","checkpoint"],"properties":{"action":{"const":"resume"},"checkpoint":{"type":"object"},"proof":{"type":"null"}}},
            {"required": ["action", "proof"], "properties": {"action": {"const": "check"}, "checkpoint":{"type":"null"}, "proof": {"type": "object"},
                                                             "include_transport": {"const": False}}},
        ]
    return {
        "name": name,
        "description": desc + f" Example: encabulator://examples/{name}",
        "inputSchema": schema,
        "outputSchema": outputs.schema_for(name),
        "annotations": {"readOnlyHint": True, "destructiveHint": False,
                        "idempotentHint": True, "openWorldHint": False},
    }


@lru_cache
def catalogue(profile="full"):
    return {name: specification(name) for name in advertised(profile)}


# Opt-in groups have their own probes, exercised by --profile NAME --check-available.
PROFILES = {
    "full": GROUPS,
    "solver-composition": ("solver", "solver_composition", "shtuka"),
    "solver": ("solver", "shtuka"),
    "linear": ("linear", "algebra"),
    "laws": ("laws", "discovery", "studies", "recurrence_planner"),
    "analysis": ("analytic", "composition"),
    "formal": ("proofs", "formal"),
}
SHARED = ("engine_status", "convert_convention")
CASE_TOOLS = {"case_summary", "case_adapters", "case_replay", "case_propose"}
PROFILE_EXTRAS = {
    "full": set(),
    "solver-composition": CASE_TOOLS,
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
    return sorted(name for name in TOOLS if group_for(name) in groups or name in SHARED
                  or name in PROFILE_EXTRAS[profile])


def example(name):
    groups = modules()
    return groups[group_for(name)].EXAMPLES[name]
