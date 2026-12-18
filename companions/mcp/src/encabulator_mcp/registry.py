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
          "core_ops", "profiles", "laws", "formal", "studies", "contracts", "domains")
TOOLS = {}


def tool(fn):
    if fn.__name__ in TOOLS:
        raise RuntimeError(f"duplicate tool {fn.__name__}")
    TOOLS[fn.__name__] = fn
    return fn


@lru_cache
def modules():
    return {key: importlib.import_module("." + key, __package__) for key in GROUPS}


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
        group = fn.__module__.split(".")[-1]
        backend = getattr(modules()[group], "OPTIONAL", {}).get(name)
        desc = inspect.getdoc(fn) or name
        if backend:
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
    modules()
    return modules()[TOOLS[name].__module__.split(".")[-1]].EXAMPLES[name]
