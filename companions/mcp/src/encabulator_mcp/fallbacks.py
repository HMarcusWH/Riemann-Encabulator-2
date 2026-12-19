"""Static exact routes. Run applicability checks only inside the limited worker."""
from dataclasses import dataclass
from typing import Callable

from pydantic import ValidationError

from . import reductions
from .failures import Code, ToolFailure
from .reductions import Blocked, Plan


@dataclass(frozen=True)
class Route:
    source: str
    on: Code
    target: str
    method: str
    check: Callable[[dict], Plan | None]
    after: str | None = None

    def describe(self):
        return {"tool": self.target, "method": self.method, "exact": True}


def _routes():
    # Keep one-way reductions to portable tools. No retries, fallback cycles
    # or routes on rejected evidence, unknown errors or worker interruptions.
    yield Route("core_inertia", Code.CAPACITY, "exact_matrix", "leading_principal_minors", reductions.leading_minors)
    yield Route("core_inertia", Code.CAPACITY, "exact_matrix", "symmetric_block_pivots", reductions.block_inertia,
                after="ZERO_LEADING_MINOR")
    yield Route("core_inertia", Code.UNAVAILABLE, "exact_matrix", "symmetric_block_pivots", reductions.block_inertia)
    for code in (Code.CAPACITY, Code.UNAVAILABLE):
        for name, method, check in (
            ("core_linear", "rational_elimination", reductions.linear),
            ("core_schur", "forced_observation", reductions.schur),
            ("core_witness_check", "witness_product", reductions.witness),
            ("core_rank_check", "minor_and_span", reductions.rank_check),
            ("core_gram", "two_column_gram", reductions.gram),
            ("core_weighted_gram", "signed_weighted_product", reductions.weighted_gram),
            ("core_pick", "cauchy_product", reductions.pick),
            ("core_laplace", "laplace_moments", reductions.laplace),
            ("core_eigenvalue", "shifted_inertia", reductions.bracket),
            ("core_polynomial", "vandermonde", reductions.interpolate),
            ("core_hermite", "confluent_vandermonde", reductions.interpolate),
        ):
            yield Route(name, code, "exact_matrix", method, check)
        for op in ("gram", "inertia", "solve"):
            yield Route("complex_" + op, code, "exact_matrix", "realification",
                        lambda a, op=op: reductions.complex_matrix(a, op))
        yield Route("core_polynomial", code, "exact_polynomial", "rational_polynomial", reductions.polynomial)
        yield Route("arbitrary_arithmetic", code, "exact_arithmetic", "binary_rationals", reductions.arithmetic)
        yield Route("validated_interval", code, "exact_interval", "interval_image", reductions.interval)
        yield Route("native_orbit", code, "check_recurrence", "monic_orbit", reductions.law)
        yield Route("native_observable", code, "check_recurrence", "monic_observable", reductions.law)
        yield Route("native_observable", code, "discover_recurrence", "observable_dependence",
                    lambda a: reductions.law(a, discover=True))
        yield Route("native_conjecture", code, "fit_recurrence", "integer_sample_fit", reductions.conjecture)
        yield Route("native_filter", code, "exact_polynomial", "filter_convolution", reductions.filter_product)
    yield Route("finite_threshold", Code.UNAVAILABLE, "threshold_determinant", "strict_interlacing", reductions.threshold)
    yield Route("finite_mobius", Code.UNAVAILABLE, "signed_mobius_sums", "open_cell_sieve", reductions.mobius)
    yield Route("screened_recurrence", Code.UNAVAILABLE, "discover_recurrence", "model_dependence", reductions.screened)
    yield Route("screened_recurrence", Code.UNAVAILABLE, "fit_recurrence", "sample_fit",
                lambda a: reductions.screened(a, samples=True))
    yield Route("lean_recurrence", Code.UNAVAILABLE, "check_recurrence", "rational_identity", reductions.lean)
    for name in ("admit_proof", "verify_native", "lean_export"):
        yield Route(name, Code.UNAVAILABLE, "verify_proof", "closed_python_replay", reductions.proof)
    yield Route("domain_call", Code.UNAVAILABLE, "exact_polynomial", "portable_algebra", reductions.algebra)


ROUTES = tuple(_routes())


def catalogue():
    return [{"source": route.source, "on": route.on, **route.describe(),
             **({"after": route.after} if route.after else {})} for route in ROUTES]


def _check_request(tool, request):
    from .registry import load_group, model
    group = {"verify_proof": "proofs", "check_recurrence": "discovery",
             "discover_recurrence": "discovery", "fit_recurrence": "discovery"}.get(tool, "exact")
    load_group(group)
    reductions.fits(request)
    try:
        model(tool).model_validate(request, strict=True)
    except ValidationError as exc:
        raise Blocked("TARGET_LIMIT", "The proposed call exceeds the target schema.") from exc


def advise(name, arguments, failure):
    routes = [r for r in ROUTES if (r.source, r.on) == (name, failure.code)]
    if not routes:
        return failure
    from . import exact
    from .registry import TOOLS, model, modules

    if name not in TOOLS:  # Direct use outside an already initialized worker.
        modules()
    try:
        args = model(name).model_validate(arguments, strict=True).model_dump()
    except ValidationError:
        return ToolFailure(Code.INVALID, "Invalid source arguments")
    alternatives, blocked = [], []
    for route in routes:
        if route.after and not any(b["reason"] == route.after for b in blocked):
            continue
        try:
            plan = route.check(args)
            if plan is None:
                continue
            _check_request(route.target, plan.request)
        except Blocked as exc:
            blocked.append({"method": route.method, **exc.details})
        except exact._engine().BudgetStop:
            blocked.append({"method": route.method, "reason": "CHECK_LIMIT",
                            "message": "The exact applicability check exhausted its arithmetic budget."})
        except ToolFailure as exc:
            return exc
        except ValueError as exc:
            return ToolFailure(Code.INVALID, str(exc))
        else:
            details = {**plan.details, **route.describe(), "argument_names": sorted(plan.request)}
            if "operation" in plan.request:
                details["operation"] = plan.request["operation"]
            alternatives.append(details)
    return ToolFailure(failure.code, str(failure), stage=failure.stage,
                       alternatives=alternatives, blocked=blocked)
