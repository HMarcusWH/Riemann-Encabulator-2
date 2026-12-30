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
    # Loading the research-case planner here costs an extra import of every
    # adapter, even for one finite check. Keep sharing confined to this batch.
    import importlib.util
    path = ROOT / "verification/check_shtuka.py"
    spec = importlib.util.spec_from_file_location("_shtuka_checker", path)
    if not spec or not spec.loader or not path.is_file():
        raise ToolFailure(Code.UNAVAILABLE, "Missing independent shtuka checker")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def identities():
    """Separate semantic compatibility from release provenance and example text."""
    from hashlib import sha256
    from . import __version__
    checker = _checker()
    table = checker.catalogue()
    shape = {name:[item["group"], sorted(item["data"])] for name,item in table.items()}
    files = sorted((ROOT / "verification").glob("check_shtuka*.py"))
    return dict(version=2, wire="encabulator/shtuka-v1", package=__version__,
                schema_sha256=checker.digest(shape), catalogue_sha256=checker.digest(table),
                checker_sha256=checker.digest({p.name:sha256(p.read_bytes()).hexdigest() for p in files}))


def producer_identity(ids=None):
    try:
        cap = native("shtuka", "capabilities", {}, timeout=2)
        import re
        ids = ids or identities()
        if not isinstance(cap, dict) or any(
                not isinstance(cap.get(k), str) or not re.fullmatch("[0-9a-f]{64}", cap[k])
                for k in ("adapter_sha256", "schema_sha256", "catalogue_sha256")):
            return None
        probe = dict(greatest_shift=-2, leaks=[[1, 1], [2, 1]], preserves=False, shear_distance=4)
        compatible = (type(cap["version"]) is int
                      and all(cap[k] == ids[k] for k in ("version", "wire", "schema_sha256"))
                      and _checker().digest(cap["probe"]) == _checker().digest(probe))
        from hashlib import sha256
        import os
        with open(os.environ["ENCABULATOR_NATIVE"],"rb") as stream:
            binary = sha256()
            for chunk in iter(lambda:stream.read(65536),b""):
                binary.update(chunk)
        return dict(compatible=compatible,binary_sha256=binary.hexdigest(),adapter_sha256=cap["adapter_sha256"],
                    catalogue_sha256=cap["catalogue_sha256"],schema_sha256=cap["schema_sha256"])
    except (ValueError, KeyError, TypeError, OSError, ImportError):
        return None


def producer_available():
    return bool((producer_identity() or {}).get("compatible"))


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

    def add(name, kind, subject, route=None, formal=True):
        # The installed composition templates own the predicates, scopes and budgets.
        path = ROOT / "companions/solver/examples/composition" / (kind + ".json")
        request = decode(path.read_bytes())
        request["objects"] = {request["subject"]: subject}
        request["objective"]["formal"] = formal
        if route is not None:
            request["policy"]["allowed_operations"] = ["boardman_8_2_v1", "whole_w_" + route + "_v1"]
        requests[name] = {"request": request}

    if operation in ("discover_conditions", "compressed_tower"):
        for side in ("original", "reduced"):
            if side in result and result[side]["scope"] == "selected_block":
                add(side + "_conditions", "parametric", result[side]["subject"])
        if operation == "discover_conditions":
            operation, data = data["operation"], data["data"]
    if operation == "block_window":
        for side, fact in result["support"].items():
            if fact["scope"] == "selected_block":
                add(side+"_conditions","parametric",fact["subject"])
    if operation == "transport_page":
        for field in ("pages","reduced_pages"):
            pair = result[field]
            g = pair["goal"]
            n = len(g["complex"]["degrees"])
            if pair["evidence"]["result"]["conclusion"]["stable_from"] <= data["page"]+1:
                subject = dict(kind="filtered_pages",ring="Q",basis=[f"x{i}" for i in range(n)],
                               complex=g["complex"],filtration=g["filtration"],page=data["page"])
                add(field+"_target","filtered_pages",subject,formal=False)
    if operation in ("schur_pages", "compressed_tower", "block_window", "transport_page", "integral_pages"):
        add("integral_schur", "integral_schur", data["source"])
    if operation in ("translated_couple","indexed_family_pages"):
        bridge = result["boardman"]
        fact = bridge["evidence"]["result"]["conclusion"]
        if fact["theorem"] == "8.2":
            add("indexed_couple","indexed_couple",
                dict(kind="indexed_couple",couple=bridge["goal"]["data"]["couple"],target="colimit"),
                fact["obstruction_route"],formal=False)
    elif operation == "integral_pages":
        from copy import deepcopy
        request = deepcopy(result["finite_proof"]["request"])
        request["objective"]["formal"] = True
        request["limits"]["replay_work"] = 100_000
        requests["finite_convergence"]={"request":request}
    elif operation == "pivot_plan":
        add("integral_schur","integral_schur",result["selected_source"])
    elif operation == "symbolic_conditions":
        s = result["subject"]
        add("parameters","parametric",s,formal=s["law"]["type"] in ("shift","shear","differential"))
    elif operation == "causal_pages" and result["source_proof"] is not None:
        from copy import deepcopy
        request = deepcopy(result["source_proof"]["request"])
        request["objective"]["formal"]=True
        request["limits"]["replay_work"] = min(100_000, request["limits"]["replay_work"])
        requests["contracted_convergence"]={"request":request}
    elif operation in ("family_pages","sparse_family_pages"):
        add("filtered_family", "filtered_family",
            dict(kind="filtered_family", source=data["source"], target="colimit"), data["route"])
    return requests


@tool
@batched
def shtuka(action: Literal["catalogue", "solve", "check", "plan", "compose", "review", "evaluate"], operation: str | None = None,
           data: dict[str, Any] | None = None, evidence: dict[str, Any] | None = None,
           objectives: list[dict[str,Any]] | None = None) -> dict:
    """Explore and replay finite absolute shtuka calculations, condition discovery, Boardman and Schur.

    Plan checks shape and estimates cost. Compose builds a bundle with checked
    child proofs and Lean schedule checks. Review verifies the bundle. Evaluate
    tests page objectives against retained evidence without a producer. Use check for finite
    evidence and review for a composed bundle. Formal review needs pinned Lean 4.37.1.
    Use action=catalogue for runnable examples. Solve needs the native producer. Matrices use
    columns of reduced rational strings unless a source contract specifies rows. Keep operation
    and data fixed for check, which needs only Python. Read evidence.result for mathematical
    scope, obstructions and open obligations. A checked result can be negative.
    Pass a returned handoffs entry to composition_plan and composition_solve on the
    solver-composition profile for a separate Lean check. Or pass batch with 1–8 requests.
    """
    if objectives is not None and action != "evaluate":
        raise ToolFailure(Code.INVALID, "Only evaluate takes objectives")
    if action in ("plan","evaluate","compose","review"):
        from .shtuka_pipeline import pipeline
        return pipeline(action,operation,data,evidence,objectives)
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
        if "exceeds 64 KiB" in str(exc):
            raise ToolFailure(Code.LIMIT,str(exc),stage="input") from exc
        raise ToolFailure(Code.INVALID, str(exc)) from exc

    if evidence is not None and len(checker.raw(evidence)) > 163840:
        raise ToolFailure(Code.LIMIT,"Shtuka evidence exceeds 160 KiB",stage="evidence")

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
    sizes, blocked = replay_budget("shtuka", dict(args, action="check", evidence=evidence))
    if blocked:
        raise ToolFailure(Code.LIMIT, "Evidence exceeds MCP replay budget")
    if cache is not None and saved is None:
        cache[key] = encode(evidence)
    n, size = len(checker.raw(args)),len(checker.raw(evidence))
    delivery = dict(input_bytes=n,input_remaining=65536-n,evidence_bytes=size,evidence_remaining=163840-size,
                    replay=sizes,replay_remaining=min(sizes["worker_limit"]-sizes["worker_bytes"],
                    sizes["max_extra_bytes"]-sizes["reserve_bytes"]))
    return dict(status="checked", verified=True, evidence=evidence, handoffs=handoffs,delivery=delivery)
