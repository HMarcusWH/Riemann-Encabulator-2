"""Checked finite absolute shtuka calculations and source-bound engine bridges."""
from typing import Any, Literal

from .batches import batched, proposal_cache, shared_import
from .bridge import native
from .failures import Code, ToolFailure
from .limits import decode, encode, replay_budget
from .registry import ROOT, tool

EXAMPLES = {"shtuka": {"action": "catalogue", "operation": "discover_conditions"}}


@shared_import
def _checker():
    from .research_math import _engine
    return _engine().load_module("_shtuka_checker", ROOT / "verification/check_shtuka.py")


def producer_available():
    try:
        cap = native("shtuka", "capabilities", {}, timeout=2)
        checker = _checker()
        return cap == {"version": 1, "catalogue_sha256": checker.digest(checker.catalogue())}
    except (ValueError, KeyError, TypeError, OSError, ImportError):
        return False


def describe(operation=None):
    catalogue = _checker().catalogue()
    if operation is not None and operation not in catalogue:
        raise ToolFailure(Code.INVALID, "Unknown operation. Use action=catalogue for the full list.")
    names = [operation] if operation else sorted(catalogue)
    entries = {name: dict(group=catalogue[name]["group"], description=catalogue[name]["description"],
                          example=dict(action="solve", operation=name, data=catalogue[name]["data"]))
               for name in names}
    return dict(status="catalogue", count=len(entries), operations=entries,
                limits=dict(input_bytes=65536, evidence_bytes=163840, batch=8),
                replay="Retain operation and data. Pass both with action=check and the returned evidence.")


def _handoffs(operation, data, result):
    """Build fresh formal requests from checked sources, never from client-supplied policy."""
    requests = {}

    def add(name, kind, subject, route=None):
        # The installed composition templates own the predicates, scopes and budgets.
        path = ROOT / "companions/solver/examples/composition" / (kind + ".json")
        request = decode(path.read_bytes())
        request["objects"] = {request["subject"]: subject}
        request["objective"]["formal"] = True
        if route is not None:
            request["policy"]["allowed_operations"] = ["boardman_8_2_v1", "whole_w_" + route + "_v1"]
        requests[name] = {"request": request}

    if operation in ("discover_conditions", "compressed_tower"):
        for side in ("original", "reduced"):
            if side in result and result[side]["scope"] == "selected_block":
                add(side + "_conditions", "parametric", result[side]["subject"])
        if operation == "discover_conditions":
            operation, data = data["operation"], data["data"]
    if operation in ("schur_pages", "compressed_tower"):
        add("integral_schur", "integral_schur", data["source"])
    elif operation == "family_pages":
        add("filtered_family", "filtered_family",
            dict(kind="filtered_family", source=data["source"], target="colimit"), data["route"])
    return requests


@tool
@batched
def shtuka(action: Literal["catalogue", "solve", "check"], operation: str | None = None,
           data: dict[str, Any] | None = None, evidence: dict[str, Any] | None = None) -> dict:
    """Explore and replay finite absolute shtuka calculations, condition discovery, Boardman and Schur.

    Use action=catalogue for runnable examples. Solve needs the native producer. Matrices use
    columns of reduced rational strings unless a source contract specifies rows. Keep operation
    and data fixed for check, which needs only Python. Read evidence.result for mathematical
    scope, obstructions and open obligations. A checked result can be negative.
    Pass a returned handoffs entry to composition_plan and composition_solve on the
    solver-composition profile for a separate Lean check. Or pass batch with 1–8 requests.
    """
    if action == "catalogue":
        if data is not None or evidence is not None:
            raise ToolFailure(Code.INVALID, "Catalogue takes only an optional operation")
        return describe(operation)
    if action not in ("solve", "check") or (action == "check") != (evidence is not None):
        raise ToolFailure(Code.INVALID, "Only check takes evidence and it is required")
    checker = _checker()
    try:
        args = checker.validate(operation, data)
    except ValueError as exc:
        raise ToolFailure(Code.INVALID, str(exc)) from exc

    # Cache only successful immutable proposals in one batch. Always replay each item.
    cache = proposal_cache() if action == "solve" else None
    key = checker.raw(args) if cache is not None else None
    saved = cache.get(key) if cache is not None else None
    if action == "solve":
        try:
            evidence = native("shtuka", "solve", args) if saved is None else decode(saved)
        except ToolFailure as exc:
            if exc.code == Code.FAILED and str(exc) == "Unknown native module":
                raise ToolFailure(Code.UNAVAILABLE, "Rebuild the native executable with shtuka support") from exc
            raise
    try:
        result = checker.check(operation, data, evidence)
        handoffs = _handoffs(operation, data, result)
    except (FileNotFoundError, ImportError) as exc:
        raise ToolFailure(Code.UNAVAILABLE, "Missing independent shtuka checker") from exc
    except (ValueError, TypeError, KeyError, IndexError, ArithmeticError, AttributeError, AssertionError) as exc:
        raise ToolFailure(Code.REJECTED, str(exc)[:240] or "Shtuka evidence rejected") from exc
    _, blocked = replay_budget("shtuka", dict(args, action="check", evidence=evidence))
    if blocked:
        raise ToolFailure(Code.LIMIT, "Evidence exceeds MCP replay budget")
    if cache is not None and saved is None:
        cache[key] = encode(evidence)
    return dict(status="checked", verified=True, evidence=evidence, handoffs=handoffs)
