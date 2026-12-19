"""Bounded mathematical preconditions and caller-directed reductions.

A Plan contains one concrete target request for schema and size checks. For
multi-call recipes this is the largest request, or each other request is
separately bounded. Only the server-authored instructions go on the wire.
"""

from dataclasses import dataclass
from fractions import Fraction

from .failures import Code, ToolFailure


@dataclass(frozen=True)
class Plan:
    request: dict
    details: dict


class Blocked(Exception):
    """An unmet or undecidable premise is never an actionable recommendation."""

    def __init__(self, reason, message, **context):
        super().__init__(message)
        self.details = {"reason": reason, "message": message, **context}


def leading_minors(arguments):
    from . import exact

    # Parsing can overflow before the native solver sees a later invalid entry
    # or tests symmetry. Validate the whole original input before giving advice.
    rows = exact._matrix(arguments["matrix"])
    exact._symmetric(rows)
    n = len(rows)
    request = {"operation": "determinant", "matrix": arguments["matrix"]}
    fits(request)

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
                              f"Leading minor {i + 1} is zero. Sign changes alone cannot certify "
                              "inertia by this rule.", order=i + 1)
            product = work.mul(product, pivot)
            for lower in rows[i + 1:]:
                if lower[i]:
                    factor = work.div(lower[i], pivot)
                    for j in range(i + 1, n):
                        lower[j] = work.sub(lower[j], work.mul(factor, row[j]))
    except exact._engine().BudgetStop as exc:
        raise Blocked("CHECK_LIMIT", "The bounded leading-minor check ran out of capacity. "
                      "No alternative was established.") from exc

    return _plan(
        request, ["square_symmetric", "nonzero_leading_minors"], "inertia_counts",
        "For inertia counts only, call exact_matrix with operation=determinant on each "
        f"leading k by k block of the original symmetric matrix, k=1..{n}. "
        "Stop on any error or zero minor. Starting with +1, count successive sign changes "
        "in the exact values. Each change gives one negative eigenvalue, each unchanged "
        "sign one positive eigenvalue. Nullity is zero. "
        "This does not certify the permutation or L D L^T factors.",
        matrix="original_top_left_k_by_k", orders=list(range(1, n + 1)),
        combine={"initial_sign": 1, "negative": "sign_changes", "positive": "sign_preservations",
                 "zero": 0, "stop_on": ["error", "zero_minor"]},
    )


def fits(request):
    from .worker import REQUEST_LIMIT, encode

    # Leave space for the tool name and JSON-RPC envelope.
    if len(encode(request)) + 1024 > REQUEST_LIMIT:
        raise Blocked("REQUEST_LIMIT", "Too little space for the exact follow-up request.")


def _require(condition, message):
    if not condition:
        raise ToolFailure(Code.INVALID, message)


def _limit(condition, message):
    if not condition:
        raise Blocked("TARGET_LIMIT", message)


def _plan(request, requires, can_establish, guidance, **details):
    # The concrete target is used to check the wire contract, then discarded.
    # Never echo matrices, proof bodies or other caller data into diagnostics.
    return Plan(request, {"requires": requires, "can_establish": can_establish,
                          "guidance": guidance, "preserves_native_certificate": False, **details})


def block_inertia(a):
    from . import exact
    request = {"operation": "inertia", "matrix": a["matrix"]}
    fits(request)
    # Certify that this independent route fits its own arithmetic budget.
    # The error packet never contains the signs computed during this check.
    exact._inertia(exact._matrix(a["matrix"]), exact._budget())
    return _plan(request, ["square_symmetric"], "inertia_counts",
                 "Call exact_matrix with operation=inertia and the unchanged matrix. "
                 "Use positive, negative and zero only. No native factors are certified.")


def linear(a):
    from . import exact
    rows = exact._matrix(a["matrix"])
    request = {"matrix": a["matrix"], "operation": "rank"}
    if a["rhs"] is None:
        return _plan(request, ["rectangular_matrix"], "rank",
                     "Call exact_matrix with operation=rank on the original matrix. "
                     "This supplies neither a native pivot certificate nor a kernel basis.")
    exact._vector(a["rhs"], len(rows), len(rows))
    request.update(operation="solve", rhs=a["rhs"])
    return _plan(request, ["rectangular_matrix", "matching_rhs"], "rank_and_solvability",
                 "Call exact_matrix with operation=solve and the unchanged matrix and rhs. "
                 "Read rank and kind. Check the solution or left obstruction on the original system. "
                 "This omits the native rank certificate and full kernel basis.")


def schur(a):
    from . import exact
    rows = exact._matrix(a["matrix"])
    exact._symmetric(rows)
    exact._vector(a["coupling"], len(rows), len(rows))
    exact._number(a["corner"])
    # If Ax=b, then b is orthogonal to ker(A), so b^T x is well-defined
    # even when A is singular. Failure of consistency supplies an obstruction.
    return _plan({"operation": "observe", "matrix": a["matrix"],
                  "rhs": a["coupling"], "target": a["coupling"]},
                 ["square_symmetric", "matching_coupling"], "schur_scalar_or_resonance",
                 "Call exact_matrix with operation=observe on the original matrix, using coupling "
                 "as both rhs and target. For forced, subtract value from corner exactly. "
                 "For inconsistent, check the left obstruction for resonance. Stop on any other kind. "
                 "No canonical response or negative direction is certified.")


def witness(a):
    from . import exact
    rows = exact._matrix(a["matrix"])
    m, n = len(rows), len(rows[0])
    kind, w = a["kind"], a["witness"]
    size = m if kind == "obstruction" else n
    exact._vector(w, size, size)
    if kind == "negative":
        exact._symmetric(rows)
        _require(a["rhs"] is None, "A negative direction takes no rhs")
    else:
        exact._vector(a["rhs"], m, m)
    if kind == "obstruction":
        request = {"operation": "multiply", "matrix": [w], "other": a["matrix"]}
        test = ("Use [witness] as matrix and the original matrix as other. Require every entry "
                "to vanish and independently check the exact dot product of witness and rhs is nonzero.")
    else:
        request = {"operation": "multiply", "matrix": a["matrix"], "other": [[x] for x in w]}
        test = ("Use the original matrix and the supplied witness as a column for other. " +
                ("Compare the result entrywise to rhs." if kind == "solution" else
                 "Check that the exact dot product of witness and the result is strictly negative."))
    return _plan(request, ["matching_dimensions", kind], "supplied_witness_identity",
                 "Call exact_matrix with operation=multiply. " + test)


def rank_check(a):
    from . import exact
    rows = exact._matrix(a["matrix"])
    m, n = len(rows), len(rows[0])
    r, c = a["row_indices"], a["column_indices"]
    k = len(r)
    if not (len(c) == len(set(r)) == len(set(c)) == k and all(i < m for i in r)
            and all(j < n for j in c) and len(a["coefficients"]) == k * (n-k)):
        raise Blocked("CERTIFICATE_SHAPE", "Check the supplied minor indices and coefficient shape.")
    for value in a["coefficients"]:
        exact._number(value)
    if not k:
        return _plan({"operation": "rank", "matrix": a["matrix"]}, ["empty_minor_and_coefficients"],
                     "zero_rank_check", "Call exact_matrix with operation=rank on the original matrix. "
                     "The empty certificate succeeds exactly for rank zero.")
    minor = [[a["matrix"][i][j] for j in c] for i in r]
    return _plan({"operation": "determinant", "matrix": minor},
                 ["distinct_in_range_indices", "rank_by_nullity_coefficients"], "rank_certificate_identities",
                 "Call exact_matrix with operation=determinant on the specified minor in supplied order. "
                 "Require a nonzero result. For each remaining column in original order, check every entry "
                 "against the exact linear combination of selected columns using the corresponding column "
                 "of the row-major rank-by-nullity coefficients. The minor alone proves only a lower bound.")


def gram(a):
    from . import exact
    n = len(a["x"])
    exact._vector(a["x"], n, n)
    exact._vector(a["y"], n, n)
    exact._number(a["weight"])
    _limit(n <= 24, "The portable Gram matrix accepts at most 24 rows.")
    return _plan({"operation": "gram", "matrix": [list(row) for row in zip(a["x"], a["y"], strict=True)]},
                 ["equal_vector_lengths", "at_most_24_rows"], "gram_entries_and_determinant",
                 "Call exact_matrix with operation=gram on the two columns x and y. "
                 "Compute aa·bb − ab² from the returned matrix. This omits the weighted direction and energy.")


def _portable_rows(rows):
    _limit(all(max(abs(t.numerator), t.denominator) < 10**256 for row in rows for t in row),
           "A derived entry exceeds the portable input width.")
    return [list(map(str, row)) for row in rows]


def weighted_gram(a):
    from . import exact
    n = len(a["weights"])
    x, y, w = (exact._vector(a[key], n, n) for key in ("x", "y", "weights"))
    exact._number(a["scale"])
    _limit(n <= 24, "The portable matrix product accepts at most 24 rows.")
    right = [[wi*xi, wi*yi] for wi, xi, yi in zip(w, x, y, strict=True)]
    return _plan({"operation": "multiply", "matrix": [a["x"], a["y"]], "other": _portable_rows(right)},
                 ["equal_vector_lengths", "at_most_24_rows"], "weighted_gram_determinant_and_energy",
                 "Call exact_matrix with operation=multiply, matrix=[x,y] and rows [wᵢxᵢ,wᵢyᵢ] in other. "
                 "For entries aa, ab and bb compute aa·bb − ab² and energy aa + 2s·ab + s²·bb "
                 "with s=scale. This does not independently replay the ordered minors.")


def pick(a):
    from . import exact
    poles = exact._vector(a["poles"], 1, 24)
    residues = exact._vector(a["residues"], len(poles), len(poles))
    samples = exact._vector(a["samples"], 1, 24)
    _require(all(x < y for x, y in zip(poles, poles[1:])) and not set(poles).intersection(samples),
             "Use strictly increasing poles and samples away from every pole")
    c = [[1 / (p-x) for x in samples] for p in poles]
    weighted = [[r*t for t in row] for r, row in zip(residues, c, strict=True)]
    return _plan({"operation": "multiply", "matrix": _portable_rows(list(zip(*c, strict=True))),
                  "other": _portable_rows(weighted)},
                 ["ordered_poles", "matching_residues", "samples_avoid_poles"], "signed_pick_gram",
                 "Form Cᵢⱼ=1/(poleᵢ−sampleⱼ). Call exact_matrix with operation=multiply on "
                 "matrix=Cᵀ and other=diag(residues)·C. Retain all residue signs. This gives the Gram entries only.")


def laplace(a):
    from . import exact
    nodes = exact._vector(a["nodes"], 1, 24)
    mult = a["multiplicities"]
    _require(len(nodes) == len(mult) == len(set(nodes)) and min(nodes) > 0 and sum(mult) <= 24,
             "Use distinct positive nodes with matching multiplicities totaling at most 24")
    slots = [(x, k) for x, count in zip(nodes, mult, strict=True) for k in range(count)]
    work = exact._budget()
    sign = -1 if a["convention"] == "derivative" else 1

    def entry(x, y, degree):
        rate = work.add(x, y)
        value = work.div(Fraction(1), rate)
        for k in range(1, degree + 1):
            value = work.div(work.mul(value, sign*k), rate)
        return value

    gram = [[entry(x, y, j+k) for y, k in slots] for x, j in slots]
    return _plan({"operation": "determinant", "matrix": _portable_rows(gram)},
                 ["distinct_positive_nodes", "matching_multiplicities"], "laplace_gram_determinant",
                 "List slots (x,j) by node and j=0..multiplicity−1. For slots (x,j),(y,k) use "
                 "(j+k)!/(x+y)^(j+k+1), multiplied by (−1)^(j+k) under derivative convention. "
                 "Call exact_matrix with operation=determinant on these entries. No native replay is implied.")


def bracket(a):
    from . import exact
    form, metric = exact._matrix(a["form"]), exact._matrix(a["metric"])
    exact._symmetric(form)
    low, high = map(exact._number, (a["lower"], a["upper"]))
    n = len(form)
    _require(len(metric) == n and a["index"] <= n and low <= high, "Check dimensions, index and endpoints")
    work = exact._budget()
    _require(exact._inertia([row[:] for row in metric], work)["positive"] == n, "Metric must be positive definite")
    # Congruence by G^(-1/2) justifies the count. No square root is computed.
    for t in (low, high):
        shifted = [[work.sub(x, work.mul(t, y)) for x, y in zip(row, g, strict=True)]
                   for row, g in zip(form, metric, strict=True)]
        fits({"operation": "inertia", "matrix": _portable_rows(shifted)})
        exact._inertia(shifted, work)
    return _plan({"operation": "inertia", "matrix": a["metric"]},
                 ["symmetric_form", "positive_definite_metric", "ordered_endpoints"], "closed_bracket_test",
                 "Call exact_matrix with operation=inertia on metric G and require all positive. "
                 "Repeat on form − tG at both original endpoints. Write N(t)=negative and Z(t)=zero. "
                 "For one-based index i the closed bracket holds exactly when N(lower)<i and "
                 "i≤N(upper)+Z(upper). At a hit the tied indices are N(t)+1 through N(t)+Z(t). "
                 "This tests the input bracket only, without refinement.", shifts=["lower", "upper"])


def polynomial(a):
    from . import exact
    op, x, y = a["operation"], a["values"], a["other"]
    binary = op in ("add", "multiply", "interpolate")
    _require(binary == (y is not None) and (op == "evaluate") == (a["point"] is not None)
             and (op == "evaluate" or a["order"] == 1), "Check the operation, point, order and other polynomial")
    if op == "interpolate":
        return None  # Handled by the interpolation route.
    for value in x + (y or []):
        exact._number(value)
    _limit(max(len(x), len(y or [])) <= 128, "Each portable polynomial accepts up to 128 coefficients.")
    operation = "derivative" if op == "differentiate" else op
    request = {"operation": operation, "coefficients": x}
    if binary:
        request["other"] = y
    if op == "evaluate":
        exact._number(a["point"])
        request["point"] = a["point"]
    return _plan(request, ["ascending_coefficients"], "polynomial_value" if op == "evaluate" else "coefficients",
                 f"Call exact_polynomial with operation={operation} and values as coefficients. " +
                 ("Keep the original point. This recovers only the value, excluding derivative information."
                  if op == "evaluate" else "Keep other unchanged if present. The zero polynomial is ['0']."))


def interpolate(a):
    from math import comb
    from . import exact
    if "nodes" in a:
        nodes, mult, samples = a["nodes"], a["multiplicities"], a["values"]
    elif a["operation"] == "interpolate":
        nodes, mult, samples = a["values"], [1] * len(a["values"]), a["other"]
        _require(a["point"] is None and a["order"] == 1, "Point and order apply to evaluation only")
    else:
        return None
    n = sum(mult)
    _require(len(nodes) == len(mult) and samples is not None and len(samples) == n,
             "Provide one multiplicity per node and exactly their sum in samples")
    xs = exact._vector(nodes, len(nodes), len(nodes))
    _require(len(set(xs)) == len(xs), "Interpolation requires distinct nodes")
    exact._vector(samples, n, n)
    _limit(n <= 24, "The portable interpolation system accepts at most 24 constraints.")
    # Coefficient of t^k in (x+t)^j. A null polynomial of degree < n
    # would have n roots counted with multiplicity, so the system is unique.
    work, matrix = exact._budget(), []
    for x, count in zip(xs, mult, strict=True):
        powers = [Fraction(1)]
        for _ in range(1, n):
            powers.append(work.mul(powers[-1], x))
        for k in range(count):
            row = [Fraction()] * k + [work.mul(comb(j, k), powers[j-k]) for j in range(k, n)]
            matrix.append(row)
    return _plan({"operation": "solve", "matrix": _portable_rows(matrix), "rhs": samples},
                 ["distinct_nodes", "matching_normalized_jets", "at_most_24_constraints"], "interpolating_coefficients",
                 "Call exact_matrix with operation=solve. For each node x in input order and normalized jet k "
                 "from zero to multiplicity minus one, use row j ↦ binom(j,k)·x^(j−k) for j≥k and zero "
                 "otherwise, j=0..n−1. For ordinary interpolation use values as nodes with multiplicity one "
                 "and other as rhs. For Hermite use values as rhs. Require unique and recheck all jets.")


def _profile_number(value):
    # The validated Rational and BigRational profiles accept unreduced n/d.
    # Core, domain and portable wire inputs have stricter canonicality rules.
    try:
        q = Fraction(value)
    except ValueError as exc:
        # A schema-valid BigRational can exceed Python's integer digit limit.
        raise Blocked("TARGET_LIMIT", "Cannot normalize this operand within the conversion limit.") from exc
    _limit(max(abs(q.numerator), q.denominator) < 10**256,
           "A reduced rational component exceeds the portable 256-digit limit.")
    return q


def _profile_plan(request, requires, scope, guidance):
    return _plan(request, requires, scope,
                 "Reduce fractions first. Write integers without /1. " + guidance,
                 normalization="reduced_rationals")


def complex_matrix(a, operation):
    from . import exact
    matrix = a["matrix"]
    n = len(matrix[0])
    _require(all(len(row) == n for row in matrix), "Ragged complex matrix")
    real = [[_profile_number(x) for x, _ in row] for row in matrix]
    imag = [[_profile_number(y) for _, y in row] for row in matrix]
    block = [r + [-y for y in s] for r, s in zip(real, imag, strict=True)]
    block += [s + r for r, s in zip(real, imag, strict=True)]
    request = {"operation": operation, "matrix": [list(map(str, row)) for row in block]}
    requires = ["rectangular_gaussian_rationals"]
    if operation == "inertia":
        # R(A) is symmetric iff A is Hermitian. Over R each complex
        # eigenspace has twice its complex dimension, including ker(A).
        exact._inertia(block, exact._budget())
        requires.append("hermitian")
        scope = "hermitian_inertia_counts"
        rule = "Require all three counts even and halve each, including zero."
    elif operation == "solve":
        rhs = a["rhs"]
        _require(len(rhs) == len(matrix), "Provide one complex pair per row")
        request["rhs"] = [str(_profile_number(pair[i])) for i in (0, 1) for pair in rhs]
        requires.append("matching_rhs")
        scope = "complex_solvability"
        rule = ("Stack real then imaginary parts of rhs. Split solution or left at its midpoint "
                "into real and imaginary parts. Check Ax=b or y* A=0 and y* b≠0.")
    else:
        scope = "hermitian_gram"
        rule = "Read the upper-left and lower-left blocks as the real and imaginary parts of A* A."
    return _profile_plan(request, requires, scope, f"For A=X+iY call exact_matrix with operation={operation} "
                         "on [[X,−Y],[Y,X]] in block notation. " + rule)


def threshold(a):
    _require(len(a["x"]) == len(a["y"]), "Provide lists of equal length")
    x = list(map(_profile_number, a["x"]))
    y = list(map(_profile_number, a["y"]))
    _require(all(u >= v for row in (x, y) for u, v in zip(row, row[1:])), "Lists must be nonincreasing")
    request = {"x": list(map(str, x)), "y": list(map(str, y))}
    return _profile_plan(request, ["equal_lengths", "nonincreasing"], "threshold_determinant",
                         "Call threshold_determinant with the same x and y values. Read value, including 1 for empty lists.")


def mobius(a):
    h, p, q = a["height"], a["p"], a["q"]
    _require(h & (h - 1) == 0 and q < p and 4*p <= 5*q, "Require a power of two and 1 < p/q ≤ 5/4")
    return _plan(a, ["power_of_two_height", "open_cells", "1<p/q<=5/4"], "signed_cell_sums",
                 "Call signed_mobius_sums with unchanged height, p and q. Read sums in cell order. "
                 "Native storage and work estimates are unavailable.")


def arithmetic(a):
    op = a["operation"]
    if op in ("gcd", "div_rem"):
        raise Blocked("OPERATION_SCOPE", "Portable rational operations cannot replace integer gcd or div_rem.")
    x, y = _profile_number(a["left"]), _profile_number(a["right"])
    operands = [str(x), str(y)]
    _require(op != "divide" or y, "Division by zero")
    return _profile_plan({"operation": op, "operands": operands}, ["portable_rational_operands"],
                         "arithmetic_value", f"Call exact_arithmetic with operation={op} and operands=[left,right]. "
                         "Read value as an exact string. This does not reproduce the requested native bit or work meter.")


def interval(a):
    lo, hi = map(_profile_number, a["interval"])
    _require(lo <= hi, "Interval endpoints must be nondecreasing")
    if a["operation"] == "reciprocal":
        _require(not lo <= 0 <= hi, "Divisor interval contains zero")
        return _profile_plan({"operation": "divide", "left": [1, 1], "right": [str(lo), str(hi)]},
                             ["ordered_interval", "excludes_zero"], "reciprocal_interval",
                             "Call exact_interval with operation=divide, left=[1,1] and right=interval.")
    if a["operation"] == "square":
        # Multiplying the original interval by itself loses the dependency
        # when it crosses zero. The absolute-value image is nonnegative.
        low = 0 if lo <= 0 <= hi else min(abs(lo), abs(hi))
        absolute = [str(low), str(max(abs(lo), abs(hi)))]
        return _profile_plan({"operation": "multiply", "left": absolute, "right": absolute},
                             ["ordered_interval"], "squared_interval",
                             "Map to the absolute-value interval. Its lower endpoint is zero if the input contains "
                             "zero, otherwise the smaller absolute endpoint. The upper is the larger absolute endpoint. "
                             "Call exact_interval with operation=multiply and this interval as both left and right.")
    raise Blocked("OPERATION_SCOPE", "Only reciprocal and square have exact interval reductions here.")


def _model(a):
    n = len(a["matrix"])
    _require(all(len(row) == n for row in a["matrix"]) and len(a["output"]) == n
             and (a.get("initial") is None or len(a["initial"]) == n), "Incompatible model dimensions")
    _limit(n <= 24, "The portable recurrence checker accepts dimension at most 24.")


def law(a, *, discover=False):
    orbit = "model" in a
    model = a.get("model", a)
    _model(model)
    if not orbit:
        _require(not a["count"] or a["initial"] is not None, "A positive count requires an initial state")
    taps = a["taps"]
    if discover != (taps is None):
        return None
    request = {"matrix": model["matrix"], "output": model["output"]}
    if orbit:
        request["initial"] = model["initial"]
    scope = "given_initial_state" if orbit else "all_initial_states"
    if discover:
        return _plan(request, ["square_integer_model"], "minimal_all_state_law",
                     "Call discover_recurrence with matrix and output only. Require verified, minimal=true "
                     "and all_initial_states. Negate the coefficients and append 1 for ascending taps. "
                     "No native basis or samples are supplied.")
    _require(taps[-1] == "1", "Expected ascending monic taps")
    _limit(len(taps) <= 33, "The portable recurrence checker accepts order at most 32.")
    if not orbit and len(taps) > len(model["matrix"]) + 1:
        raise Blocked("NONMINIMAL_ORDER", "The requested order exceeds the state dimension.")
    request["coefficients"] = [str(-int(t)) for t in taps[:-1]]
    inputs = ("Keep model.matrix, model.output and model.initial." if orbit else
              "Keep matrix and output, omitting initial even when sampling was requested.")
    return _plan(request, ["square_integer_model", "ascending_monic_taps"], scope + "_law_check",
                 "Call check_recurrence. " + inputs + " Drop the final 1 and negate every remaining tap "
                 "in original order for coefficients. Require verified and scope=" + scope +
                 ". Inspect minimal separately. Native observable replay requires minimal=true. "
                 "This omits native basis and samples.", scope=scope)


def conjecture(a):
    _require(a["bounded_order"] is None or a["bounded_order"] <= a["max_order"],
             "bounded_order must be at most max_order")
    if a["powers"] is not None or a["saved"] is not None:
        raise Blocked("SEARCH_SCOPE", "A rational sample fit cannot enforce the requested support or saved-law order.")
    _limit(2 <= len(a["terms"]) <= 128, "Portable fitting accepts 2 to 128 terms.")
    return _plan({"terms": a["terms"]}, ["unrestricted_support", "sample_only"], "sample_proposal_only",
                 "Call fit_recurrence with the unchanged terms. Accept only a proposed fit of order ≤ max_order "
                 "with integral coefficients. Negate the coefficients and append 1 for ascending taps. "
                 "Check every window. This neither reproduces native screening nor proves a model law.")


def filter_product(a):
    factor, taps = a["factor"], a["taps"]
    if factor is None:
        raise Blocked("OPERATION_SCOPE", "Only multiplication by a supplied factor has this reduction.")
    _require(factor[-1] == taps[-1] == "1" and len(factor) + len(taps) <= 66
             and (a["terms"] is None or len(a["terms"]) >= len(taps)), "Check monicity, order and sample count")
    return _plan({"operation": "multiply", "coefficients": taps, "other": factor},
                 ["monic_filters", "product_order_at_most_64"], "filter_product",
                 "Call exact_polynomial with operation=multiply, coefficients=taps and other=factor. "
                 "Read the ascending product only. The sample residuals still need separate checks.")


def screened(a, *, samples=False):
    if (a["samples"] is not None) != samples:
        return None
    fields = [a[key] for key in ("matrix", "observation", "initial")]
    if samples:
        _require(all(v is None for v in fields), "Choose samples or a model")
        return _plan({"terms": list(map(str, a["samples"]))}, ["samples_only"], "sample_proposal_only",
                     "Call fit_recurrence with samples as decimal strings in terms. This is a separate "
                     "rational fit. It cannot reproduce the frozen search or prove a law.")
    _require(all(v is not None for v in fields), "Provide matrix, observation and initial")
    matrix, output, initial = fields
    request = {"matrix": [list(map(str, row)) for row in matrix], "output": list(map(str, output)),
               "initial": list(map(str, initial))}
    _model(request)
    return _plan(request, ["complete_model"], "minimal_given_orbit_law",
                 "Call discover_recurrence with matrix, output=observation and initial as decimal strings. "
                 "Require verified, minimal=true and given_initial_state. This independent calculation "
                 "does not reproduce the generation or screening policy.")


def lean(a):
    _model(a)
    return _plan(a, ["integer_model"], "all_state_recurrence_identity",
                 "Call check_recurrence with the unchanged matrix, output and coefficients. Require verified "
                 "and all_initial_states. This is an exact algebraic check without Lean kernel evidence.")


def proof(a):
    from . import proofs
    policy = a.get("policy", "default")
    if policy not in ("default", "filter", "bounds") or a.get("allowed_assumptions") is not None:
        raise Blocked("POLICY_SCOPE", "The portable checker cannot replace the requested native policy or assumptions.")
    proof, goal = a["proof"], a["goal"]
    proofs._wire(proof)
    target = proofs._wire(goal)
    checker = proofs._load("_encabulator_closed", "verification/check_proof_v1.py")
    try:
        _, root = checker.proof_graph(proof)
    except checker.ReplayError as exc:
        raise Blocked("PROOF_SCOPE", "Portable replay requires a supported closed proof graph.") from exc
    opt_in = {"positiveRealFilterOptimum": "filter", "positiveRealFilterBoundsV1": "bounds"}
    if (root.rule == "wholeComplementBudgetShift" or root.rule not in checker.CONCLUSIONS or opt_in.get(root.rule, "default") != policy
            or proofs._wire(proof["statement"]) != target):
        raise Blocked("PROOF_SCOPE", "The conclusion, independent goal and portable policy must agree.")
    return _plan({"proof": proof, "goal": goal, "policy": policy},
                 ["closed_proof_v1", "same_goal", "same_policy"], "python_proof_replay",
                 f"Call verify_proof with the original proof and independent goal under policy={policy}. "
                 "Only established counts. This yields no native receipt, Node admission or Lean artifact.",
                 policy=policy)


def algebra(a):
    from . import exact
    ops = {"evaluate": "evaluate", "multiplyPolynomials": "multiply", "dividePolynomial": "divmod"}
    if a["domain"] != "algebra" or a["operation"] not in ops or a["weight_runs"] is not None:
        raise Blocked("OPERATION_SCOPE", "No portable reduction for this domain operation.")
    op = ops[a["operation"]]
    x, y = a["args"]

    def polynomial(values):
        _require(isinstance(values, list) and len(values) <= 25 and all(isinstance(t, str) for t in values),
                 "Use degree at most 24 with rational strings")
        return exact._vector(values, 0, 25)

    polynomial(x)
    request = {"operation": op, "coefficients": x or ["0"]}
    if op == "evaluate":
        _require(isinstance(y, str), "Use a rational string as the evaluation point")
        exact._number(y)
        request["point"] = y
    else:
        other = polynomial(y)
        _require(op != "divmod" or any(other), "Zero polynomial divisor")
        request["other"] = y or ["0"]
    return _plan(request, ["rational_polynomials"], "rational_polynomial_result",
                 f"Call exact_polynomial with operation={op}, coefficients=args[0] and "
                 + ("point" if op == "evaluate" else "other") +
                 "=args[1]. Convert empty polynomial inputs to ['0']. Zero outputs use ['0'].")
