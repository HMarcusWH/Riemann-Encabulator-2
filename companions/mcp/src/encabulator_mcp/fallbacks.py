"""Static exact routes. Run applicability checks only inside the limited worker."""
from dataclasses import dataclass
from fractions import Fraction
from typing import Callable

from .failures import Code, ToolFailure


@dataclass(frozen=True)
class Route:
    source: str
    on: Code
    target: str
    method: str
    check: Callable[[dict], dict]

    def describe(self):
        return {"tool": self.target, "method": self.method, "exact": True}


class Blocked(Exception):
    """An unmet or undecidable premise is never an actionable recommendation."""

    def __init__(self, reason, message, **context):
        super().__init__(message)
        self.details = {"reason": reason, "message": message, **context}


def _leading_minors(arguments):
    from . import exact
    from .worker import REQUEST_LIMIT, encode

    # Parsing can overflow before the native solver sees a later invalid entry
    # or tests symmetry. Validate the whole original input before giving advice.
    try:
        rows = exact._matrix(arguments["matrix"])
    except ValueError as exc:
        raise ToolFailure(Code.INVALID, str(exc)) from exc
    n = len(rows)
    if len(rows[0]) != n or any(rows[i][j] != rows[j][i] for i in range(n) for j in range(i)):
        raise ToolFailure(Code.INVALID, "Expected a square symmetric matrix")

    # The largest follow-up must fit too. Leave room for the JSON-RPC envelope.
    request = {"operation": "determinant", "matrix": arguments["matrix"]}
    if len(encode(request)) + 1024 > REQUEST_LIMIT:
        raise Blocked("REQUEST_LIMIT", "Too little space for a full determinant request.")

    # Unpivoted elimination: the first k pivots multiply to the kth leading
    # determinant. Check nonvanishing and widths in one bounded cubic pass.
    # No pivoting, no determinant values returned and no substitute tool call.
    work = exact._budget()
    product = Fraction(1)
    try:
        for i, row in enumerate(rows):
            pivot = row[i]
            if not pivot:
                raise Blocked("ZERO_LEADING_MINOR",
                              f"Leading minor {i + 1} is zero. Sign changes cannot certify "
                              "inertia by this rule. Use a pivoted exact method.", order=i + 1)
            product = work.mul(product, pivot)
            for lower in rows[i + 1:]:
                if lower[i]:
                    factor = work.div(lower[i], pivot)
                    for j in range(i + 1, n):
                        lower[j] = work.sub(lower[j], work.mul(factor, row[j]))
    except exact._engine().BudgetStop as exc:
        raise Blocked("CHECK_LIMIT", "The bounded leading-minor check ran out of capacity. "
                      "No alternative was established.") from exc

    return {
        "operation": "determinant", "requires": ["square_symmetric", "nonzero_leading_minors"],
        "matrix": "original_top_left_k_by_k", "orders": list(range(1, n + 1)),
        "combine": {"initial_sign": 1, "negative": "sign_changes", "positive": "sign_preservations",
                    "zero": 0, "stop_on": ["error", "zero_minor"]},
        "can_establish": "inertia_counts", "preserves_native_certificate": False,
        "guidance": (
            "For inertia counts only, call exact_matrix with operation=determinant on each "
            f"leading k by k block of the original symmetric matrix, k=1..{n}. "
            "Stop on any error or zero minor. Starting with +1, count successive sign changes "
            "in the exact values. Each change gives one negative eigenvalue, each unchanged "
            "sign one positive eigenvalue. Nullity is zero. "
            "This does not certify the permutation or L D L^T factors."
        ),
    }


# Add independent, server-owned entries here. Never infer a route from text
# or an untrusted tool name, and never retry a tool on the caller's behalf.
ROUTES = (Route("core_inertia", Code.CAPACITY, "exact_matrix", "leading_principal_minors",
                _leading_minors),)


def catalogue():
    return [{"source": route.source, "on": route.on, **route.describe()} for route in ROUTES]


def advise(name, arguments, failure):
    alternatives, blocked = [], []
    for route in ROUTES:
        if (route.source, route.on) != (name, failure.code):
            continue
        try:
            details = route.check(arguments)
        except Blocked as exc:
            blocked.append({"method": route.method, **exc.details})
        except ToolFailure as exc:
            return exc  # A stronger diagnosis, e.g. invalid original input.
        else:
            alternatives.append({**details, **route.describe()})
    if not alternatives and not blocked:
        return failure
    return ToolFailure(failure.code, str(failure), stage=failure.stage,
                       alternatives=alternatives, blocked=blocked)
