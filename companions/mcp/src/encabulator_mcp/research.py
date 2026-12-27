"""Small bounded queries on the six post-alpha.6 research kits."""

import hashlib
import importlib.util
import json
import sys
from typing import Annotated, Any, Literal

from pydantic import ConfigDict, Field, StrictInt, StrictStr, validate_call

from .failures import Code, ToolFailure
from .registry import ROOT, tool


_KITS = ROOT / "research" / "kits"
_STRICT = ConfigDict(strict=True)
_Int = Annotated[StrictInt, Field(ge=-(2**31), le=2**31 - 1)]
_Time = Annotated[StrictInt, Field(ge=0, le=2**31 - 1)]
_Cap = Annotated[StrictInt, Field(ge=0, le=10**9)]
_Rational = Annotated[StrictStr, Field(pattern=r"^(0|-?[1-9][0-9]{0,63})(/[1-9][0-9]{0,63})?$")]
_Rule = Annotated[StrictInt, Field(ge=0, le=255)]
_Width = Annotated[StrictInt, Field(ge=2, le=5)]
_Mode = Literal["anchored", "best"]
_Scope = Literal["finite", "all"]


def _load(kit, file):
    # Only server-defined modules are loaded. The graph replay adds its
    # discovery directories to sys.path at import time, so restore it here.
    spec = importlib.util.spec_from_file_location(f"kit_{kit}_{file}", _KITS / kit / f"{file}.py")
    module = importlib.util.module_from_spec(spec)
    saved = sys.path[:]
    try:
        spec.loader.exec_module(module)
    finally:
        sys.path[:] = saved
    return module


@tool
@validate_call(config=_STRICT)
def rule90_intersection(times: Annotated[list[_Time], Field(min_length=1, max_length=64)]) -> dict[str, Any]:
    """Count common live sites for single-seed Rule 90 on the infinite line.
    Give 1 to 64 nonnegative times. Sites are listed only for counts up to 256.
    The fraction is relative to the first supplied row.
    """
    from fractions import Fraction

    geometry = _load("overlap", "geometry")
    count = geometry.size(times)
    return {
        "count": count,
        "fraction_of_first": str(Fraction(count, 1 << times[0].bit_count())),
        "sites": sorted(geometry.sites(times)) if count <= 256 else None,
    }


@tool
@validate_call(config=_STRICT)
def rule90_spectrum(multiplier: Annotated[StrictInt, Field(ge=1, le=4095)]) -> dict[str, Any]:
    """Find all positive overlap fractions 2^(-e) between Rule 90 times n and m*n for n>0.
    For a cofinite spectrum each residue i contributes minima[i] + k*modulus for k>=0.
    Witness times are hexadecimal strings. The conductor starts the uninterrupted tail.
    """
    m = multiplier
    if not m % 2:
        return {"kind": "empty", "exponents": []}
    if not m & (m + 1):
        return {"kind": "full_only", "exponents": [0], "witness_times_hex": ["0x1"]}
    geometry = _load("overlap", "geometry")
    records = geometry.spectrum(m)
    losses = []
    witnesses = []
    for i, record in enumerate(records):
        if record is None:
            raise ValueError("unreachable residue in non-Mersenne spectrum")
        loss, n = record
        if (n <= 0 or loss % len(records) != i
                or geometry.size([n, m*n]) << loss != geometry.size([n])):
            raise ValueError("inconsistent spectrum witness")
        losses.append(loss)
        witnesses.append(hex(n))
    return {"kind": "cofinite", "modulus": len(records), "minima": losses,
            "conductor": 1 + max(losses) - len(records), "witness_times_hex": witnesses}


@tool
@validate_call(config=_STRICT)
def stern_moments(
    order: Annotated[StrictInt, Field(ge=1, le=16)],
    depth: Annotated[StrictInt, Field(ge=0, le=64)],
    weight: Annotated[StrictInt, Field(ge=-1024, le=1024)] = 2,
) -> dict[str, Any]:
    """Compute weighted Stern sums at depths 0 through depth as decimal strings.
    At depth d each ordered tuple of 'order' times below 2^d sharing 2^j Rule 90
    sites contributes weight^j. Use 1 for compatible tuple counts or 2 for Stern moments.
    """
    transfer = _load("overlap", "geometry").transfer(order, weight)
    values = [1] * (order + 1)
    terms = [str(values[0])]
    for _ in range(depth):
        values = [sum(a*b for a, b in zip(row, values, strict=True)) for row in transfer]
        terms.append(str(values[0]))
    return {"terms": terms, "first_depth": 0}


@tool
@validate_call(config=_STRICT)
def graph_stack(
    width: Annotated[StrictInt, Field(json_schema_extra={"enum": [5, 7, 11]})],
    masks: Annotated[list[Annotated[StrictInt, Field(ge=0, le=2047)]], Field(min_length=1, max_length=32)],
) -> dict[str, Any]:
    """Test whether all stacks of cycles have signed independent-set count Z=1.
    Each gap can use any supplied mask. Bit i permits shift i modulo width.
    Returns a quotient check count or a failing word and its independently computed Z.
    """
    answer = _load("graphs", "replay").query(width, masks)
    if not answer["all_heights"]:
        answer["word"] = list(answer["word"])
        answer["layers"] = len(answer["word"]) + 1
    return answer


@tool
@validate_call(config=_STRICT)
def prefix_continuations(
    prefix: Annotated[list[_Int], Field(min_length=1, max_length=15)],
    taps: Annotated[list[_Int], Field(min_length=2, max_length=9)],
    target: _Int | None = None,
) -> dict[str, Any]:
    """Classify next integers for d through 2d-1 terms and a minimal order-d monic law.
    Supply ascending integer polynomial taps ending in 1. Possible next integers are
    base + step*k for integer k except excluded, if any. Test an optional target.
    """
    solver = _load("archive", "prefixes")
    base, step, bad = solver.classify(prefix, taps)
    excluded = str(bad) if bad is not None and (bad - base) % step == 0 else None
    result = {"base": str(base), "step": str(step), "excluded": excluded}
    if target is not None:
        result["target_possible"] = (target - base) % step == 0 and target != bad
    return result


@tool
@validate_call(config=_STRICT)
def spectral_tail_rank(
    n: Annotated[StrictInt, Field(ge=1, le=10**9)],
    p: _Cap,
    signal_cap: _Rational,
    trace_floor: _Rational,
    budget: _Rational,
    tail: _Rational = "0",
    power: Annotated[StrictInt, Field(ge=1, le=16)] = 2,
    other: Annotated[list[Annotated[list[_Cap | _Rational], Field(min_length=2, max_length=2)]],
                     Field(max_length=16)] | None = None,
) -> dict[str, Any]:
    """Find and check the least PSD signal rank under aggregate spectral constraints.
    Use reduced rational strings for traces and the absolute eigenvalue power-sum budget.
    Allow positive trace tail beyond p disturbance eigenvalues. Each extra disturbance is
    [positive_rank_cap, positive_trace_cap]. A null rank means infeasibility.
    """
    solver = _load("spectral", "spectrum")
    goal = dict(n=n, p=p, a=signal_cap, T=trace_floor, budget=budget, tail=tail,
                power=power, other=other or [])
    certificate = solver.propose(goal)
    rank = solver.verify(goal, certificate)
    return {"status": "verified", "rank": rank, "goal": goal, "certificate": certificate}


def _mirror(rule):
    def reverse(i):
        return (i >> 2) | (i & 2) | ((i & 1) << 2)
    return sum(((rule >> reverse(i)) & 1) << i for i in range(8))


def _stability_record(rule, width, mode, scope):
    if scope == "finite":
        path = ROOT / "research" / "accumulation" / "ca" / "certificates.json"
        records = json.loads(path.read_bytes())
        key = rule, width, mode
        for item in records:
            if key == (item["rule"], item["r"], item["mode"]):
                return item
        raise ValueError("no archived finite certificate for this case")
    key = min(rule, _mirror(rule)), width, mode
    for path in sorted((_KITS / "stability" / "proofs").glob("*.json")):
        for item in json.loads(path.read_bytes()):
            if key == (item["rule"], item["width"], item["mode"]):
                return item
    raise ValueError("no all-length certificate for this case")


def _summary(rule, width, mode, scope, record, status):
    canonical = json.dumps(record, sort_keys=True, separators=(",", ":")).encode()
    return {"status": status, "rule": rule, "width": width, "mode": mode,
            "length_scope": scope, "critical_length_limit": record.get("limit"),
            "constant": record["constant" if scope == "finite" else "bound"],
            "certificate_rule": record["rule"], "reflected": record["rule"] != rule,
            "dual_identities": len(record["upper"]),
            "certificate_sha256": hashlib.sha256(canonical).hexdigest()}


@tool
@validate_call(config=_STRICT)
def stability_certificate(rule: _Rule, width: _Width, mode: _Mode, scope: _Scope) -> dict[str, Any]:
    """Look up a stored critical-ring stability certificate summary without replay.
    Finite covers 14 original cases with length limit 36*width. All covers 146 finite
    constants for unbounded lengths, including reflected rules. Missing records raise errors.
    """
    proof = _stability_record(rule, width, mode, scope)
    return _summary(rule, width, mode, scope, proof, "lookup_only")


@tool
@validate_call(config=_STRICT)
def replay_stability(rule: _Rule, width: _Width, mode: _Mode, scope: _Scope) -> dict[str, Any]:
    """Recheck a critical-ring stability constant using NumPy and SciPy.
    Re-solve the original finite cases or Rule 35 at width four (anchored) and check
    the certificate. For all lengths, replay a stored proof with reflection as needed.
    """
    extra = (rule, width, mode, scope) == (35, 4, "anchored", "finite")
    stored = None if extra else _stability_record(rule, width, mode, scope)
    try:
        if scope == "finite":
            solver = _load("finite", "replay")
            proof = solver.solve(rule, width, mode)
            solver.V.accept(proof)
            if proof["constant"] != ("22/3" if extra else stored["constant"]):
                raise ValueError("recomputed optimum differs from the original result")
        else:
            solver = _load("stability", "replay")
            proof = stored
            solver.verify(proof, proof["rule"], width, mode)
    except ImportError as exc:
        raise ToolFailure(Code.UNAVAILABLE, "stability replay requires NumPy and SciPy") from exc
    return _summary(rule, width, mode, scope, proof, "verified")


_CASE_BYTES = 1_048_576


@tool
def case_summary(manifest: dict[str, Any], expected: dict[str, Any]) -> dict:
    """Inventory of a portable research case from its in-memory manifest and an independent expected statement.

    Checks the manifest structure, adapters, versions, dependency order and which nodes match
    the expected goals. Nothing is replayed, and the result says so: run
    `python3 -B companions/discovery/research_case.py check --case CASE --expect EXPECTED.json`
    offline for a replay. Takes no paths, commands or modules from the case.
    """
    size = len(json.dumps([manifest, expected], separators=(",", ":"), ensure_ascii=False).encode())
    if size > _CASE_BYTES:
        raise ToolFailure(Code.LIMIT, "The manifest and expected statement exceed 1 MiB")
    spec = importlib.util.spec_from_file_location("_encabulator_research_case",
                                                  ROOT / "companions" / "discovery" / "research_case.py")
    if not spec or not spec.loader:
        raise ToolFailure(Code.UNAVAILABLE, "research_case.py is missing from this installation")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    try:
        return module.summary(manifest, expected)
    except (module.CaseError, KeyError, TypeError) as error:
        raise ToolFailure(Code.INVALID, f"Invalid case: {error}") from None


_CASE_EXAMPLE = {
    "format": "encabulator/research-case-v1", "source_revision": "example", "producers": {"research_case": 1,
                                                                                         "linear_program": 1},
    "roots": ["lp"],
    "objects": {key * 64: {"path": "objects/" + key * 64, "bytes": 2, "formats": [kind]}
                for key, kind in (("a", "goal"), ("b", "evidence"), ("c", "policy"))},
    "nodes": [{"id": "lp", "adapter": "linear_program", "adapter_version": 1, "scope": "exact standard-form LP",
               "goal_ref": {"sha256": "a" * 64, "bytes": 2, "format": "goal"},
               "evidence_ref": {"sha256": "b" * 64, "bytes": 2, "format": "evidence"},
               "policy_ref": {"sha256": "c" * 64, "bytes": 2, "format": "policy"},
               "allowed_assumptions": [], "parents": [], "parameters": {}, "checker_sha256": "d" * 64}]}

EXAMPLES = {
    "case_summary": {"manifest": _CASE_EXAMPLE, "expected": {
        "format": "encabulator/research-case-expected-v1", "requested": ["lp"],
        "nodes": {"lp": {"adapter": "linear_program", "goal_sha256": "a" * 64, "allowed_assumptions": []}}}},
    "rule90_intersection": {"times": [15, 23, 27]},
    "rule90_spectrum": {"multiplier": 21},
    "stern_moments": {"order": 3, "depth": 4, "weight": 1},
    "graph_stack": {"width": 11, "masks": [5, 199, 341]},
    "prefix_continuations": {"prefix": [2, 6, 19, 45, 110, 282, 730],
                             "taps": [-4, -2, 0, -2, 1], "target": 1861},
    "spectral_tail_rank": {"n": 4, "p": 1, "signal_cap": "3", "trace_floor": "12",
                           "budget": "84", "tail": "1"},
    "stability_certificate": {"rule": 43, "width": 2, "mode": "anchored", "scope": "finite"},
    "replay_stability": {"rule": 43, "width": 2, "mode": "anchored", "scope": "all"},
}
OPTIONAL = {"replay_stability": "NumPy and SciPy"}
