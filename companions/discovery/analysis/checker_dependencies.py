"""Audit and fingerprint the source dependencies of analytical cache entries."""

import argparse
import ast
from hashlib import sha256
from importlib.machinery import PathFinder
from importlib.util import find_spec
import json
import os
from pathlib import Path
import sys
import sysconfig


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = "analysis/checker_dependencies.json"
COMMON = ("analysis/checker_dependencies.py", "analysis/analysis_cli.py",
          "analysis/matrix_bounds.py", "analysis/proof_graph.py", "analysis/weil_source.py")

# The two dispatchers close over several profiles. Their exact source seals
# attest the per-rule roots without treating unselected branches as premises.
DISPATCH = {"analysis/analysis_cli.py", "analysis/proof_graph.py"}
BOUNDARIES = DISPATCH | {
    "analysis/sectors.py",  # Adds the checked discovery directory to sys.path.
    "discover.py",         # Native subprocess and file input belong to its CLI.
    "verify.py",           # Command-line file input, separate from checked replay.
    "strategy/common.py",  # Bounded file input, separate from exact arithmetic.
    "strategy/word_stream.py",  # Caller-supplied stream with checked count, size and digest.
}
EDGE_ROOTS = {
    "canonical-weil-direction": (),
    "energy-to-literal-moment": (),
    "inertia-to-positivity": ("analysis/routing.py",),
    "join-literal-energy": (),
    "compare-literal-energy": ("analysis/ramp.py", "../../verification/check_solver_zeta.py"),
    "positive-weil-direction": (),
    "weil-spectrum-bracket": (),
    "weil-spectrum-lower": (),
    "weil-spectrum-upper": (),
}
ENVIRONMENT = ("PYTHONHASHSEED", "PYTHONHOME", "PYTHONINTMAXSTRDIGITS", "PYTHONPATH", "PYTHONSAFEPATH")
SOURCE_ENVIRONMENT = {"leaf:canonical-weil-source": ["aperture", "formula", "pin", "scale"]}
DYNAMIC_IMPORTS = {"builtins", "ctypes", "importlib", "marshal", "os", "pickle", "runpy",
                   "site", "subprocess", "sys"}
DYNAMIC_NAMES = {"__builtins__", "__import__", "compile", "eval", "exec", "getattr", "globals", "locals",
                 "open", "setattr", "vars"}
DYNAMIC_ATTRIBUTES = {"__dict__", "__getattribute__", "__globals__", "__loader__", "environ",
                      "fspath", "getenv", "open", "read_bytes", "read_text", "write_bytes", "write_text"}


class UnaccountedSource(ValueError):
    """The active source closure has no current per-rule audit."""


def digest(value):
    encoded = json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":"))
    return sha256(encoded.encode("ascii")).hexdigest()


def runtime_environment():
    return {"python": sys.version, "implementation": sys.implementation.name,
            "platform": sys.platform, "byteorder": sys.byteorder,
            "optimization": sys.flags.optimize, "integer_text_limit": sys.get_int_max_str_digits(),
            "module_search": list(map(str, sys.path)),
            "variables": {name: os.environ.get(name) for name in ENVIRONMENT}}


def manifest_environment():
    return {"runtime": sorted(runtime_environment()), "variables": list(ENVIRONMENT),
            "rules": SOURCE_ENVIRONMENT}


class Sources:
    """Resolve one checkout's local imports and reuse its bytes during one request."""

    def __init__(self, root):
        self.root = root
        self._bytes = {}
        self._hashes = {}
        self._imports = {}
        self._resolved = {}
        self._stdlib = tuple(Path(sysconfig.get_path(name)).resolve() for name in ("stdlib", "platstdlib"))
        if sys.platform == "win32":
            self._stdlib += ((Path(sys.base_prefix) / "DLLs").resolve(),)
        self._site = tuple(Path(sysconfig.get_path(name)).resolve() for name in ("purelib", "platlib"))

    def read(self, source):
        if source not in self._bytes:
            self._bytes[source] = (self.root / source).read_bytes()
        return self._bytes[source]

    def hash(self, source):
        if source not in self._hashes:
            self._hashes[source] = sha256(self.read(source)).hexdigest()
        return self._hashes[source]

    def local(self, module):
        if module not in self._resolved:
            self._resolved[module] = self.resolve(module)
        return self._resolved[module]

    def resolve(self, module):
        base = module.split(".", 1)[0]
        if base in {"strategy", "analysis"}:
            # An initializer or a foreign namespace component could run before a deferred import.
            loaded = sys.modules.get(base)
            expected = self.root / base
            if loaded is None:
                # The reviewed sectors loader prepends this discovery directory.
                spec = PathFinder.find_spec(base, [str(self.root), *sys.path])
                search = spec.submodule_search_locations if spec and not spec.origin else ()
            else:
                search = getattr(loaded, "__path__", ())
            origins = {Path(p).resolve() for p in search}
            if (expected / "__init__.py").exists() or origins != {expected}:
                raise UnaccountedSource(f"unexpected {base} package origin")
            if module == base:
                return None
        path = module.replace(".", "/")
        candidates = [p for p in (f"analysis/{path}.py", f"{path}.py")
                      if (self.root / p).is_file()]
        if len(candidates) > 1:
            raise UnaccountedSource(f"ambiguous local module {module}")
        if candidates:
            source, = candidates
            expected = self.root / source
            loaded = sys.modules.get(module)
            if loaded is None and base in {"strategy", "analysis"}:
                spec = PathFinder.find_spec(module, [str(self.root / base)])
            elif loaded is None and source in {"discover.py", "verify.py"}:
                spec = PathFinder.find_spec(module, [str(self.root), *sys.path])
            else:
                spec = getattr(loaded, "__spec__", None) if loaded is not None else find_spec(module)
            origin = spec.origin if spec is not None else None
            if expected.resolve() != expected or not origin or Path(origin).resolve() != expected:
                raise UnaccountedSource(f"unexpected runtime origin for {module}")
            return source
        if base in sys.stdlib_module_names:
            # Validate the top-level module without executing a package initializer.
            loaded = sys.modules.get(base)
            spec = getattr(loaded, "__spec__", None) if loaded is not None else find_spec(base)
            origin = spec.origin if spec is not None else None
            if origin in {"built-in", "frozen"}:
                return None
            if origin:
                path = Path(origin).resolve()
                if (any(path.is_relative_to(root) for root in self._stdlib)
                        and not any(path.is_relative_to(root) for root in self._site)):
                    return None
        raise UnaccountedSource(f"untracked import {module}")

    def imports(self, source):
        if source in self._imports:
            return self._imports[source]
        local = set()
        for node in ast.walk(ast.parse(self.read(source), filename=source)):
            modules = import_names(node, source)
            if source not in BOUNDARIES and (
                    any(module.split(".", 1)[0] in DYNAMIC_IMPORTS for module in modules)
                    or isinstance(node, ast.Name) and node.id in DYNAMIC_NAMES
                    or isinstance(node, ast.Attribute) and node.attr in DYNAMIC_ATTRIBUTES):
                raise UnaccountedSource(f"unreviewed dynamic access in {source}:{node.lineno}")
            for module in modules:
                dependency = self.local(module)
                if dependency is not None:
                    local.add(dependency)
        self._imports[source] = local
        return local

    def closure(self, inputs):
        sources = set(COMMON)
        pending = set(inputs) | (sources - DISPATCH - {"analysis/checker_dependencies.py"})
        while pending:
            source = pending.pop()
            sources.add(source)
            pending.update(self.imports(source) - sources)
        return sorted(sources)

    def broad(self):
        paths = {p.relative_to(self.root).as_posix() for p in self.root.rglob("*.py")
                 if p.is_file()}
        paths.add("../../verification/check_solver_zeta.py")
        if (self.root / MANIFEST).is_file():
            paths.add(MANIFEST)
        return {source: self.hash(source) for source in sorted(paths)}


def import_names(node, source):
    if isinstance(node, ast.Import):
        return [alias.name for alias in node.names]
    if not isinstance(node, ast.ImportFrom):
        return ()
    if node.level:
        base = source.rpartition("/")[0]
        if node.level != 1 or base not in {"strategy", "analysis"}:
            raise UnaccountedSource(f"unresolved relative import in {source}")
        package = base + ("." + node.module if node.module else "")
    else:
        package = node.module
    if package in {"strategy", "analysis"}:
        return [package, *(f"{package}.{alias.name}" for alias in node.names)]
    return [package]


def rule_roots(sources, profiles, rules):
    if set(EDGE_ROOTS) != set(rules):
        raise UnaccountedSource("the analytical edge registry needs a dependency review")
    roots = {f"edge:{rule}": files for rule, files in EDGE_ROOTS.items()}
    for kind, module in profiles.items():
        source = sources.local(module)
        if source is None or not source.startswith("analysis/"):
            raise UnaccountedSource(f"unexpected profile module {module}")
        roots[f"leaf:{kind}"] = (source, "analysis/minrank.py") if kind == "trace-rank" else (source,)
    return roots


def generate(sources, profiles, rules):
    """Generate the declared dependency closure from the current implementations."""
    roots = rule_roots(sources, profiles, rules)
    return {"format": "encabulator/analysis-checker-dependencies/1",
            "environment": manifest_environment(),
            "audited_boundaries": {source: sources.hash(source) for source in sorted(BOUNDARIES)},
            "rules": {rule: sources.closure(files) for rule, files in sorted(roots.items())}}


class CheckerFingerprints:
    """Memoize data for one request while keeping persistent evidence advisory."""

    def __init__(self, profiles, rules):
        self.sources = Sources(ROOT)
        self.environment = runtime_environment()
        self.fingerprints = {}
        self.scopes = {}
        try:
            expected = json.loads(self.sources.read(MANIFEST))
            self.roots = rule_roots(self.sources, profiles, rules)
            if (expected["format"] != "encabulator/analysis-checker-dependencies/1"
                    or expected["environment"] != manifest_environment()
                    or set(expected["rules"]) != self.roots.keys()
                    or set(expected["audited_boundaries"]) != BOUNDARIES):
                raise UnaccountedSource("manifest registry differs from the active checker")
        except (OSError, TypeError, KeyError, ValueError):
            expected = None
        self.manifest = expected

    def scoped_paths(self, rule):
        if self.manifest is None or rule not in self.roots:
            return None
        if rule not in self.scopes:
            try:
                paths = self.sources.closure(self.roots[rule])
                seals = self.manifest["audited_boundaries"]
                if (paths != self.manifest["rules"][rule]
                        or any(seals[path] != self.sources.hash(path) for path in BOUNDARIES.intersection(paths))):
                    raise UnaccountedSource(f"unchecked dependency change for {rule}")
            except (ImportError, OSError, SyntaxError, TypeError, KeyError, ValueError):
                paths = None
            self.scopes[rule] = paths
        return self.scopes[rule]

    def identity(self, rule, source_settings=None):
        scoped = self.scoped_paths(rule)
        scope = rule if scoped is not None else "broad"
        if scoped is not None and rule not in SOURCE_ENVIRONMENT:
            source_settings = None
        key = scope, digest(source_settings)
        if key not in self.fingerprints:
            paths = ({path: self.sources.hash(path) for path in scoped}
                     if scoped is not None else self.sources.broad())
            self.fingerprints[key] = digest({"scope": scope, "environment": self.environment,
                                            "canonical_source": source_settings, "sources": paths})
        return self.fingerprints[key]


def main():
    import analysis_cli
    import proof_graph

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare with the reviewed manifest")
    args = parser.parse_args()
    sources = Sources(ROOT)
    active = generate(sources, analysis_cli.PROFILE_MODULES, proof_graph.RULES)
    if args.check:
        if json.loads(sources.read(MANIFEST)) != active:
            parser.exit(1, "analytical dependency manifest must be reviewed and regenerated\n")
    else:
        print(json.dumps(active, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
