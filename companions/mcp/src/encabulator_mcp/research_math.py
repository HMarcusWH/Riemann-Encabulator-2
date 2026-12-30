"""Bounded in-memory front end to the same adapter checks as research_case.py."""
import importlib.util
import json
import os
from pathlib import Path
import re
from typing import Annotated, Any, Literal, get_args

from pydantic import ConfigDict, Field, TypeAdapter, ValidationError, with_config
from typing_extensions import NotRequired, TypedDict

from .batches import batched, checker_imports, shared_import
from .failures import Code, ToolFailure
from .limits import REQUEST_LIMIT, RESULT_LIMIT, call_bytes, result_bytes
from .registry import ROOT, tool


@with_config(ConfigDict(extra="forbid", strict=True))
class Parent(TypedDict):
    id: str
    conclusion: str
    transformation: str
    role: NotRequired[Literal["schedule", "hint", "inference"]]
    rule: NotRequired[str]


@with_config(ConfigDict(extra="forbid", strict=True))
class Objective(TypedDict):
    scope: str
    conclusion: dict[str, Any]
    allowed_assumptions: list[str]
    allowed_hypotheses: NotRequired[list[str]]
    allowed_source_obligations: NotRequired[list[str]]


@with_config(ConfigDict(extra="forbid", strict=True))
class Node(TypedDict):
    id: str
    adapter: str
    goal: dict[str, Any]
    evidence: dict[str, Any]
    adapter_version: NotRequired[int]
    scope: NotRequired[str]
    allowed_assumptions: NotRequired[list[str]]
    parents: NotRequired[list[Parent]]
    parameters: NotRequired[dict[str, Any]]
    policy: NotRequired[dict[str, Any]]
    expected_goal_sha256: NotRequired[Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]]
    expected_conclusion: NotRequired[dict[str, Any]]
    expected_parents: NotRequired[list[Parent]]
    objective: NotRequired[Objective]


Nodes = Annotated[list[Node], Field(min_length=1, max_length=16)]
Work = Annotated[int, Field(ge=1, le=100_000)]
_CLI = ("-m encabulator_mcp._engine.companions.discovery.research_case" if ROOT.name == "_engine"
        else "companions/discovery/research_case.py")
_OFFLINE = f"python3 -IB {_CLI} check --case CASE --expect EXPECTED.json"
# These are the literal, trusted bundle names the four file-based checkers use.
_FILES = {
    "generator_enlargement": ("candidates.json", "projected/matrix.json", "projected/target.json", "projected/solve.json"),
    "signed_full_lift": ("chain.json", "matrix.json", "target.json", "solve.json"),
    "lift_cost_search": ("support.json", "scan.json"),
    "relative_image_coverage": ("W.json", "A.json", "A_out.json"),
}
_GOALS = {
    "shtuka": "operation data [parent_digests]. Keep the full original case question and shtuka evidence.",
    "trace_recurrence": "action transport generators word probe basis scope degree_cap [initial memory parent_digests]",
    "gain_exclusion": "format family origin stride cap_from cap epsilon lanes initial_price final_price charge admissibility",
    "simultaneous_lifts": "format thresholds cells, or format band threshold cells for closed intervals",
    "flag_descent": "format rank columns target",
    "recurrence_route": "format scope degree_cap and samples or model",
    "operator_words": "format candidates observations menu",
    "law_min_support": "format model degree_cap max_terms domain scope",
    "distinguish_models": "format prefix candidates menu [observations]",
    "cubical_lift": "trace groups old_columns",
    "prime_transfer": "model weight n prime surface dictionary",
    "graph_chain_translate": "model weight n cycles bases dictionary",
    "support_enlargement": "stages transitions stop_on_success",
    "pivot_trace": "rows origins rank S target J phases order base children max_support max_denominator",
    "w3_trace": "mods target window",
    "reduction_obligations": "domain rule coordinates grammar statement",
    "circle_quotient": "P6 P5 P4 d6 d5 m Z input image generators",
    "relative_filling": "incidence boundary charged_columns absent_rows next",
    "quadratic_dependency": "characteristic field involution weight",
    "good_place_ledger": "cycle_id number_field model_pin basis boundary excluded_places good_reduction "
                         "coefficient_field action_id origin sign primitive_evidence normalization rank slope_bound cost_unit places",
    "signed_primitive_image": "T R source intermediate target relations D L decomposable",
    "pullback": "labels images dimension relations targets",
    "symmetry": "relations targets rows columns parity",
    "characters": "orders directions",
    "substitution": "characteristic arguments evaluation",
    "lp_conflict": "matrix rhs labels",
    "descent_witness": "format rule source premises and rule-specific witness (repeat as evidence)",
    "graph_periods": "format level_id vertices edges walks cycle_basis cycle_quotient actions relators sector "
                     "period_map known_zero_loops target_relations transgression primitive_map premises",
    "integer_sum_window": "format dictionary_digest rule_version sector window materialize",
    "signed_cubical_trace": "problem",
    "laurent_product": "format field group variables operation dividend factors requested_checks [expected_support]",
    "weil_source": "kind aperture",
    "weil_bracket": "lower upper (one canonical-weil-source parent)",
    "weil_portable": "statement (parameters.slack and optional weil-spectrum-bracket parent)",
    "linear_program": "constraints rhs objective",
    "linear_program_portable": "statement (optional lp parent)",
    "linear_certificate": "kind inputs [options]",
    "generator_enlargement": "enumerator parameters target projection",
    "signed_full_lift": "source_cycle cone_mark claim (reconstruction needs a projected-solution parent)",
    "lift_cost_search": "expected cost_order",
    "relative_image_coverage": "adapter n",
    "joint_face_cancellation": "H G x [D] (empty evidence, parameters.reading may be geometric)",
    "disjoint_translate_rank": "format mode n inputs A T [allow_conditional]",
}
_POLICY = {"linear_program": "max_columns", "relative_image_coverage": "max_n", "lift_cost_search": "scan_limit"}
_PARAMETERS = {"weil_portable": "slack", "joint_face_cancellation": "reading"}
# Additional discovery modules imported by the proposer. Their absence must
# never prevent a client from replaying independently constructed evidence.
_PROPOSERS = {
    "trace_recurrence": ("trace_recurrence", "recurrence_route", "law_support"),
    "gain_exclusion": ("tensor_transfer",),
    "simultaneous_lifts": ("tensor_transfer",),
    "flag_descent": ("linear_conflict",),
    "recurrence_route": ("recurrence_route", "law_support"),
    "operator_words": ("operator_words",),
    "law_min_support": ("law_support",),
    "distinguish_models": ("distinguish_models",),
    "graph_chain_translate": ("graph_chain", "translate_rank"),
    "prime_transfer": ("prime_transfer", "translate_rank"),
    "disjoint_translate_rank": ("translate_rank",),
    "reduction_obligations": ("induction",),
    "graph_periods": ("graph_periods",),
    "signed_cubical_trace": ("cubical",),
    "laurent_product": ("laurent",),
}


@shared_import
def _engine():
    path = ROOT / "companions/discovery/research_case.py"
    spec = importlib.util.spec_from_file_location("_inline_case", path)
    if not spec or not spec.loader or not path.is_file():
        raise ToolFailure(Code.UNAVAILABLE, "Missing the research case engine. Reinstall the wheel.")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _entry(rc, name):
    if name not in rc.ADAPTERS:
        raise ToolFailure(Code.INVALID, "Unknown adapter. List the supported names with case_adapters.")
    adapter = rc.ADAPTERS[name]
    missing = [path for path in adapter.checkers if not (ROOT / path).is_file()]
    requires = []
    if name == "substitution":
        # Both coefficient fields use FLINT. Other relation-map adapters
        # share this checker but never enter its substitution routine.
        requires.append("python-flint")
        try:
            if importlib.util.find_spec("flint") is None:
                raise ImportError
            from flint import fmpq_poly, nmod_poly  # noqa: F401
        except (ImportError, OSError):
            missing.append("python-flint")
    return {"adapter": name, "adapter_version": adapter.version, "goal": _GOALS.get(name, getattr(adapter, "kind", None)),
            "files": list(_FILES.get(name, ())), "policy_key": _POLICY.get(name),
            "parameter_key": _PARAMETERS.get(name), "checkers": adapter.checkers,
            "replay_requires": requires, "missing": missing}


def _generation(rc, entry):
    from .case_proposals import Adapter, OFFLINE

    name = entry["adapter"]
    entry["generator"] = None
    missing = entry["missing"].copy()
    requires = []
    if name in get_args(Adapter):
        entry["generator"] = "case_propose"
        entry["offline_proposal"] = OFFLINE
        if not (ROOT / "companions/discovery/case_producers.py").is_file():
            missing.append("companions/discovery/case_producers.py")
        for module in _PROPOSERS.get(name, ()):
            path = f"companions/discovery/{module}.py"
            if not (ROOT / path).is_file():
                missing.append(path)
        if name == "disjoint_translate_rank" and not (ROOT / "verification/check_linear.py").is_file():
            missing.append("verification/check_linear.py")
    elif name in ("linear_program", "linear_program_portable"):
        entry["generator"] = "linear_program"
        optional = ["numpy", "scipy"]
        entry["generator_optional"] = {
            "highs": optional, "missing": [m for m in optional if importlib.util.find_spec(m) is None],
            "fallback": "Exact simplex up to 16 rows, 24 columns and 512 pivots. Empty shapes and zero "
                        "primal-dual optima have direct checks.",
        }
        oracle = "verification/check_proof_v1.py"
        if oracle not in missing and not (ROOT / oracle).is_file():
            missing.append(oracle)
    elif name == "shtuka":
        entry["generator"] = "shtuka"
    elif isinstance(rc.ADAPTERS[name], rc.SolverAdapter):
        entry["generator"] = "goal_solve"
        entry["methods"] = [r["id"] for r in rc.SOLVER_ROUTES if r["adapter"] == name]
    elif name == "linear_certificate":
        entry["generators_by_kind"] = {kind: "linear_" + kind for kind in rc.LinearCertificate.INPUTS}
    else:
        return
    if name in ("support_enlargement", "cubical_lift", "linear_certificate") or entry["generator"] in ("goal_solve", "shtuka"):
        requires.append("ENCABULATOR_NATIVE")
        binary = Path(os.environ.get("ENCABULATOR_NATIVE", ""))
        if not (binary.is_absolute() and binary.is_file() and os.access(binary, os.X_OK)):
            missing.append("ENCABULATOR_NATIVE")
    entry.update(generator_requires=requires, generator_missing=missing)


@tool
def case_adapters(adapter: str | None = None) -> dict:
    """List research replay adapters or inspect one adapter's goal, checkers and missing dependencies.

    missing concerns replay. generator_missing covers proposal tools, including generators_by_kind.
    Check generator_access[tool].advertised before proposing. Its profile field names a profile
    that exposes the tool. A missing producer does not disable independent replay.
    Supply separate goals and evidence to case_replay. Multi-file evidence uses
    {"files": {name: JSON document}} with exactly the listed names, never file paths.
    """
    rc = _engine()
    entries = [_entry(rc, name) for name in ([adapter] if adapter is not None else sorted(rc.ADAPTERS))]
    solver_ready = None
    for entry in entries:
        _generation(rc, entry)
        if entry.get("generator") == "goal_solve" and not entry["generator_missing"]:
            if solver_ready is None:
                from .backends import solver_available
                solver_ready = solver_available()
            if not solver_ready:
                entry["generator_missing"].append("native solver v2")
        if entry.get("generator") == "shtuka" and not entry["generator_missing"]:
            from .shtuka import producer_available
            if not producer_available():
                entry["generator_missing"].append("native shtuka schema")
        if adapter == "trace_recurrence":
            import json
            path = ROOT / "companions/discovery/examples/trace-recurrence.json"
            entry["examples"] = {"swap": json.loads(path.read_bytes())}
        if adapter == "shtuka":
            from .shtuka import describe
            entry["operations"] = sorted(describe()["operations"])
            entry["examples"] = {"trace_transport": {k:v for k,v in
                describe("trace_transport")["operations"]["trace_transport"]["example"].items() if k != "action"}}
        if adapter is not None and "methods" in entry:
            entry["providers"] = [r for r in rc.SOLVER_ROUTES if r["adapter"] == adapter]
            entry["examples"] = {}
            for r in entry["providers"]:
                path = ROOT / "companions/solver/examples" / r["family"] / (r["id"] + ".json")
                if path.is_file():
                    import json
                    entry["examples"][r["id"]] = json.loads(path.read_bytes())
    contract = rc.load_module("_case_contract", ROOT / "verification/check_case_contract.py")
    for entry in entries:
        entry["inference_rules"] = {key: rule[0] for key, rule in contract.RULES.items()
                                    if rule[1] == entry["adapter"]}
    # Keep the versioned adapter records identical across profiles. An installed
    # generator may still be hidden in this session, independently of its backend.
    from .registry import advertised
    profile = os.environ.get("ENCABULATOR_WORKER_PROFILE", "full")
    visible = set(advertised(profile))
    generators = {row["generator"] for row in entries if row["generator"]}
    generators.update(tool for row in entries for tool in row.get("generators_by_kind", {}).values())
    access = {name: {"advertised": name in visible, "profile": profile if name in visible else "full"}
              for name in sorted(generators)}
    return {"kind": "adapter_catalogue", "count": len(entries), "adapters": entries, "offline": _OFFLINE,
            "profile": profile, "generator_access": access,
            "limits": {"nodes": 16, "work": 100_000, "request_bytes": REQUEST_LIMIT,
                       "result_bytes": RESULT_LIMIT, "max_window_n": 6, "max_pencil_radius": 5, "max_scan": 50}}


class _CaseLimit(ToolFailure):
    """The same preflight is used by case replay and by several different producers."""
    def __init__(self, reason):
        self.reason = reason
        super().__init__(Code.LIMIT, f"{reason}. Keep the complete operands and replay offline with {_OFFLINE}")

    def for_route(self, route):
        return ToolFailure(Code.LIMIT, f"{self.reason}. Keep the complete operands. Use {route}")


def _limit(reason):
    raise _CaseLimit(reason)


def _preflight(doc, depth=0):
    """Bound allocation hints before any sparse-to-dense expansion in a checker."""
    if depth > 48:
        _limit("Nesting exceeds 48 levels")
    if isinstance(doc, dict):
        window = doc.get("window")
        if isinstance(window, dict) and doc.get("materialize") and "L" in window:
            if window["L"] > 199 or window["R"] > 399:
                _limit("Window materialization exceeds 400 points or 800 sums")
        for key in ("rows", "columns", "length", "dimension", "n", "width", "rank"):
            size = doc.get(key)
            if type(size) is int and abs(size) > 40_000:
                _limit("Dimension exceeds 40,000")
        if "entries" in doc and type(doc.get("rows")) is type(doc.get("columns")) is int:
            if doc["rows"] * doc["columns"] > 4_000_000:
                _limit("Sparse matrix shape exceeds four million positions")
        for value in doc.values():
            _preflight(value, depth + 1)
    elif isinstance(doc, list):
        if len(doc) > 40_000:
            _limit("Array exceeds 40,000 items")
        for value in doc:
            _preflight(value, depth + 1)
    elif type(doc) is float:
        raise ToolFailure(Code.INVALID, "Use integers or exact rational strings")
    elif isinstance(doc, str):
        if len(doc) > 4096:
            _limit("An individual string exceeds 4,096 characters")
        # A tiny scientific-notation input can otherwise create an enormous Fraction.
        if re.fullmatch(r"[+-]?[\d_.]+[eE][+-]?[\d_]+", doc.strip()):
            raise ToolFailure(Code.INVALID, "Use reduced rational strings without scientific notation")


ENERGY_LIMITS = (("energy.prefix", "n", 5), ("energy.signed_window", "level", 8))
RANK_ROW_LIMIT = 128


_CALCULUS = json.loads((ROOT / "companions/solver/data/calculus.json").read_bytes())["operations"]


def solver_preflight(goal):
    # Bound arbitrary-precision work before invoking any domain interpreter.
    # The offline checker admits the entire separately metered campaign.
    if goal.get("kind") in _CALCULUS:
        try:
            row = _CALCULUS[goal["kind"]]["variants"][goal["op"]]
            if set(goal) != {"kind", "format", "op", *row["inputs"]}:
                raise ValueError
            if goal["kind"] == "energy.literal_window" and goal["window"]["level"] > 30:
                _limit("Use the offline solver for a literal window above level 30")
            if goal.get("precision_bits", 0) > 512:
                raise ToolFailure(Code.CAPACITY, "Maximum calculus precision is 512 bits")
        except ToolFailure:
            raise
        except (KeyError, TypeError, ValueError) as exc:
            raise ToolFailure(Code.INVALID, "Unsupported calculus operation or input fields") from exc
    for kind, field, limit in ENERGY_LIMITS:
        if goal.get("kind") == kind:
            value = goal.get(field)
            if type(value) is not int:
                raise ToolFailure(Code.INVALID, f"{kind} requires an integer {field}")
            if value > limit:
                _limit(f"{kind} above {field}={limit}")
    if goal.get("kind") == "relation.member" and "rank" in goal:
        rank=goal["rank"]
        if not isinstance(rank,dict) or not isinstance(rank.get("rows"),list):
            raise ToolFailure(Code.INVALID, "Missing rank rows")
        if len(rank["rows"]) > RANK_ROW_LIMIT:
            _limit(f"Rank above {RANK_ROW_LIMIT} requires offline verification")


def _prepare(rc, node):
    name, goal, evidence = node["adapter"], node["goal"], node["evidence"]
    entry = _entry(rc, name)
    if isinstance(rc.ADAPTERS[name],rc.SolverAdapter):
        solver_preflight(goal)
    if entry["missing"]:
        raise ToolFailure(Code.UNAVAILABLE, f"{name} requires " + ", ".join(entry["missing"]))
    policy, params = node.get("policy", {}), node.get("parameters", {})
    rc.need(set(policy) <= {_POLICY.get(name)} and all(type(v) is int and v > 0 for v in policy.values()),
            "unsupported policy or invalid positive integer limit")
    rc.need(set(params) <= {_PARAMETERS.get(name)}, "unsupported adapter parameters")
    if name == "joint_face_cancellation":
        rc.need(not evidence and params.get("reading", "combinatorial") in ("geometric", "combinatorial"),
                "joint cancellation uses empty evidence and a geometric or combinatorial reading")
    if name == "linear_program":
        rc.need(evidence.get("kind") == "lp", "linear_program needs LP evidence")
    if name == "linear_certificate":
        allowed = {"affine_support": {"charged_columns"}, "gap": {"old_columns"},
                   "block_quotient": {"representative", "charged_columns"}}
        rc.need(set(goal.get("options", {})) <= allowed.get(goal["kind"], set()), "unsupported linear options")
    if name == "relative_image_coverage" and goal["n"] > 6:
        _limit("Relative image coverage above n=6")
    if name == "lift_cost_search" and policy.get("scan_limit", 625) > 50:
        _limit("Specify policy.scan_limit up to 50 for a partial scan or check the full scan offline")
    if name in _FILES:
        rc.need(set(evidence) == {"files"} and isinstance(evidence["files"], dict)
                and set(evidence["files"]) == set(_FILES[name]), "expected the exact adapter bundle")
        # Never pass a caller-supplied filename to a materializing checker.
        docs = evidence["files"]
        rc.need(all(isinstance(v, list if k == "chain.json" else dict) for k, v in docs.items()),
                "chain.json must be a list and other bundle members must be JSON objects")
        if name == "generator_enlargement" and docs["candidates.json"]["parameters"]["radius"] > 5:
            _limit("Pencil radius above 5")
        evidence = {"files": {key: rc.canonical(docs[key]) for key in _FILES[name]}}
    else:
        rc.need("files" not in evidence, "no bundle for this adapter")
    return {"goal": goal, "policy": policy, "evidence": evidence}


def _replay(rc, nodes, requested, max_work):
    records, loaded, expected = [], {}, {}
    for node in nodes:
        name, nid = node["adapter"], node["id"]
        row = _prepare(rc, node)
        loaded[nid] = row
        record = {"id": nid, "adapter": name, "adapter_version": node.get("adapter_version", 1),
                  "parameters": node.get("parameters", {}), "scope": node.get("scope", "finite input"),
                  "parents": node.get("parents", []), "allowed_assumptions": node.get("allowed_assumptions", []),
                  "checker_sha256": rc.fingerprint(rc.ADAPTERS[name].checkers)}
        for key in ("goal", "evidence", "policy"):
            data = rc.canonical(node.get(key, {}))
            record[key + "_ref"] = {"sha256": rc.sha256(data), "bytes": len(data), "format": key}
        rc._node_shape(record, rc.RECORD_KEYS)
        records.append(record)
        expected[nid] = {"adapter": name, "goal_sha256": node.get("expected_goal_sha256", record["goal_ref"]["sha256"]),
                         "allowed_assumptions": record["allowed_assumptions"],
                         "conclusion": node.get("expected_conclusion", {})}
        if "expected_parents" in node:
            expected[nid]["parents"] = node["expected_parents"]
        if "objective" in node:
            expected[nid]["objective"] = node["objective"]
    order = rc.topological(records)
    roots = list(loaded) if requested is None else requested
    rc.need(roots and len(set(roots)) == len(roots) and set(roots) <= set(loaded), "invalid requested node IDs")
    want = rc.read_expected({"format": rc.EXPECTED, "nodes": expected, "requested": roots, "max_work": max_work})
    with rc._batch_item(checker_imports()):
        report = rc._check_loaded({"source_revision": "inline"}, order, loaded, want)
    for result in report["nodes"]:
        result.pop("seconds")
        result["delivery"]["location"] = "inline"
    report.update(kind="replay", replayed=not report["unresolved"], offline=_OFFLINE)
    if result_bytes(report) > RESULT_LIMIT:
        _limit("Report exceeds the result budget")
    return report


@tool
@batched
def case_replay(nodes: Nodes, requested: list[str] | None = None, max_work: Work = 100_000) -> dict:
    """Independently replay up to 16 inline research nodes. List names and bundle keys with case_adapters.

    Supply id, adapter, goal and evidence per node. A parent needs id, conclusion and transformation.
    Use allowed_assumptions to admit stated premises and expected_conclusion to enforce specific fields.
    For an objective supply scope, conclusion and allowed_assumptions. Inspect objectives.complete.
    For inference parents specify role, rule and separately supply expected_parents.
    A local objective may be met while a stronger claim has source_obligations
    or external_hypotheses. Inspect evidence_level and dependency_provenance. Replay validates the
    reported status, including negative findings. It never authorizes a stronger conclusion.

    Or pass only batch, a list of 1–8 complete requests. Inspect each ordered item for result or
    failure. Limits apply separately within one worker and each item gets an equal response share.
    """
    try:
        args = {"nodes": nodes, "requested": requested, "max_work": max_work}
        if call_bytes("case_replay", args) > REQUEST_LIMIT:
            _limit("Request exceeds the worker budget")
        _preflight(args)
        nodes = TypeAdapter(Nodes).validate_python(nodes, strict=True)
        for node in nodes:
            for field in ("goal", "policy", "evidence"):
                if "file" in node.get(field, {}) or (field != "evidence" and "files" in node.get(field, {})):
                    raise ToolFailure(Code.INVALID, "Only inline JSON documents are accepted")
        return _replay(_engine(), nodes, requested, TypeAdapter(Work).validate_python(max_work, strict=True))
    except ToolFailure:
        raise
    except (MemoryError, RecursionError, OverflowError):
        _limit("Checker capacity exhausted")
    except (OSError, ImportError) as error:
        raise ToolFailure(Code.UNAVAILABLE, "A required checker or dependency is unavailable") from error
    except (ValidationError, TypeError, KeyError, AttributeError, IndexError, ArithmeticError, ValueError) as error:
        raise ToolFailure(Code.INVALID, f"Invalid inline research case. {error}") from None


EXAMPLES = {
    "case_adapters": {},
    "case_replay": {"nodes": [{"id": "joint", "adapter": "joint_face_cancellation",
                                "goal": {"H": {"a": {"p:x": 1}}, "G": {"p:x": {"x": 1}}, "x": {"a": 0}},
                                "evidence": {}}]},
}
