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
          "core_ops", "profiles", "linear", "algebra", "laws", "formal", "studies", "contracts", "domains")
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


@lru_cache
def model(name):
    fn = TOOLS[name]
    annotations = get_type_hints(fn, include_extras=True)
    fields = {key: (annotations[key], ... if arg.default is inspect.Signature.empty else arg.default)
              for key, arg in inspect.signature(fn).parameters.items()}
    return create_model(name + "Arguments", __config__=ConfigDict(extra="forbid", strict=True),
                        **fields)


@lru_cache
def catalogue():
    modules()
    specs = {}
    for name, fn in sorted(TOOLS.items()):
        backend = backend_for(name)
        desc = inspect.getdoc(fn) or name
        if backend != "base":
            desc += f" Requires {backend}."
        specs[name] = {
            "name": name,
            "description": desc + f" Example: encabulator://examples/{name}",
            "inputSchema": model(name).model_json_schema(),
            "outputSchema": {"type": "object", "additionalProperties": True},
            "annotations": {"readOnlyHint": True, "destructiveHint": False,
                            "idempotentHint": True, "openWorldHint": False},
        }
    return specs


def example(name):
    groups = modules()
    return groups[group_for(name)].EXAMPLES[name]
