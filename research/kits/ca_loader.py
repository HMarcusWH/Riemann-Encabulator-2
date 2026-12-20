"""Load frozen CA functions without requiring Unix process statistics."""

import builtins
import importlib.util
from pathlib import Path


CA = Path(__file__).resolve().parents[1] / "accumulation" / "ca"


def _archive_import(name, globals=None, locals=None, fromlist=(), level=0):
    try:
        return builtins.__import__(name, globals, locals, fromlist, level)
    except ModuleNotFoundError as exc:
        if level or name != "resource" or exc.name != name:
            raise
        # Only the archived timing reports use resource.getrusage. The kits
        # call the math functions directly and never synthesize RSS readings.
        return None


def load(name):
    spec = importlib.util.spec_from_file_location("ca_" + name, CA / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    # Scope the import fallback to this module, including in threaded servers.
    module.__builtins__ = dict(vars(builtins), __import__=_archive_import)
    spec.loader.exec_module(module)
    return module
