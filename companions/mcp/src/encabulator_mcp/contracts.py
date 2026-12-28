"""Look up and exercise public core contracts using compiled reference fixtures."""
from functools import lru_cache
import json
import os
from pathlib import Path
import subprocess
from typing import Annotated

from pydantic import Field

from .failures import Code, ToolFailure
from .registry import ROOT, tool


@lru_cache
def _contracts():
    def read(name):
        return json.loads((ROOT / "verification" / name).read_bytes())
    db = read("theorem_map.json")
    bindings = {r["contract_id"]: r for r in db["bindings"]}
    sources = {r["id"]: r for r in db["sources"]}
    results = {}
    for entry in read("module_contracts.json")["contracts"]:
        rows = entry.pop("reference_cases")
        entry["cases"] = len(rows)
        entry["tests"] = sorted({Path(r["rust_test_path"]).stem + "::" + r["rust_test_name"]
                                 for r in rows})
        binding = bindings[entry["id"]]
        entry["binding"] = binding
        entry["sources"] = [sources[a["source_id"]] for a in binding["anchors"]]
        results[entry["id"]] = entry
    return results


@tool
def core_contracts(query: Annotated[str, Field(max_length=128)] = "",
                   offset: Annotated[int, Field(ge=0, le=10000)] = 0,
                   limit: Annotated[int, Field(ge=1, le=20)] = 10) -> dict:
    """Search the core by symbol, topic or contract ID. Returns scope, errors, tests and provenance.
    A theorem binding can be contextual support. Read the relation before claiming a proof.
    """
    matches = [row for row in _contracts().values()
               if query.casefold() in " ".join(str(row[k]) for k in (
                   "id", "rust_symbol", "module_id", "domain", "claim", "aliases")).casefold()]
    return {"total": len(matches), "contracts": matches[offset:offset+limit]}


@tool
def core_replay(contract_id: Annotated[str, Field(max_length=100)]) -> dict:
    """Run compiled regression tests for one exact core contract ID, or 'all' for the entire harness.
    Test coverage is finite. A passing fixture is evidence about the implementation.
    """
    entries = _contracts()
    if contract_id != "all":
        if contract_id not in entries:
            raise ToolFailure(Code.INVALID, "Unknown ID. Use core_contracts to find a contract.")
        entries = {contract_id: entries[contract_id]}
    names = sorted({n for row in entries.values() for n in row["tests"]})
    path = Path(os.environ.get("ENCABULATOR_REFERENCE", ""))
    if not path.is_absolute() or not path.is_file():
        raise ToolFailure(Code.UNAVAILABLE, "Run the full installer for the native reference suite")
    try:
        result = subprocess.run([path, "--test-threads=1", "--exact", *names],
                                stdin=subprocess.DEVNULL, capture_output=True,
                                timeout=20, encoding="utf-8")
    except subprocess.TimeoutExpired as exc:
        raise ToolFailure(Code.TIMEOUT, "Core regression suite timed out") from exc
    except OSError as exc:
        raise ToolFailure(Code.UNAVAILABLE, "Core regression suite unavailable") from exc
    if result.returncode or not names or not {f"test {n} ... ok" for n in names}.issubset(
            result.stdout.splitlines()):
        raise ValueError("One or more mapped core reference tests failed or were missing")
    return {"status": "passed", "contract_id": contract_id, "contracts": len(entries),
            "tests_passed": len(names), "tests": names}


@tool
def engine_status(guide: Annotated[str, Field(min_length=1, max_length=96)] | None = None,
                  query: Annotated[str, Field(min_length=1, max_length=1024)] | None = None) -> dict:
    """Report live backends and limits, or request a compact guide without reading resources.

    Set guide to 'start' for workflows, or a listed tool name for exact call arguments and checks.
    Discover by intent with 'find:<short task>' or guide='find' and query for longer questions.
    Use 'workflows', 'workflow:W01', 'journey:J01' or 'read:<tool>' to explore or interpret.
    Where offered use 'solver:<method>', 'composition:<kind>' or 'condition:<example>'.
    In solver-composition, 'review:<kind>' returns a stored request and proof for check only.
    No arguments returns the complete active profile, availability and recovery routes.
    """
    from .service import runtime
    from .guidance import lookup
    profile = os.environ.get("ENCABULATOR_WORKER_PROFILE", "full")
    if guide == "find" and query is not None:
        from .workflow_search import search
        return search(profile, query)
    if query is not None or guide == "find":
        raise ToolFailure(Code.INVALID, "Use a query only with guide='find'.")
    return runtime(profile) if guide is None else lookup(profile, guide)


EXAMPLES = {"core_contracts": {"query": "Schur", "limit": 1},
            "core_replay": {"contract_id": "all"}, "engine_status": {}}
OPTIONAL = {"core_replay": "reference"}
