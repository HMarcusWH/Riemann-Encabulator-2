"""Finite case generators shared by MCP and offline packing.

The local CLI recreates a checked MCP delivery from the caller's original arguments.
Only this CLI accepts paths. Replay of a saved case never loads a proposer.
"""
import argparse
import importlib.util
import json
from pathlib import Path
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
# The bridge, export and failure modules require only the standard library.
MCP_SRC = ROOT / "companions/mcp/src"
if MCP_SRC.is_dir() and str(MCP_SRC) not in sys.path:
    sys.path.insert(0, str(MCP_SRC))
from encabulator_mcp.bridge import native  # noqa: E402
from encabulator_mcp.failures import Code, ToolFailure  # noqa: E402

DIRECT = frozenset({
    "trace_recurrence", "recurrence_route", "operator_words", "law_min_support", "distinguish_models",
    "graph_chain_translate", "prime_transfer", "disjoint_translate_rank", "integer_sum_window",
    "graph_periods", "signed_cubical_trace", "laurent_product", "joint_face_cancellation",
    "descent_witness", "support_enlargement", "cubical_lift", "reduction_obligations",
    "gain_exclusion", "simultaneous_lifts", "flag_descent",
})


def _engine():
    spec = importlib.util.spec_from_file_location("_producer_engine", HERE / "research_case.py")
    rc = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rc)
    return rc


def request(name, goal, options):
    """Canonical request. An explicitly null optional argument equals an omitted one."""
    if not isinstance(name, str) or name not in DIRECT or not isinstance(goal, dict):
        raise ValueError("Expected a direct case_propose adapter and an object goal")
    if not isinstance(options, dict) or set(options) - {"seeds", "source_revision"}:
        raise ValueError("Unexpected proposal options")
    supplied = {k: v for k, v in options.items() if v is not None}
    if name == "reduction_obligations":
        if not (isinstance(supplied.get("seeds"), list) and isinstance(supplied.get("source_revision"), str)):
            raise ValueError("reduction_obligations needs seeds and source_revision")
    elif supplied:
        raise ValueError("Only reduction_obligations takes seeds and source_revision")
    return dict(adapter=name, goal=goal, **supplied)


def _stages(rc, sequence):
    """Reuse the bounded Rust bridge with a shared work budget and no client file paths."""
    check = rc.load_module("_stage_replay", ROOT / "verification/check_enlargement.py")
    stages = sequence["stages"]
    if not isinstance(stages, list) or not 1 <= len(stages) <= 16:
        raise ToolFailure(Code.LIMIT, "Case proposal accepts one to sixteen stages")
    certs = []
    remaining = 30_000_000_000
    for stage in stages:
        check.stage_data(stage)
        if remaining <= 0:
            raise ToolFailure(Code.LIMIT, "Stage work exhausted")
        request = dict(S=stage["S"], T=stage["T"], detail=True, work=remaining)
        out = native("linear", "reduce", request, timeout=80)
        if out.get("checked") is not True:
            raise ToolFailure(Code.REJECTED, "The native checker did not confirm the certificate")
        if type(out.get("work")) is not int or not 0 <= out["work"] <= remaining:
            raise ToolFailure(Code.LIMIT, "Invalid native stage work")
        if "certificate" not in out:
            raise ToolFailure(Code.LIMIT, "Stage exceeds native delivery limits. Use enlargement.py offline.")
        remaining -= out["work"]
        certs.append(out["certificate"])
        if sequence["stop_on_success"] and out["residual_dimension"] == 0:
            break
    return {"certificates": certs}


def produce(rc, req, preflight=None, meter=None):
    """Return candidate evidence (None on bounded open) and separate search diagnostics."""
    def module(key):
        return rc.load_module("_proposal_" + key, HERE / (key + ".py"))

    name, goal = req["adapter"], req["goal"]
    if name == "reduction_obligations":
        return module("induction").extract(req["seeds"], req["source_revision"]), None
    if name in ("gain_exclusion", "simultaneous_lifts", "flag_descent"):
        evidence = rc.ADAPTERS[name].try_propose(goal, meter)
        return evidence, None if evidence is not None else {"reason": "bounded search open"}
    if name == "trace_recurrence":
        evidence, route = module("trace_recurrence").propose(goal)
        if meter is not None and "search_work" in route:
            meter.update(unit="recurrence_route_work", count=route["search_work"])
        return evidence, route
    if name == "recurrence_route":
        route = module("recurrence_route").propose(goal)
        if meter is not None:
            meter.update(unit="recurrence_route_work", count=route["work_limit"] - route["remaining"])
        return route.pop("evidence", None), route
    if name in ("operator_words", "law_min_support", "distinguish_models"):
        return module("law_support" if name == "law_min_support" else name).propose(goal), None
    if name in ("graph_chain_translate", "prime_transfer"):
        producer = module("graph_chain" if name == "graph_chain_translate" else name)
        return producer.solve(goal)[0], None
    if name == "disjoint_translate_rank":
        if goal.get("mode") != "rank_only" or {"witness", "dependence"} & goal.keys():
            raise ToolFailure(Code.INVALID, "Supply the rank_only goal and separate the witnesses")
        checker = rc.load_module("_proposal_matrix", ROOT / "verification/check_linear.py")
        for key in ("A", "T"):
            doc = goal[key]
            if max(doc["rows"], doc["columns"]) > 512:
                raise ToolFailure(Code.LIMIT, "Translate search exceeds 512 rows or columns")
            checker.Matrix(doc)
        case, _ = module("translate_rank").propose(goal["A"], goal["T"], goal["n"], goal["inputs"])
        return {key: case[key] for key in ("witness", "dependence") if key in case}, None
    if name == "joint_face_cancellation":
        return {}, None
    if name in ("support_enlargement", "cubical_lift"):
        sequence = goal
        if name == "cubical_lift":
            lift = rc.load_module("_lift_operands", ROOT / "verification/check_cubical_lift.py")
            sequence, _ = lift.operands(goal)
            if preflight is not None:
                preflight(sequence)
        return _stages(rc, sequence), None
    if name in ("integer_sum_window", "graph_periods", "signed_cubical_trace", "laurent_product", "descent_witness"):
        return rc.ADAPTERS[name].propose(goal, {}, {}), None
    raise ToolFailure(Code.INVALID, "Unknown proposal. Inspect case_adapters for replay-only operations.")


def propose(name, goal, options, meter=None):
    """Offline pack entry point. The caller must independently check returned evidence."""
    try:
        return produce(_engine(), request(name, goal, options), meter=meter)[0]
    except ToolFailure as error:
        if error.code in (Code.INVALID, Code.REJECTED):
            raise ValueError(str(error)) from None
        raise RuntimeError(f"{error.code}: {error}") from None
    except (ImportError, OSError) as error:
        raise RuntimeError(str(error)) from None
    except (KeyError, TypeError, IndexError, AttributeError, ArithmeticError) as error:
        raise ValueError(f"{name}: {error}") from None


def recover(path, request_sha256, evidence_sha256, out):
    """Never publish unless request, persisted evidence and independent replay all agree."""
    from encabulator_mcp.linear_export import rename_no_replace
    rc = _engine()
    with Path(path).open("rb") as stream:
        raw = stream.read(rc.MAX_OBJECT + 1)
    rc.need(len(raw) <= rc.MAX_OBJECT, "request exceeds 64 MiB")
    args = rc.strict_json(raw, "case_propose arguments")
    rc.exact(args, ("adapter", "goal"), ("seeds", "source_revision"), "case_propose arguments")
    req = request(args.pop("adapter"), args.pop("goal"), args)
    rc.need(rc.sha256(rc.canonical(req)) == request_sha256, "request digest mismatch")
    meter = {}
    evidence, _ = produce(rc, req, meter=meter)
    rc.need(evidence is not None, "bounded search open, no evidence to publish")
    data = rc.canonical(evidence)
    rc.need(len(data) <= rc.MAX_OBJECT, "evidence exceeds 64 MiB")
    rc.need(rc.sha256(data) == evidence_sha256, "evidence digest mismatch")
    out = Path(out)
    with tempfile.TemporaryDirectory(dir=out.parent) as stage:
        draft = Path(stage) / "evidence.json"
        draft.write_bytes(data)
        saved = draft.read_bytes()
        rc.need(saved == data, "evidence readback mismatch")
        adapter = rc.ADAPTERS[req["adapter"]]
        conclusion, assumptions, work = adapter.check(req["goal"], rc.strict_json(saved, "evidence"), {}, {}, {})
        rename_no_replace(draft, out)
    return dict(status="checked", adapter=req["adapter"], request_sha256=request_sha256,
                evidence_sha256=evidence_sha256, bytes=len(saved), conclusion=conclusion,
                assumptions=assumptions, work=work, effort=rc.effort(req["adapter"], conclusion, meter))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--request", type=Path, required=True)
    parser.add_argument("--request-sha256", required=True)
    parser.add_argument("--sha256", required=True, help="Expected evidence SHA-256 from the checked reply")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        print(json.dumps(recover(args.request, args.request_sha256, args.sha256, args.out)))
    except (ValueError, KeyError, TypeError, IndexError, AttributeError, ArithmeticError,
            RuntimeError, OSError, ImportError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
