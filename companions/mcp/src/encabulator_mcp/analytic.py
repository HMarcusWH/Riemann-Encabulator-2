"""Finite analytical certificates and exact checks on caller-supplied bounds."""

from fractions import Fraction
from functools import lru_cache
from math import ceil
import re
import sys
from typing import Annotated, Any, Literal

from typing_extensions import TypedDict

from pydantic import Field, StrictBool, StrictInt, StrictStr

from .failures import Code, ToolFailure
from .registry import ROOT, tool


Document = dict[str, Any]
Rational = Annotated[StrictStr, Field(max_length=512, pattern=r"^-?(0|[1-9][0-9]*)(/[1-9][0-9]*)?$")]
Dimension = Annotated[StrictInt, Field(ge=1, le=10**9)]
Cap = Annotated[StrictInt, Field(ge=0, le=10**9)]
Interval = Annotated[list[Rational], Field(min_length=2, max_length=2)]
Factors = Annotated[list[list[Rational]], Field(max_length=64)]
Profile = Literal[
    "spectral-inertia", "spectral-complement", "spectral-schur-germ", "spectral-sectors",
    "spectral-auto", "uniform-positive", "delayed-jets", "causal-neumann", "uncertain-jets",
    "signed-comb", "reciprocal-ray", "nested-compression", "power-energy",
    "literal-ramp-energy", "literal-ramp-moment", "weil-direction", "canonical-weil-source",
    "trace-rank", "hidden-rank", "positive-real-filter",
]


@lru_cache(maxsize=1)
def _api():
    # The companion imports its sibling modules by name. This runs in a disposable worker.
    path = str(ROOT / "companions/discovery/analysis")
    if path not in sys.path:
        sys.path.insert(0, path)
    import analysis_cli
    return analysis_cli


def _rational(token: str) -> Fraction:
    if (type(token) is not str or len(token) > 512
            or not re.fullmatch(r"-?[0-9]+(/[1-9][0-9]*)?", token)):
        raise ValueError("use a rational string such as '3' or '-1/2'")
    value = Fraction(token)
    if str(value) != token:
        raise ValueError("reduce fractions and omit denominator one")
    return value


def _document(value: Document) -> None:
    """Apply the same JSON number policy as the analytical file reader."""
    def walk(v, depth):
        if depth > 48:
            raise ValueError("analytical document nested too deeply")
        if type(v) is dict:
            for name, child in v.items():
                if type(name) is not str:
                    raise ValueError("expected string keys")
                walk(child, depth + 1)
        elif type(v) is list:
            for child in v:
                walk(child, depth + 1)
        elif type(v) is int:
            if v.bit_length() > 2130 or len(str(v)) > 640:
                raise ValueError("analytical integer limit")
        elif type(v) not in (str, bool, type(None)):
            raise ValueError("use integer indices and reduced rational strings")
    if type(value) is not dict:
        raise ValueError("expected a JSON object")
    walk(value, 0)
    if len(_api().wire(value)) > 256 * 1024:
        raise ToolFailure(Code.LIMIT, "analytical document exceeds the MCP request limit")


@tool
def analytical_examples(kind: Profile | None = None) -> Document:
    """List runnable goals for all analytical profiles or select a kind. Pass a goal to prove_analysis."""
    api = _api()
    if kind is not None and kind not in api.PROFILES:
        raise ValueError("unknown analytical profile")
    goals = api.samples() if kind is None else api.PROFILES[kind].samples()
    # The ramp module's own examples illustrate the second moment only.
    goals = [*goals, {"kind": "literal-ramp-moment", "lower": 4, "upper": 8}]
    return {"goals": [g for g in goals if kind is None or g["kind"] == kind]}


@tool
def prove_analysis(goal: Document) -> Document:
    """Construct and replay a certificate for one analytical goal or {"kind":"all","goals":[...]}.
    Use analytical_examples for input shapes. Keep your original goal for verify_analysis.
    Rational data must be reduced strings. Conditional results retain their premises.
    """
    _document(goal)
    api = _api()
    try:
        evidence = api.construct(goal)
        report = api.replay(goal, evidence)
    except ArithmeticError as exc:
        # Search exhaustion supplies no certificate for or against the claim.
        return api.failure_report(exc, proposing=True)
    except (TypeError, KeyError, IndexError, AttributeError) as exc:
        raise ValueError("malformed analytical goal") from exc
    # Keep successful proof outputs usable as inputs to a second tool call.
    if len(api.wire({"goal": goal, "evidence": evidence})) > 248 * 1024:
        raise ToolFailure(Code.LIMIT, "receipt exceeds replay input budget. Split the batch or narrow the goal")
    return {**report, "goal": goal, "evidence": evidence}


@tool
def verify_analysis(goal: Document, evidence: Document, allow_bounds: StrictBool = False) -> Document:
    """Replay an encabulator/analysis/1 envelope against an independently retained goal.
    Opt into filter bounds only for a positive-real-filter interval. Changed goals fail.
    """
    _document(goal)
    _document(evidence)
    try:
        return _api().replay(goal, evidence, allow_bounds=allow_bounds)
    except (ArithmeticError, TypeError, KeyError, IndexError, AttributeError) as exc:
        raise ValueError("analytical evidence invalid or beyond the replay budget") from exc


@tool
def hidden_rank(n: Dimension, p: Cap, a: Rational, T: Rational, F: Rational,
                positive_multiplicity: Dimension | None = None) -> Document:
    """Find the least rank of PSD A for n-dimensional Hermitian pairs with tr(A) <= a,
    tr(A+B) >= T, squared Frobenius norm <= F and positive index of B <= p.
    Use reduced rational strings. Optional positive_multiplicity must divide n.
    """
    goal = {"kind": "hidden-rank", "n": n, "p": p, "a": a, "T": T, "F": F}
    if positive_multiplicity is not None:
        goal["positive_multiplicity"] = positive_multiplicity
    return prove_analysis(goal)


@tool
def signed_comb(spacing_inverse: Literal[4, 8],
                gap_steps: Annotated[StrictInt, Field(ge=4, le=32)]) -> Document:
    """Check finite signed Fourier feasibility at spacing 1/m, m=4 or 8.
    Supply m <= gap_steps <= m^2/2. A negative decision includes a degree obstruction.
    Any continuous lift is conditional on its stated premises.
    """
    return prove_analysis({"kind": "signed-comb", "query": "feasibility/1",
                           "spacing_inverse": spacing_inverse, "gap_steps": gap_steps})


@tool
def trace_rank(dimension: Annotated[StrictInt, Field(ge=1, le=24)], signal: Factors,
               plus: Factors, minus: Factors, use_span: StrictBool = False) -> Document:
    """Verify a rank bound from rational vector rows. A sums signal outer products.
    B subtracts negative outer products from positive ones. At most 64 total rows.
    Set use_span to certify a potentially smaller positive-index cap from the plus span.
    """
    if type(use_span) is not bool:
        raise ValueError("use_span must be a boolean")
    goal = {"kind": "trace-rank", "dimension": dimension,
            "signal": signal, "plus": plus, "minus": minus}
    if use_span:
        goal["positive_cap"] = "span-v1"
    return prove_analysis(goal)


@tool
def trace_rank_bound(a: Rational, b: Rational, F: Rational, p: Cap, weight: Rational) -> Document:
    """Evaluate the conditional scalar rank bound with relative weight >= 1.
    Assume PSD A and Hermitian B with traces a,b, squared Frobenius norm of A+B
    equal to F and positive index of B at most p. Use trace_rank to verify factors.
    """
    a0, b0, energy, lam = map(_rational, (a, b, F, weight))
    if type(p) is not int or not 0 <= p <= 10**9 or min(a0, energy) < 0 or lam < 1:
        raise ToolFailure(Code.INVALID, "invalid trace, energy, positive cap or relative weight")
    if energy == 0:
        if a0 + b0:
            raise ToolFailure(Code.INVALID, "zero energy requires zero total trace")
    elif b0 > 0 and (p * energy < b0**2 or (p * energy == b0**2 and a0)):
        raise ToolFailure(Code.INVALID, "inconsistent signed moments")
    _api()
    import rankbound
    score = rankbound._bound(a0, b0, energy, p, lam)
    return {"status": "conditional", "rank_lower": max(0, ceil(score)), "score": str(score),
            "premise": "The caller must establish the matrix and moment assumptions."}


_PSD_PREMISE = "Self-adjoint H, orthogonal P, norm((I-P)H) <= eta and shifted core >= gamma I."


def _psd(epsilon, eta, gamma):
    shift, norm, floor = map(_rational, (epsilon, eta, gamma))
    if not 0 <= norm < shift or floor < 0:
        raise ToolFailure(Code.INVALID, "require 0 <= eta < epsilon and gamma >= 0")
    # Exact Python form of the analytic-core psd_budget criterion.
    g = min(floor, 2 * shift)
    margin = g * (shift - g / 4) - norm**2
    return {"status": "conditional" if margin >= 0 else "inconclusive",
            "sufficient": margin >= 0, "margin": str(margin)}


@tool
def psd_budget(epsilon: Rational, eta: Rational, gamma: Rational) -> Document:
    """Test a sufficient condition for H + epsilon I to be positive semidefinite.
    Supply a positive shift, whole-complement norm bound 0 <= eta < epsilon and
    shifted core floor gamma >= 0. Failure of this scalar test is inconclusive.
    """
    return {**_psd(epsilon, eta, gamma), "premise": _PSD_PREMISE}


class PsdItem(TypedDict):
    id: Annotated[StrictStr, Field(min_length=1, max_length=64)]
    epsilon: Rational
    eta: Rational
    gamma: Rational


@tool
def psd_budget_batch(items: Annotated[list[PsdItem], Field(min_length=1, max_length=128)]) -> Document:
    """psd_budget on up to 128 items in one worker, each with its exact margin.
    Results keep input order and ids, which must be unique. An item with an invalid premise
    reports status invalid_input and leaves its siblings unchanged. Use native_analytic_batch
    for the decision alone in 128-bit arithmetic; this sweep uses exact Fractions.
    """
    ids = [item["id"] for item in items]
    if len(set(ids)) != len(ids):
        raise ToolFailure(Code.INVALID, "item ids must be unique")
    results = []
    for item in items:
        try:
            results.append({"id": item["id"], **_psd(item["epsilon"], item["eta"], item["gamma"])})
        except ToolFailure as failure:
            results.append({"id": item["id"], "status": "invalid_input", "error": str(failure)})
        except ValueError as error:
            results.append({"id": item["id"], "status": "invalid_input", "error": str(error)})
    counts = {}
    for result in results:
        counts[result["status"]] = counts.get(result["status"], 0) + 1
    return {"results": results, "counts": counts, "premise": _PSD_PREMISE}


@tool
def signed_sum(weights: list[Rational], values: list[Rational], radii: list[Rational],
               bias: Rational = "0", tail: Rational | None = None) -> Document:
    """Enclose a signed sum with absolute errors on weights and a bias radius.
    Omit tail for only the finite part. An explicit absolute tail bound is an assumption.
    """
    _api()
    import signed_sums
    result = signed_sums.enclose_sum(
        list(map(_rational, weights)), list(map(_rational, values)),
        radii=list(map(_rational, radii)), bias=_rational(bias),
        tail=None if tail is None else _rational(tail))
    return {"status": "conditional" if tail is not None else "finite",
            **{k: list(map(str, v)) if isinstance(v, tuple) else str(v) for k, v in result.items()}}


@tool
def gaussian_weights(knots: Annotated[list[Interval], Field(min_length=2, max_length=1024)],
                     decay: Interval, bits: Annotated[StrictInt, Field(ge=1, le=400)] = 128) -> Document:
    """Enclose integrals of exp(-a*x^2) between ordered knot intervals in [-1,1].
    Decay a is a rational interval in [0,40]. Use returned weights and radii with signed_sum.
    """
    _api()
    import signed_sums
    weights, radii = signed_sums.gaussian_weights(
        [list(map(_rational, pair)) for pair in knots], list(map(_rational, decay)), bits=bits)
    return {"weights": list(map(str, weights)), "radii": list(map(str, radii))}


@tool
def eigenvalue_bracket(enclosure: Annotated[list[list[Interval]], Field(min_length=1, max_length=9)],
                       lower: Rational, upper: Rational,
                       refine_steps: Annotated[StrictInt, Field(ge=0, le=128)] = 0) -> Document:
    """Prove strict bounds on the smallest eigenvalue of a symmetric interval matrix.
    Provide a square grid of rational [lo, hi] entries and a starting bracket. Optionally
    refine before replaying the lower factorization and upper Rayleigh witness.
    """
    _api()
    import matrix_bounds
    if type(refine_steps) is not int or not 0 <= refine_steps <= 128:
        raise ToolFailure(Code.INVALID, "invalid step count")
    if refine_steps:
        lower, upper = matrix_bounds.refine(enclosure, lower, upper, steps=refine_steps)
    certificate = matrix_bounds.prepare(enclosure, lower, upper)
    result = matrix_bounds.verify(enclosure, lower, upper, certificate)
    return {"status": "established", "certificate": certificate, **result}


Square = Annotated[list[Annotated[list[Rational], Field(min_length=1, max_length=9)]], Field(min_length=1, max_length=9)]


@tool
def affine_matrix_bound(midpoint: Square, parameters: Annotated[list[Document], Field(max_length=8)],
                        remainder_radius: Square, lower: Rational, source_claim: StrictStr | None = None,
                        detail: StrictBool = False) -> Document:
    """Prove H(t) + E - lower*I positive definite on a whole affine family, keeping shared parameters.

    H(t) = midpoint + sum t_i B_i for parameters {id, lo, hi, matrix} (at most eight; a fixed
    interval is one value), with |E_ij| <= remainder_radius_ij. Every vertex of the parameter box
    is checked exactly (at most 256), by LDL, the weighted diagonal bound or sign corners. An
    entrywise box would forget the sharing and can fail where the family holds. A negative answer
    gives a legal point, a realizable remainder and a direction. A parameter may declare a source
    t = p(s) of degree at most 2, whose range the declared interval must enclose; a nonlinear
    source without one is refused. source_claim keeps an arithmetic application conditional.
    """
    goal = {"format": "encabulator/affine-matrix-goal-v1", "midpoint": midpoint, "parameters": parameters,
            "remainder_radius": remainder_radius, "lower": lower}
    if source_claim is not None:
        goal["source_claim"] = source_claim
    checker = _engine("_encabulator_affine_check", "verification/check_affine_matrix_bound.py")
    proposer = _engine("_encabulator_affine", "companions/discovery/analysis/affine_family.py")
    try:
        checker.read_goal(goal)
    except (checker.Rejected, ZeroDivisionError) as error:
        raise ToolFailure(Code.INVALID, str(error)) from None
    evidence = proposer.propose(goal)
    try:
        replay = checker.check(goal, evidence)
    except checker.Rejected as error:
        raise ToolFailure(Code.REJECTED, f"The proposed evidence did not replay: {error}") from None
    wire = checker.canonical(evidence)
    import hashlib
    result = {"status": evidence["status"], "verified": True, "replay": replay,
              "problem_sha256": evidence["problem_sha256"], "evidence_sha256": hashlib.sha256(wire).hexdigest(),
              "evidence_bytes": len(wire), "assumptions": evidence["assumptions"]}
    if detail and len(wire) <= 384 * 1024:
        result["evidence"] = evidence
    return result


@lru_cache(maxsize=4)
def _engine(name, relative):
    import importlib.util
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    if not spec or not spec.loader:
        raise ToolFailure(Code.UNAVAILABLE, f"{relative} is missing from this installation")
    module = importlib.util.module_from_spec(spec)
    saved = sys.path[:]
    try:
        spec.loader.exec_module(module)
    finally:
        sys.path[:] = saved
    return module


_SAMPLE = {"kind": "hidden-rank", "n": 4, "p": 1, "a": "3", "T": "12", "F": "84"}
_DIGEST = "69aa502456be98da0da1305c042cb5c1a34cdbdb7680eb62742ac818e9dd29eb"
EXAMPLES = {
    "analytical_examples": {"kind": "spectral-inertia"},
    "prove_analysis": {"goal": _SAMPLE},
    "verify_analysis": {"goal": _SAMPLE, "evidence": {
        "format": "encabulator/analysis/1", "target": _DIGEST,
        "proofs": {_DIGEST: {"rank": 3, "signal_trace": "3", "dual": ["3/2", "9"]}}}},
    "hidden_rank": {"n": 10**9, "p": 100, "a": "100", "T": "100", "F": "1/100"},
    "signed_comb": {"spacing_inverse": 8, "gap_steps": 17},
    "trace_rank": {"dimension": 4, "signal": [["1","0","0","0"], ["0","1","0","0"],
                   ["0","0","1","0"]], "plus": [["0","0","0","3"]], "minus": []},
    "trace_rank_bound": {"a": "3", "b": "9", "F": "84", "p": 1, "weight": "9"},
    "psd_budget": {"epsilon": "5", "eta": "3", "gamma": "2"},
    "psd_budget_batch": {"items": [{"id": "a", "epsilon": "5", "eta": "3", "gamma": "2"},
                                   {"id": "b", "epsilon": "5", "eta": "3", "gamma": "1"},
                                   {"id": "c", "epsilon": "1", "eta": "1", "gamma": "0"}]},
    "signed_sum": {"weights": ["1","-2"], "values": ["3","1"], "radii": ["0","1/4"]},
    "gaussian_weights": {"knots": [["-1","-1"], ["0","0"], ["1","1"]], "decay": ["1","1"]},
    "eigenvalue_bracket": {"enclosure": [[["2","2"], ["1","1"]], [["1","1"], ["2","2"]]],
                           "lower": "0", "upper": "2", "refine_steps": 24},
    "affine_matrix_bound": {"midpoint": [["1", "0"], ["0", "1"]],
                            "parameters": [{"id": "t", "lo": "-2/3", "hi": "2/3", "matrix": [["1", "1"], ["1", "-1"]]}],
                            "remainder_radius": [["0", "0"], ["0", "0"]], "lower": "0"},
}
OPTIONAL = {}
