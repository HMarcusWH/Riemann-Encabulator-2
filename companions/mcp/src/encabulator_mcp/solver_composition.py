"""Opt-in cross-goal planning, checked execution and producer-free proof replay."""
from hashlib import sha256
import os
from pathlib import Path
import subprocess
import importlib.util
import json
from typing import Annotated, Any, Literal

from pydantic import ConfigDict, Field, TypeAdapter, ValidationError, with_config
from typing_extensions import NotRequired, TypedDict

from .bridge import native
from .failures import Code, ToolFailure
from .limits import REQUEST_LIMIT, RESULT_LIMIT, call_bytes, encode, offline, replay_budget, result_bytes
from .registry import ROOT, tool
from .research_math import _CaseLimit, _preflight, solver_preflight

OPTIONAL = {"composition_plan": "composition planner", "composition_solve": "composition producer"}
OFFLINE_PLAN = "encabulator-solver compose-plan --request REQUEST.json"
OFFLINE_SOLVE = ("python -IB companions/discovery/composition.py solve --request REQUEST.json "
                 "--out NEW_DIR --solver /installed/encabulator-solver")
OFFLINE_CHECK = "python -IB companions/discovery/composition.py check --request REQUEST.json --proof NEW_DIR/proof.json"
COORDINATOR = ROOT / "companions/discovery/composition.py"
CHECKER = ROOT / "verification/check_composition.py"
REGISTRY = ROOT / "companions/solver/data/composition.json"
CAUSAL_EVIDENCE = ["block_pivot", "shears", "projection"]
_SAMPLE = ROOT / "companions/solver/examples/composition.json"
EXAMPLES = {name: {"request": json.loads(_SAMPLE.read_bytes())} for name in OPTIONAL if _SAMPLE.is_file()}
_LINKED = _SAMPLE.parent / "linked/J06.json"
if _LINKED.is_file():
    EXAMPLES["linked_review"] = json.loads(_LINKED.read_bytes())
_STRICT = ConfigDict(strict=True, extra="forbid")
Digest = Annotated[str, Field(pattern="^[0-9a-f]{64}$")]
Object = dict[str, Any]


@with_config(_STRICT)
class Limits(TypedDict):
    max_nodes: Annotated[int, Field(ge=1, le=16)]
    max_depth: Annotated[int, Field(ge=1, le=16)]
    max_attempts: Annotated[int, Field(ge=1, le=32)]
    construct_work: Annotated[int, Field(ge=1, le=10_000_000)]
    replay_work: Annotated[int, Field(ge=1, le=100_000)]
    max_bits: Annotated[int, Field(ge=1, le=65536)]
    max_request_bytes: Annotated[int, Field(ge=1, le=REQUEST_LIMIT)]
    max_result_bytes: Annotated[int, Field(ge=1, le=RESULT_LIMIT)]


@with_config(_STRICT)
class Objective(TypedDict):
    predicate: str
    quantifiers: list[str]
    scope: str
    required_rule: str | None
    allowed_assumptions: Annotated[list[str], Field(max_length=0)]
    formal: NotRequired[bool]


@with_config(_STRICT)
class Policy(TypedDict):
    version: Annotated[int, Field(ge=1, le=2)]
    allowed_operations: list[str]
    allow_experimental: Annotated[bool, Field(json_schema_extra={"const": False})]
    preferred_strategies: NotRequired[list[str]]


@with_config(_STRICT)
class Request(TypedDict):
    format: Literal["encabulator/composition-request-v1"]
    objects: dict[str, Object]
    subject: str
    objective: Objective
    policy: Policy
    limits: Limits


@with_config(_STRICT)
class LegacyLink(TypedDict):
    format: Literal["encabulator/linked-question-v2"]
    journey: Literal["J05","J06","J07"]
    requested_link: Literal["tensor_to_split","contraction_to_couple","lp_to_support"]
    goals: Object
    max_evidence_bytes: Annotated[int, Field(ge=1, le=64 << 20)]


@with_config(_STRICT)
class CalculusLink(TypedDict):
    format: Literal["encabulator/linked-question-v3"]
    journey: Literal["J09","J10","J11"]
    requested_link: Literal["common_window_v1","strip_transfer_v1","pole_obstruction_v1"]
    request: Request
    roles: Annotated[list[str], Field(min_length=1, max_length=16)]
    arithmetic: Literal["encabulator/calculus-v1/outward-rational"]
    max_evidence_bytes: Annotated[int, Field(ge=1, le=RESULT_LIMIT)]


LinkedQuestion = Annotated[LegacyLink | CalculusLink, Field(discriminator="format")]


@with_config(_STRICT)
class Slot(TypedDict):
    id: str
    method: str
    parents: list[str]


@with_config(_STRICT)
class Estimate(TypedDict):
    min_attempts: Annotated[int, Field(ge=0)]
    goal_bytes: Annotated[int, Field(ge=0)]
    min_replay_work: Annotated[int, Field(ge=0)]


@with_config(_STRICT)
class Alternative(TypedDict):
    rule: str
    strategy: str
    engine: Literal["rust", "python"]
    nodes: int
    depth: int
    slots: list[Slot]
    missing: list[str]
    estimate: Estimate


@with_config(_STRICT)
class Plan(TypedDict):
    format: Literal["encabulator/composition-plan-v1"]
    status: Literal["planned"]
    request_sha256: Digest
    subject_sha256: Digest
    registry_sha256: Digest
    alternatives: list[Alternative]
    missing: list[str]


@with_config(_STRICT)
class Verification(TypedDict):
    format: Literal["encabulator/composition-check-v1"]
    status: Literal["verified"]
    request_sha256: Digest
    proof_sha256: Digest
    objective_met: bool
    conclusion: Object
    scope: str
    rule: str
    assumptions: list[str]
    formal: bool


@with_config(_STRICT)
class Result(TypedDict):
    format: Literal["encabulator/composition-result-v1"]
    status: Literal["checked", "open"]
    request_sha256: Digest
    objective_met: bool
    proof: Object | None
    verification: Verification | None
    trace: list[Object]
    missing: list[str]
    work: Object
    checkpoint: NotRequired[Object]


def _load(path):
    # Both paths come from the installed wheel. Nothing in a request identifies code.
    spec = importlib.util.spec_from_file_location("_mcp_" + path.stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _supports_native():
    try:
        cap = native("composition", "capabilities", {}, timeout=2)
        return (cap == {"format": "encabulator/composition-capabilities-v1", "version": 1,
                        "causal_evidence": CAUSAL_EVIDENCE,
                        "registry_sha256": _digest(json.loads(REGISTRY.read_bytes()))}
                and type(cap["version"]) is int)
    except (ValueError, KeyError, TypeError, OSError):
        return False


def readiness(status, subject=None, action=None):
    """Report default actions separately from producer-free verification."""
    def installed(path, operations):
        try:
            api = _load(path)
            if path == CHECKER:
                # The checker imports per-contract dependencies lazily. Probe
                # those too, without invoking a producer or accepting evidence.
                for kind in ([subject] if subject else api.REGISTRY["contracts"]):
                    api.checker_identity(kind)
            return all(callable(getattr(api, op, None)) for op in operations)
        except (ImportError, OSError, ValueError, RuntimeError, SyntaxError, AttributeError, KeyError, TypeError):
            return False

    registered = REGISTRY.is_file()
    child = subject in ("lag_tail", "integral_moment_lift")
    check = (action != "plan" and registered and installed(CHECKER, ("check",))
             and (not child or lean_runtime() is not None))
    plan = action != "check" and registered and status.get("native", False) and _supports_native() and installed(COORDINATOR, ("plan", "solve"))
    return {"composition checker": check, "composition planner": plan,
            "composition producer": plan and check and status.get("native solver", False)}


def _digest(obj):
    wire = json.dumps(obj, ensure_ascii=False, sort_keys=True, allow_nan=False, separators=(",", ":"))
    return sha256((wire + "\n").encode()).hexdigest()


def describe():
    """Only installed data identifies example files and admitted contracts."""
    registry = json.loads(REGISTRY.read_bytes())
    examples = [_SAMPLE, *sorted((_SAMPLE.parent / "composition").glob("*.json"))]
    requests = {}
    for path in examples:
        bounded = _SAMPLE.parent / "inline" / path.name
        question = json.loads((bounded if bounded.is_file() else path).read_bytes())
        subject = question["objects"][question["subject"]]
        requests[subject["kind"]] = question
    methods = {m for row in registry["rules"] for _, m, _ in row["slots"]}
    providers = json.loads(REGISTRY.with_name("catalogue.json").read_bytes())["routes"]
    return {"registry_sha256": _digest(registry), "contracts": registry["contracts"],
            "rules": registry["rules"], "examples": requests,
            "leaf_adapters": {r["id"]: r["adapter"] for r in providers if r["id"] in methods},
            "integral_families": {
                "presented_map": {
                    "goal": "Test membership, a section, or primitivity in a finitely presented abelian group.",
                    "layout": "Each ambient rank is 1–6 with 0–6 relation columns. Map rows are target coordinates. "
                              "Entries and rhs use canonical signed decimal strings up to 256 magnitude bits.",
                    "objectives": ["member","section","primitive"],
                    "interpret": "Surjective maps need not split. A redundant column is tested modulo target relations."},
                "causal_complex": {
                    "goal": "Compress a periodic integral two-term differential on nonnegative periods.",
                    "layout": "Each of 1–8 nonempty cells is [pivot,remaining source,remaining target] with ranks "
                              "0–42 subject to aggregate limits. Put pivots first. For totals p,x,y use 1–7 bands of p+y rows and p+x columns "
                              "of canonical signed decimal strings up to 64 magnitude bits. Band j acts on inputs "
                              "j periods earlier, zero before the origin.",
                    "auto": "Use all-zero pivot ranks and source and target totals 1–7 for automatic selection. "
                            "Try eligible scalar units first, then unit minors of size 2–7 in increasing size "
                            "and lexicographic row and column order. selected gives zero-based [row,column] "
                            "or {rows,columns}. A null selection leaves the question open.",
                    "objectives": ["compression","strong"],
                    "assembly": ["completion","product","direct_sum"],
                    "workflow": "Keep the original request through plan, solve and action=check. For explicit pivots "
                                "use x,y=0–6. Supplied p is at most 42 with p^4 times bands^2 at most 3211264, plus wire limits and (p+1) times (maximum coefficient bits + bit_length((p+1)*bands)) at most 2048. On direct_sum the pivot needs constant determinant ±1. "
                                "Product and completion need only a unit at zero.",
                    "shears": "A residual may reach a single delayed matrix by at most 16 reversible operations "
                              "[row or column,target,source,lag,signed factor]. Prefix maps stay in the original "
                              "Schur coordinates after pivot selection. An exhausted search is inconclusive.",
                    "projection": "For direct_sum strong, pivot_obstruction=infinite_inverse can coexist with "
                                  "obstruction=incomplete_target. Only the projected_target has the displayed "
                                  "Smith data. A repeated cokernel obstructs the original target. No contraction "
                                  "or original RE/W calculation follows. Leave convergence null.",
                    "nonseparation": "On contracted_convergence, a polynomial shear, shift relation and "
                                     "rational functional can prove nonseparated_target on direct sums. "
                                     "Replay this evidence computationally. No Smith data follow.",
                    "interpret": "Read compression and convergence separately. A failed pivot alone cannot refute "
                                 "strong convergence for the induced filtration on ordinary cohomology. Check "
                                 "status and the scope of any projection before interpreting objective_met.",
                    "formal": "For causal_complex, request contraction and transport with an explicit invertible pivot "
                              "with objective compression. Use contracted_convergence for formal source strength."},
                "integral_tower": {
                    "goal": "Check derived-limit vanishing for a repeated word of multiplication maps.",
                    "layout": "modulus is 0 for Z or >=2 for a cyclic group. period lists 1–16 multipliers. "
                              "Use decimal strings up to 64 magnitude bits.",
                    "objectives": ["derived_zero"],
                    "interpret": "limit_order='0' is infinite cyclic. A nonzero class belongs to the cofinal tower "
                                 "of periods. This is not a whole-plane or strong convergence verdict."}},
            "integral_schur": {
                "matrix_layout": "target rows, source columns, signed decimal strings",
                "degree": "zero-based cochain source degree",
                "pivot": "null for all rows and columns, or ordered square pools",
                "weights": "base + linear*n + absolute*abs(n), or head (+1,-1,...), positive and negative polynomial coefficient tables",
                "assembly": ["direct_sum", "product", "completion"],
                "finite": "set index to null",
                "response": "image_member concerns rhs in the original differential",
                "objective": "objective_met requires at least one cancelled pair"
            }, "formal_delivery": "installed Lean or offline"}


def _validate(schema, value, code):
    try:
        return TypeAdapter(schema).validate_python(value, strict=True)
    except ValidationError as exc:
        error = exc.errors(include_input=False, include_context=False)[0]
        raise ToolFailure(code, f"Invalid composition {error['loc']}: {error['msg']}") from exc


def lean_runtime():
    """Only operator configuration can select the installed compiler."""
    path = Path(os.environ.get("ENCABULATOR_LEAN", ""))
    if path.is_absolute() and path.is_file():
        try:
            api = _load(CHECKER).load("check_composition_contracted")
            if all(sha256((api.formal.ROOT/(k+".lean")).read_bytes()).hexdigest()==v for k,v in api.PINS.items()):
                return api.formal._compiler(path)
        except (ValueError, OSError, ImportError, subprocess.SubprocessError):
            pass
    return None


def supports_formal(request):
    """Is there a per-request translator for this type of question?"""
    objects = request.get("objects")
    name = request.get("subject")
    subject = objects.get(name) if isinstance(objects, dict) and isinstance(name, str) else None
    if not isinstance(subject, dict):
        return False
    if subject.get("kind") in ("integral_schur", "filtered_family", "contracted_convergence","joint_tensor_lift","tower_section","k0_comparison","product_difference","variable_lag","countable_sweep","k_calculation","graded_adapter","finite_field_prediction","strict_augmentation"):
        return True
    if subject.get("kind") == "parametric":
        law = subject.get("law")
        return isinstance(law, dict) and law.get("type") in ("shift", "shear","differential")
    cells = subject.get("cells")
    return (subject.get("kind") == "causal_complex" and subject.get("objective") == "compression" and
            subject.get("assembly") in ("product", "completion") and isinstance(cells, list) and
            any(isinstance(c, list) and c and type(c[0]) is int and c[0] > 0 for c in cells))


def _composition_preflight(args):
    """Treat the generated Lean module as text, never as a numeric token.

    The transport caps still include all bytes. Only the two original Schur
    formats carry a complete module. Review regenerates it from checked data.
    """
    proof = args.get("proof")
    receipt = proof.get("formal_receipt") if isinstance(proof, dict) else None
    if isinstance(receipt, dict) and receipt.get("format") in (
        "encabulator/integral-schur-lean-v1", "encabulator/causal-schur-lean-v1"
    ) and isinstance(receipt.get("proof"), str):
        args = dict(args, proof=dict(proof, formal_receipt=dict(receipt, proof="")))
    _preflight(args)


def _precheck(args, action):
    route = {"plan": OFFLINE_PLAN, "solve": OFFLINE_SOLVE, "check": OFFLINE_CHECK}[action]
    name = "composition_plan" if action == "plan" else "composition_solve"
    request = _validate(Request, args["request"], Code.INVALID)
    if request["policy"]["allow_experimental"] is not False:
        raise ToolFailure(Code.INVALID, "Experimental rules cannot supply composition evidence")
    if call_bytes(name, args) > request["limits"]["max_request_bytes"]:
        raise ToolFailure(Code.LIMIT, "Composition request with envelope exceeds the byte limit. " + route)
    try:
        _composition_preflight(args)
    except (TypeError, KeyError) as exc:
        raise ToolFailure(Code.INVALID, "Malformed input during allocation preflight") from exc
    except _CaseLimit as exc:
        raise exc.for_route(route) from exc
    indexed = request["objects"].get(request["subject"], {})
    if indexed.get("kind") == "indexed_couple":
        data = json.dumps(indexed.get("couple"), ensure_ascii=False, separators=(",", ":")).encode()
        if len(data) > 131072:
            raise ToolFailure(Code.LIMIT, "Boardman data exceeds 131,072 compact bytes")
    if action != "plan" and request["objective"].get("formal"):
        if not supports_formal(request):
            raise ToolFailure(Code.UNAVAILABLE, "No per-request Lean translator for this objective. "
                              "Inspect formal_instance in composition_plan. Keep the requested evidence level.")
        if lean_runtime() is None:
            raise ToolFailure(Code.UNAVAILABLE, "Configure the pinned Lean compiler and matching modules. " + route + " --lean /installed/lean")
    # Older producers share the same requests, rules and registry digest.
    # Check direct calls too, without making review depend on a worker.
    if (action != "check" and (indexed.get("kind") in ("causal_complex", "parametric")
                               or request["policy"]["version"] == 2) and not _supports_native()):
        raise ToolFailure(Code.UNAVAILABLE, "Rebuild the matching native worker for this policy, condition discovery or block pivots, shears and projections.")
    return request


class _BackendFailure(Exception):
    """Keep ToolFailure (a ValueError) out of the coordinator's open-search path."""


def _leaf(module, op, args):
    try:
        if (module, op) == ("solver", "solve"):
            solver_preflight(args["goal"])
        elif (module, op) == ("shtuka", "solve") and args.get("operation") == "moment_observations":
            return native(module, op, args)
        elif module != "composition" or op not in ("capabilities", "plan", "solve", "check", "continue", "solve_adaptive"):
            raise ToolFailure(Code.INVALID, "Unsupported composition operation")
        return native(module, op, args)
    except _CaseLimit as exc:
        raise _BackendFailure(exc.for_route(OFFLINE_SOLVE)) from exc
    except ToolFailure as exc:
        if exc.code == Code.FAILED and str(exc) == "Unknown native module":
            exc = ToolFailure(Code.UNAVAILABLE, "Install the matching composition-enabled native backend.")
        raise _BackendFailure(exc) from exc
    except (ValueError, KeyError, TypeError) as exc:
        raise _BackendFailure(ToolFailure(Code.FAILED, "Invalid native composition reply")) from exc


def _bound(value, request_digest, proof_digest, objective):
    if value["request_sha256"] != request_digest or value["proof_sha256"] != proof_digest:
        raise ToolFailure(Code.REJECTED, "Composition check did not bind the requested subject and proof")
    if value["scope"] != objective["scope"] or value["assumptions"] or value["formal"] is not objective.get("formal", False):
        raise ToolFailure(Code.REJECTED, "Unexpected composition scope, assumptions or formal claim")
    if objective["required_rule"] is not None and value["rule"] != objective["required_rule"]:
        raise ToolFailure(Code.REJECTED, "Composition changed the required rule")


def _deliver(request, result, *, include_transport=False):
    """Offer inline evidence only if the next verifier can consume it intact."""
    limits = request["limits"]
    full = dict(result, delivery={"status": "inline"})
    blocked = sizes = None
    if result["proof"] is not None:
        replay = {"request": request, "action": "check", "proof": result["proof"]}
        sizes, blocked = replay_budget("composition_solve", replay, limits["max_request_bytes"])
        if blocked is None:
            try:
                _composition_preflight(replay)
            except ToolFailure:
                raise ToolFailure(Code.LIMIT, "The complete proof requires offline replay. " + OFFLINE_SOLVE) from None
        if include_transport:
            sizes.update(route=OFFLINE_SOLVE, replay_sha256=_digest(replay))
            full["delivery"]["transport"] = sizes
    n = result_bytes(full)
    if blocked is None and n <= limits["max_result_bytes"]:
        return full
    reason, size, limit = blocked or ("result_limit", n, limits["max_result_bytes"])
    if len(encode(result)) + 1 > limits["max_result_bytes"]:
        raise ToolFailure(Code.LIMIT, "A complete result exceeds max_result_bytes. Repeat with a larger offline limit.")
    summary = {k: result[k] for k in ("status", "request_sha256", "objective_met")}
    summary.update(format="encabulator/composition-delivery-v1", result_sha256=_digest(result),
                   delivery=offline(reason, size, limit, route=OFFLINE_SOLVE))
    if result["verification"] is not None:
        summary["proof_sha256"] = result["verification"]["proof_sha256"]
    if sizes is not None:
        if not include_transport:
            sizes.update(route=OFFLINE_SOLVE, replay_sha256=_digest(replay))
        summary["delivery"]["transport"] = sizes
        if result_bytes(summary) > limits["max_result_bytes"]:
            del summary["delivery"]["transport"]
    if result_bytes(summary) > limits["max_result_bytes"]:
        raise ToolFailure(Code.LIMIT, "The receipt exceeds max_result_bytes. Use " + OFFLINE_SOLVE)
    return summary


def _execute(action, request, proof=None, *, include_transport=False, checkpoint=None):
    if (action=="resume") != (checkpoint is not None):
        raise ToolFailure(Code.INVALID, "Only resume takes a retained checkpoint")
    resuming=action=="resume"
    adaptive=action=="adaptive"
    if resuming or adaptive:
        action="solve"
    if (action == "check") != (proof is not None) or action not in ("plan", "solve", "check"):
        raise ToolFailure(Code.INVALID, "Provide proof only for action check, which requires it")
    args = {"request": request}
    if action != "plan":
        args["action"] = action
    if include_transport:
        if action != "solve":
            raise ToolFailure(Code.INVALID, "include_transport applies to solve only")
        args["include_transport"] = True
    if proof is not None:
        if not isinstance(proof, dict):
            raise ToolFailure(Code.INVALID, "Expected a full proof object")
        args["proof"] = proof
    if resuming:
        args.update(action="resume",checkpoint=checkpoint)
    if adaptive:
        args["action"]="adaptive"
    request = _precheck(args, action)
    if adaptive and (request["policy"]["version"] != 2 or
                     request["objects"][request["subject"]]["kind"] != "rational_panels"):
        raise ToolFailure(Code.INVALID, "Adaptive search requires a version 2 rational_panels request")
    kind = request["objects"].get(request["subject"], {}).get("kind")
    child = kind in ("lag_tail", "integral_moment_lift")
    lean = os.environ.get("ENCABULATOR_LEAN") if request["objective"].get("formal") or child else None
    if child and action != "plan" and not lean_runtime():
        raise ToolFailure(Code.UNAVAILABLE, "This composition requires its original formal child and the pinned Lean compiler.")
    pin = _digest(request)
    try:
        if action == "check":
            # Never import the coordinator or call a native producer in this path.
            proof_pin = _digest(proof)
            value = _validate(Verification, _load(CHECKER).check(request, proof, lean=lean), Code.REJECTED)
            _bound(value, pin, proof_pin, request["objective"])
        else:
            coordinator = _load(COORDINATOR)
            if action == "plan":
                value = _validate(Plan, coordinator.plan(request, _leaf), Code.REJECTED)
                if (value["subject_sha256"] != _digest(request["objects"][request["subject"]]) or
                        value["registry_sha256"] != _digest(json.loads(REGISTRY.read_bytes()))):
                    raise ToolFailure(Code.REJECTED, "Plan does not match the subject and installed rules")
            else:
                # The coordinator reserves and performs independent replay before returning.
                if not CHECKER.is_file():
                    raise ToolFailure(Code.UNAVAILABLE, "Independent composition checker unavailable")
                try:
                    prior=None
                    if resuming:
                        api=coordinator.v
                        api.fields(checkpoint,"question state receipt")
                        old,prior=checkpoint["question"],checkpoint["state"]
                        api.need(api.raw(checkpoint["receipt"])==api.raw(coordinator.stop(old,prior))
                                 and api.raw(dict(old,limits=request["limits"]))==api.raw(request),
                                 "changed request or checkpoint")
                    def route(module,op,source):
                        if adaptive and (module,op)==("composition","solve"):
                            op="solve_adaptive"
                        return _leaf(module,op,source)
                    proposal,state = coordinator.run(request, route if adaptive else _leaf, lean, prior)
                    if state and state.get("leaves") and proposal["status"]=="open":
                        retained=dict(question=request,state=state,receipt=coordinator.stop(request,state))
                        follow=dict(action="resume",request=request,checkpoint=retained)
                        if replay_budget("composition_solve",follow,request["limits"]["max_request_bytes"])[1] is None:
                            proposal["checkpoint"]=retained
                except coordinator.InvalidEvidence as exc:
                    raise ToolFailure(Code.REJECTED, str(exc)) from exc
                result = _validate(Result, proposal, Code.REJECTED)
                if result["status"] == "checked":
                    verified = result["verification"]
                    if not verified or result["proof"] is None or verified["objective_met"] is not result["objective_met"]:
                        raise ToolFailure(Code.REJECTED, "Missing or inconsistent composition verification")
                    _bound(verified, pin, _digest(result["proof"]), request["objective"])
                elif result["proof"] is not None or result["verification"] is not None or result["objective_met"]:
                    raise ToolFailure(Code.REJECTED, "An open search cannot assert a checked result")
                value = _deliver(request, result, include_transport=include_transport)
        if value["request_sha256"] != pin:
            raise ToolFailure(Code.REJECTED, "Composition response changed the request")
        if result_bytes(value) > request["limits"]["max_result_bytes"]:
            raise ToolFailure(Code.LIMIT, "Composition result exceeds the requested byte limit")
        return value
    except _BackendFailure as exc:
        raise exc.args[0] from None
    except ToolFailure:
        raise
    except (ImportError, OSError, RuntimeError) as exc:
        raise ToolFailure(Code.UNAVAILABLE, "Required composition provider or checker is unavailable") from exc
    except OverflowError as exc:
        raise ToolFailure(Code.LIMIT, str(exc)) from exc
    except (ValueError, TypeError, KeyError, IndexError, ArithmeticError) as exc:
        raise ToolFailure(Code.REJECTED if action=="check" or resuming else Code.INVALID, str(exc)) from exc


@tool
def composition_plan(request: Request) -> dict:
    """List policy-authorized alternatives and missing inputs for a fixed composition request.

    Read encabulator://composition/v1 for installed contracts. A plan has no mathematical verdict.
    Use engine_status with guide='composition:causal_complex' for interacting integral periods,
    'composition:presented_map' for torsion or 'composition:integral_tower' for derived limits.
    For independent blocks start from examples.integral_schur. Keep the original request for replay.
    """
    return _execute("plan", request)


@tool
def composition_solve(request: Request, action: Literal["solve", "check", "resume", "adaptive"] = "solve",
                      proof: Object | None = None, include_transport: bool = False,
                      checkpoint: Object | None = None) -> dict:
    """Compose and replay a bounded proof or independently check it against the retained request.

    Adaptive enables a measured sparse route on policy 2 rational panels.
    Use resume with the retained checkpoint after a budget stop. Only limits can change.
    Check the retained request and proof without a producer. Formal review needs the pinned Lean compiler.
    For a stored computational example call engine_status with guide='review:<kind>', e.g. 'review:parametric'.
    Inspect objective_met separately. Read verification.conclusion for a checked solve and
    conclusion for a check. On causal, presented-map and cyclic-tower questions inspect its
    status. For integral Schur inspect cancelled and image_member, and for rational panels
    member. A verified decision can be negative. Conditions require a separate assignment.
    For causal complexes distinguish convergence from projected_target. A projection only
    proves the stated obstruction. A delivery receipt requires the full proof for replay.
    Set include_transport=true on solve for next-call bytes, headroom and the offline route.
    """
    return _execute(action, request, proof, include_transport=include_transport,checkpoint=checkpoint)


@tool
def linked_review(question: LinkedQuestion, proof: Object, prefix: Object | None = None) -> dict:
    """Replay v2 J05–J07 or v3 J09–J11 against the retained question without running a producer.

    V3 checks common_window, strip_transfer or pole_obstruction in that order.
    Use linked:J09, linked:J10 or linked:J11 for a bounded working example.
    For a v3 stop supply the original composition proof with a nonempty
    initial segment of candidate.nodes. Resume with a longer proof and the
    entire stopped receipt. Retain the original roles, arithmetic and limits.

    Supply the exact composition proof or {"reduction": first_node} for a stopped prefix.
    Retain the prefix receipt to compare during full review. Full review requires pinned Lean.
    A verified refutation has verification.objective_met=false.
    For J05 tensor_to_split submit tensor and relation proofs. The integral coordinate
    scales one split triple. The three global research obligations remain open.
    For J07 provide lp, export and ordered labels. A primal establishes feasibility.
    Include exclusion for smaller supports. Report conclusion.minimum_proved separately.
    """
    question = _validate(LinkedQuestion, question, Code.INVALID)
    version = question.get("format")
    if version not in ("encabulator/linked-question-v2", "encabulator/linked-question-v3"):
        raise ToolFailure(Code.INVALID, "Use a linked-question-v2 or v3 envelope with the original goal.")
    v3 = version == "encabulator/linked-question-v3"
    if v3:
        request = _validate(Request, question.get("request"), Code.INVALID)
        args = dict(question=question, proof=proof, prefix=prefix)
        if call_bytes("linked_review", args) > request["limits"]["max_request_bytes"]:
            raise ToolFailure(Code.LIMIT, "Linked review exceeds the retained request limit.")
        try:
            _composition_preflight(args)
        except _CaseLimit as exc:
            raise exc.for_route("python -IB verification/check_linked_workflow.py") from exc
    try:
        linked = _load(CHECKER.with_name("check_linked_workflow.py"))
        linked.manifest(question)
    except (ValueError, KeyError, TypeError, AttributeError) as exc:
        raise ToolFailure(Code.INVALID, str(exc)) from exc
    lean = None
    if not v3 and (question["journey"]=="J05" or proof.get("format") == "encabulator/composition-proof-v1"):
        lean = lean_runtime()
        if not lean:
            raise ToolFailure(Code.UNAVAILABLE, "Full linked review requires pinned Lean.")
    try:
        result = linked.review(question, proof, lean=lean, prefix=prefix)
        if v3 and result_bytes(result) > request["limits"]["max_result_bytes"]:
            raise ToolFailure(Code.LIMIT, "Linked receipt exceeds the retained result limit.")
        return result
    except ToolFailure:
        raise
    except OverflowError as exc:
        raise ToolFailure(Code.LIMIT, str(exc)) from exc
    except (ValueError, KeyError, TypeError, IndexError, AttributeError) as exc:
        raise ToolFailure(Code.REJECTED, str(exc)) from exc
