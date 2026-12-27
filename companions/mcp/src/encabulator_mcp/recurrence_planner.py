"""Recheck a portable method, try it within budget, and protect the direct solve."""

from functools import lru_cache
from typing import Annotated, Literal

from pydantic import ConfigDict, Field, StrictBool, StrictInt, StrictStr, with_config
from typing_extensions import TypedDict

from . import discovery, laws, limits
from .failures import Code, ToolFailure
from .registry import tool

_SCOPE = "given_initial_state"
_HANDOFF_LIMIT = 180 * 1024
_COUNT = Annotated[StrictInt, Field(ge=2, le=128)]
_ROUTE = {"enum": ["filter", "support", "hankel", "rational"]}
_VERIFIED = {
    "required": ["route", "taps", "minimal", "node"],
    "properties": {"status": {"const": "verified"}, "checked": {"const": True}, "route": _ROUTE,
                   "minimal": {"const": True},
                   "taps": {"type": "array", "minItems": 1, "maxItems": 65,
                            "items": {"type": "string", "pattern": "^(0|-?[1-9][0-9]*)$"}},
                   "node": {"type": "object", "required": ["id", "adapter", "goal", "evidence", "objective"],
                            "properties": {"adapter": {"const": "recurrence_route"}}}}}
_OPEN = {
    "required": ["next"],
    "properties": {"status": {"const": "open"}, "checked": {"const": False}, "next": {"type": "string"}},
    "not": {"anyOf": [{"required": [key]} for key in ("node", "route", "taps", "minimal")]}}
OUTPUT_SCHEMA = {
    "type": "object", "required": ["status", "scope", "checked", "goal", "selection", "attempts", "work"],
    "properties": {
        "scope": {"const": _SCOPE}, "goal": {"type": "object"},
        "selection": {"type": "string"},
        "handoff": {"type": "object", "required": ["source", "snapshot", "scope", "fallback", "convention",
                                                   "checker", "capacity_recovery", "misses", "sha256"]},
        "comparison": {"type": "object", "required": ["direct", "outcome"],
                       "properties": {"direct": {"type": "object", "required": ["status", "work"]},
                                      "outcome": {"enum": ["planner_only", "direct_only", "both", "both_open"]}}},
        "attempts": {"type": "array", "minItems": 1, "maxItems": 3,
                     "items": {"type": "object", "required": ["route", "outcome", "systems"],
                               "properties": {"route": _ROUTE, "systems": {"type": "integer", "minimum": 0}}}},
        "work": {"type": "object", "required": ["fit_budget", "systems", "remaining", "source_checks",
                                                 "target_checks", "portable_checks", "counts_exact"]}},
    "oneOf": [_VERIFIED, _OPEN]}


@with_config(ConfigDict(extra="forbid", strict=True))
class SourceLaw(TypedDict):
    id: laws.Source
    model: laws.Orbit
    taps: laws.Filter
    transform: Literal["filter", "support"]


@with_config(ConfigDict(extra="forbid", strict=True))
class Miss(TypedDict):
    target: laws.Orbit
    count: _COUNT
    degree_cap: laws.Order
    outcome: Literal["open", "rejected", "nonminimal"]


@with_config(ConfigDict(extra="forbid", strict=True))
class Handoff(TypedDict):
    format: Literal["encabulator/orbit-method-v1"]
    scope: Literal["given_initial_state"]
    convention: Literal["monic_taps"]
    source: SourceLaw
    snapshot: laws.Snapshot
    applicability: Literal["divides_minimal_law", "refittable_support"]
    checker: Literal["native_orbit"]
    fallback: Literal["hankel"]
    capacity_recovery: Literal["fit_recurrence"]
    misses: Annotated[list[Miss], Field(max_length=8)]
    sha256: Annotated[StrictStr, Field(pattern=r"^[a-f0-9]{64}$")]


# Load the two fixed checker modules once per worker. No inputs, proofs,
# verdicts or method history persist between searches.
@lru_cache(maxsize=1)
def _checker():
    return laws._engine("_plan_checker", "verification/check_recurrence_route.py")


@lru_cache(maxsize=1)
def _contract():
    return laws._engine("_plan_contract", "verification/check_case_contract.py")


def _bound_model(model):
    # Leave room to send a whole failure example and a new target back together.
    if len(limits.encode(model)) > 65536:
        raise ToolFailure(Code.LIMIT, "Planner models must fit 64 KiB. Use native_transfer for larger orbits.")
    n = len(model["matrix"])
    for row in [*model["matrix"], model["initial"], model["output"]]:
        if len(row) != n:
            raise ToolFailure(Code.INVALID, "Use a square matrix with matching initial and output vectors")
        if any(not -(1 << 127) <= int(x) < (1 << 127) for x in row):
            raise ToolFailure(Code.CAPACITY, "Planner inputs must fit signed 128-bit integers")


def _admit(judge, source, handoff):
    if handoff is not None:
        if source is not None:
            raise ToolFailure(Code.INVALID, "Supply one source or one handoff")
        if judge.law.digest({k: v for k, v in handoff.items() if k != "sha256"}) != handoff["sha256"]:
            raise ToolFailure(Code.REJECTED, "The handoff changed. Rebuild it from the intended source.")
        source = handoff["source"]
    if source is None:
        return None
    _bound_model(source["model"])
    key, taps = source["id"], source["taps"]
    if any(not -(1 << 127) <= int(x) < (1 << 127) for x in taps):
        raise ToolFailure(Code.CAPACITY, "Source taps must fit signed 128-bit integers")
    if taps[-1] != "1":
        raise ToolFailure(Code.INVALID, "Use ascending monic taps with the final 1")
    # Rebuild the snapshot from independently verified inputs even on reload.
    bank = laws.native_law_bank({key: source["model"]}, {key: taps})
    if bank.get("status") != "verified" or bank.get("laws") != {key: taps}:
        raise ToolFailure(Code.REJECTED, "The source law is invalid or nonminimal on its original orbit")
    recipe = dict(format="encabulator/orbit-method-v1", scope=_SCOPE, convention="monic_taps",
                  capacity_recovery="fit_recurrence",
                  source=source, snapshot=bank["snapshot"], checker="native_orbit", fallback="hankel",
                  applicability="divides_minimal_law" if source["transform"] == "filter" else "refittable_support",
                  misses=list(handoff["misses"]) if handoff else [])
    if handoff and judge.law.digest(recipe) != handoff["sha256"]:
        raise ToolFailure(Code.REJECTED, "Method contract or snapshot differs from the verified source")
    return recipe


def _possible_factor(matrix, taps):
    """For triangular A, a filter must divide the product of its diagonal factors."""
    n = len(matrix)
    if any(matrix[i][j] for i in range(n) for j in range(i)) and any(
            matrix[j][i] for i in range(n) for j in range(i)):
        return True  # No triangular screen available.
    poly = list(map(int, reversed(taps)))
    for i, row in enumerate(matrix):
        quotient = [poly[0]]
        for x in poly[1:]:
            quotient.append(x + row[i] * quotient[-1])
        if quotient[-1] == 0:
            poly = quotient[:-1]
            if len(poly) == 1:
                return True
    return False


def _routes(recipe, matrix, trial, budget, reserve):
    direct = ("hankel", reserve)
    if not recipe:
        return "direct_only", [direct]
    source = recipe["source"]
    method, taps = source["transform"], source["taps"]
    degree, count = len(taps) - 1, trial["count"]
    cap = min(trial["degree_cap"], len(matrix))
    if degree > cap:
        return "degree_exceeds_target_or_dimension", [direct]
    if count <= degree:
        return "no_complete_window", [direct]
    if method == "support":
        if count - degree < sum(t != "0" for t in taps[:-1]):
            return "too_few_support_equations", [direct]
        needed = 1
    else:
        if not _possible_factor(matrix, taps):
            return "filter_cannot_divide_characteristic_polynomial", [direct]
        needed = 1 + min(cap - degree, (count - degree) // 2)
    if needed + reserve > budget:
        return "reserve_direct_budget", [direct]
    transfer = (method, needed)
    # Caller-owned history can only reorder searches, never justify a law or
    # deprive a target of an otherwise affordable solve.
    if any(all(miss[k] == v for k, v in trial.items()) for miss in recipe["misses"]):
        return "prior_miss_on_same_input", [direct, transfer]
    return "compatible_" + method, [transfer, direct]


def _support_screen(judge, parsed, taps, count):
    """Exclude incompatible supports using at most the caller's observation count.

    A minimal law supported on S must have its first dependent shifted column
    at max(S). For earlier dependence we need all n shifts (Cayley-Hamilton).
    An independent set on even a prefix already precludes a relation on S.
    A capacity stop leaves the ordinary planner available.
    """
    powers = [i for i, tap in enumerate(taps) if tap != "0"]
    n, degree = len(parsed[0]), powers[-1]
    rows = min(count - degree, n)
    if rows < len(powers) - 1:
        return None, None
    samples = None
    screen = dict(rows=rows, powers=powers)
    try:
        samples = judge.law.moments(*parsed, count)
        first = _contract().first_dependence((samples[i:i+rows] for i in powers), judge.law.MAX_BITS)
    except ValueError:
        return dict(screen, status="inconclusive"), samples
    if first is None:
        return dict(screen, status="independent_support"), samples
    if first < len(powers) - 1 and rows == n:
        return dict(screen, status="lower_degree_dependence", degree=powers[first]), samples
    return dict(screen, status="candidate"), samples


def _attempt(target, recipe, count, route, bound, samples):
    """Count candidate systems using the search order in companions/theorems."""
    row = dict(route=route, systems=bound, target_checks=0, counts_exact=True)
    try:
        if route == "hankel":
            if samples is None or any(not -(1 << 127) <= x < (1 << 127) for x in samples):
                row.update(outcome="capacity", systems=0)
                return row
            fit = laws.native_conjecture(list(map(str, samples)), max_order=bound - 1)
            if fit["status"] == "open":
                return dict(row, outcome="open")
            row.update(systems=len(fit["taps"]), target_checks=1)
            result = laws.native_orbit(target, fit["taps"], detail=True)
        else:
            result = laws.native_transfer(recipe["source"]["taps"], target,
                                          method=route, count=count, max_order=bound - 1)
            if route == "filter" and "factor" in result:
                row["systems"] = len(result["factor"])
            row["target_checks"] = int("taps" in result)
    except ToolFailure as failure:
        if failure.code != Code.CAPACITY:
            raise
        # The bridge cannot say which system overflowed. Debit the upper
        # bound and label it so it is never reported as an exact measurement.
        return dict(row, outcome="capacity", counts_exact=False, target_checks=1)
    if "taps" in result:
        row["candidate"] = result["taps"]
    if route == "hankel" and "open" in (result.get("validity"), result.get("minimality")):
        return dict(row, outcome="capacity")
    if result["status"] != "verified":
        return dict(row, outcome=result["status"])
    if result.get("minimal") is not True:
        return dict(row, outcome="nonminimal" if result.get("minimal") is False else "open")
    return dict(row, outcome="verified")


def _recover(target, reserve, samples):
    """One bounded portable fit on the same prefix after native arithmetic capacity."""
    row = dict(route="rational", systems=0, target_checks=0, counts_exact=True, portable_fits=0)
    if samples is None or len(target["matrix"]) > 24 or any(abs(x) >= 10**256 for x in samples):
        return dict(row, outcome="capacity")
    row["portable_fits"] = 1
    fit = discovery.fit_recurrence(list(map(str, samples)))
    if fit["status"] != "proposed" or fit["order"] >= reserve:
        return dict(row, outcome="open")
    from .composition import convert_convention

    if any("/" in coefficient or len(coefficient) > 256 for coefficient in fit["coefficients"]):
        return dict(row, outcome="open")
    row["candidate"] = convert_convention("recurrence_coefficients", fit["coefficients"])["values"]
    row["target_checks"] = 1
    result = discovery.check_recurrence(**target, coefficients=fit["coefficients"])
    if result["status"] != "verified":
        return dict(row, outcome=result["status"])
    return dict(row, outcome="verified" if result.get("minimal") is True else "nonminimal")


def _node(judge, goal, taps):
    evidence = dict(format=judge.EVIDENCE, problem_sha256=judge.law.digest(goal),
                    scope=_SCOPE, assumptions=[], law={"taps": taps})
    try:
        conclusion = judge.check(goal, evidence)
        if not _contract().minimal(judge, goal, conclusion):
            raise ToolFailure(Code.REJECTED, "Target replay disagreed on minimality")
    except judge.law.Rejected as error:
        raise ToolFailure(Code.REJECTED, f"Independent target replay failed: {error}") from None
    return dict(id="orbit", adapter="recurrence_route", scope=_SCOPE, goal=goal, evidence=evidence,
                expected_conclusion={"status": "verified", "law": {"taps": taps}},
                objective=dict(scope=_SCOPE, conclusion={"status": "verified", "minimal": True},
                               allowed_assumptions=[]))


@tool
def native_plan_recurrence(target: laws.Orbit, degree_cap: laws.Order, count: _COUNT = 32,
                           source: SourceLaw | None = None, handoff: Handoff | None = None,
                           fit_budget: Annotated[StrictInt, Field(ge=1, le=130)] = 130,
                           compare: StrictBool = False) -> dict:
    """Find a minimal monic recurrence of the supplied initial state. Reserve a direct fit
    and optionally try a checked filter or support first. Give one source or replay its
    returned handoff. Omit both for the direct baseline. fit_budget counts candidate systems
    including degree zero. Overflow allows one extra portable fit in either arm. Only a
    verified target earns a replayable research case node. Set compare=true to run a
    separate direct control under an equal additional budget.
    """
    _bound_model(target)
    judge = _checker()
    goal = dict(format=judge.PROBLEM, scope=_SCOPE, model=target, degree_cap=degree_cap)
    parsed, dimension, _ = judge.inputs(goal)
    recipe = _admit(judge, source, handoff)
    trial = dict(target=target, degree_cap=degree_cap, count=count)
    reserve = min(fit_budget, 1 + min(degree_cap, dimension, count // 2))
    why, routes = _routes(recipe, parsed[0], trial, fit_budget, reserve)
    screen = samples = None
    if why == "compatible_support":
        screen, samples = _support_screen(judge, parsed, recipe["source"]["taps"], count)
        if screen and screen["status"] in ("independent_support", "lower_degree_dependence"):
            why, routes = screen["status"], [("hankel", reserve)]
    attempts = []
    report = dict(goal=goal, scope=_SCOPE, checked=False, status="open", selection=why, attempts=attempts)
    if screen:
        report["support_screen"] = screen
    for route, bound in routes:
        # The screen, native fit and wider recovery need the same prefix.
        # The independent model and minimality checks still recompute it.
        if route == "hankel" and screen is None:
            try:
                samples = judge.law.moments(*parsed, count)
            except judge.law.Rejected:
                samples = None
        row = _attempt(target, recipe, count, route, bound, samples)
        attempts.append(row)
        if route == "hankel" and row["outcome"] == "capacity":
            row = _recover(target, reserve, samples)
            attempts.append(row)
        if row["outcome"] == "verified":
            taps = row["candidate"]
            report.update(status="verified", checked=True, minimal=True, route=row["route"], taps=taps,
                          node=_node(judge, goal, taps))
            break
        if route != "hankel" and row["outcome"] in ("nonminimal", "rejected", "open"):
            prior = [m for m in recipe["misses"] if not all(m[k] == v for k, v in trial.items())]
            recipe["misses"] = prior[-7:] + [dict(trial, outcome=row["outcome"])]
    if not report["checked"]:
        if any(a["outcome"] == "capacity" for a in attempts):
            report["next"] = "Try case_propose with adapter recurrence_route and this goal for wider exact arithmetic."
        elif fit_budget <= min(degree_cap, dimension, count // 2):
            report["next"] = "Increase fit_budget to cover every degree including zero."
        elif count < 2 * min(degree_cap, dimension):
            report["next"] = "Increase count to cover twice the smaller of the degree cap and dimension."
        else:
            report["next"] = "Review the degree cap and model, then try case_propose with adapter recurrence_route."
    if recipe:
        # The digest is part of the serialized handoff. Size the final
        # envelope before signing it, including the field name and quotes.
        while recipe["misses"] and len(limits.encode(dict(recipe, sha256="0" * 64))) > _HANDOFF_LIMIT:
            recipe["misses"].pop(0)
        report["handoff"] = dict(recipe, sha256=judge.law.digest(recipe))
    systems = sum(a["systems"] for a in attempts)
    report["work"] = dict(fit_budget=fit_budget, reserved_direct=reserve, systems=systems,
                          remaining=fit_budget - systems, samples_requested=count * len(attempts),
                          counts_exact=all(a["counts_exact"] for a in attempts),
                          support_screens=int(bool(screen)), screen_terms=count if screen else 0,
                          source_checks=int(bool(recipe)), target_checks=sum(a["target_checks"] for a in attempts),
                          portable_fit_budget=1, portable_fits=sum(a.get("portable_fits", 0) for a in attempts),
                          portable_checks=int(report["checked"]))
    if compare:
        direct = native_plan_recurrence(target, degree_cap, count, fit_budget=fit_budget)
        if direct["checked"] and report["checked"] and direct["taps"] != report["taps"]:
            raise ToolFailure(Code.REJECTED, "The two checked minimal monic laws disagree")
        outcome = {(True, True): "both", (False, False): "both_open",
                   (True, False): "planner_only", (False, True): "direct_only"}
        report["comparison"] = dict(outcome=outcome[report["checked"], direct["checked"]],
                                    direct={k: v for k, v in direct.items() if k not in ("goal", "node")})
    return report


OPTIONAL = {"native_plan_recurrence": "native"}
EXAMPLES = {"native_plan_recurrence": {
    "target": laws.EXAMPLES["native_orbit"]["model"], "degree_cap": 2, "count": 8,
    "source": {"id": "doubling", "transform": "filter", "taps": ["-2", "1"],
               "model": {"matrix": [["2"]], "output": ["1"], "initial": ["1"]}}}}
