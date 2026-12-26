"""Check sparse Laurent products and exact quotients over Q (issue #52, B2).

    python3 -IB verification/check_laurent.py GOAL.json EVIDENCE.json

A Laurent table is {"variables": [...], "terms": [[exponents, "q"], ...]} with one signed
32-bit integer per variable, terms sorted lexicographically, no zero coefficient and no
repeated exponent vector. Empty terms are zero.

Each nonzero table is shifted by its componentwise minimum, the shift is held separately,
and the shifted polynomials are multiplied with `check_polynomial.Ring`, which never sees a
negative exponent. The checker always multiplies back:

- **expand:** the product of the factors, with multiplicities, equals the dividend;
- **exact_division:** the supplied quotient times the factor product equals the dividend.

Coordinate minima and maxima add under multiplication of nonzero Laurent polynomials, since
the other variables form an integral domain of coefficients. The checker reports those boxes
and also verifies the identity: interior monomials can cancel, so a box never gives the
exact support.

Requested checks name a target (`dividend` or `quotient`) and a rule. They read the first
variable as T and the rest as labels X_i:

- `alternating_swaps`: exchanging two labels negates the table;
- `reflections`: F(T; X_i^-1) = -F(T/X_i; X) for each label;
- `joint_inversion`: F(T^-1; X^-1) = -F(T; X);
- `zero_substitutions`: F vanishes at T = X_I^-1 for every subset I, by exponent collection;
- `expected_support`: the term count and box stated in the goal.

The group must be the integers. A cyclic group of finite order has zero divisors in its
group ring, so the Laurent-domain division rule is refused there.
"""
from fractions import Fraction
from itertools import combinations, product
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("_laurent_polynomial", HERE / "check_polynomial.py")
polynomial = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(polynomial)

GOAL = "encabulator/laurent-goal-v1"
EVIDENCE = "encabulator/laurent-evidence-v1"
INT32 = (-(1 << 31), (1 << 31) - 1)
MAX_FACTORS = 64
MAX_MULTIPLICITY = 64
MAX_TERMS = polynomial.MAX_TERMS
WORK = 20_000_000
CHECKS = ("alternating_swaps", "reflections", "joint_inversion", "zero_substitutions", "expected_support")
_RATIONAL = re.compile(r"^-?(0|[1-9][0-9]*)(/[1-9][0-9]*)?$")


class Rejected(ValueError):
    pass


def require(ok, why):
    if not ok:
        raise Rejected(why)


def exact(doc, keys, optional=(), what="record"):
    require(isinstance(doc, dict), f"{what} must be an object")
    require(set(keys) <= set(doc) <= set(keys) | set(optional), f"{what} needs {sorted(keys)}, has {sorted(doc)}")
    return doc


def text(q):
    q = Fraction(q)
    return str(q.numerator) if q.denominator == 1 else f"{q.numerator}/{q.denominator}"


def rational(value):
    require(isinstance(value, str) and _RATIONAL.match(value) and len(value) <= 4 * polynomial.MAX_DIGITS,
            "coefficients are canonical rational strings")
    q = Fraction(value)
    require(text(q) == value, "fractions must be reduced, with denominator above 1")
    return q


def read_table(doc, variables, what):
    exact(doc, ("variables", "terms"), what=what)
    require(doc["variables"] == list(variables), f"{what} must use the goal's variable order")
    terms = doc["terms"]
    require(isinstance(terms, list) and len(terms) <= MAX_TERMS, f"{what} has at most {MAX_TERMS} terms")
    out, previous = {}, None
    for entry in terms:
        require(isinstance(entry, list) and len(entry) == 2 and isinstance(entry[0], list)
                and len(entry[0]) == len(variables), f"{what}: a term is [exponents, coefficient]")
        e = entry[0]
        require(all(type(x) is int and INT32[0] <= x <= INT32[1] for x in e), f"{what}: exponents are signed 32-bit integers")
        e = tuple(e)
        require(previous is None or e > previous, f"{what}: terms are sorted and unique")
        previous = e
        c = rational(entry[1])
        require(c != 0, f"{what}: coefficients are nonzero")
        out[e] = c
    return out


def write_table(table, variables):
    return {"variables": list(variables), "terms": [[list(e), text(c)] for e, c in sorted(table.items())]}


def box(table):
    """Componentwise [min, max] of a nonzero table, or None for zero."""
    if not table:
        return None
    n = len(next(iter(table)))
    return [[min(e[i] for e in table), max(e[i] for e in table)] for i in range(n)]


def shifted(table):
    low = [b[0] for b in box(table)]
    return {tuple(x - m for x, m in zip(e, low)): c for e, c in table.items()}, low


def restore(table, shift):
    return {tuple(x + m for x, m in zip(e, shift)): c for e, c in table.items()}


def read_goal(goal):
    exact(goal, ("format", "field", "group", "variables", "operation", "dividend", "factors", "requested_checks"),
          optional=("expected_support",), what="goal")
    require(goal["format"] == GOAL, "unknown goal format")
    require(goal["field"] == "Q", "the field is Q")
    require(goal["group"] == "integer",
            "only the integer lattice is admitted: a finite cyclic group ring has zero divisors, "
            "so the Laurent-domain division rule does not apply")
    variables = goal["variables"]
    require(isinstance(variables, list) and 1 <= len(variables) <= polynomial.MAX_VARIABLES
            and len(set(variables)) == len(variables) and all(isinstance(v, str) for v in variables),
            "variables are distinct names")
    require(goal["operation"] in ("expand", "exact_division"), "operation is expand or exact_division")
    dividend = read_table(goal["dividend"], variables, "the dividend")
    factors = goal["factors"]
    require(isinstance(factors, list) and 1 <= len(factors) <= MAX_FACTORS, "1 to 64 factors")
    parsed = []
    for k, f in enumerate(factors):
        exact(f, ("table", "multiplicity"), what="factor")
        m = f["multiplicity"]
        require(type(m) is int and 1 <= m <= MAX_MULTIPLICITY, "a multiplicity is a positive integer")
        t = read_table(f["table"], variables, f"factor {k}")
        require(bool(t), f"factor {k} is zero: a zero divisor or factor is refused")
        parsed.append((t, m))
    checks = goal["requested_checks"]
    require(isinstance(checks, list) and len({tuple(c) if isinstance(c, list) else c for c in checks}) == len(checks),
            "requested checks are distinct")
    for c in checks:
        require(isinstance(c, list) and len(c) == 2 and c[0] in ("dividend", "quotient") and c[1] in CHECKS,
                "a requested check is [dividend|quotient, rule]")
        require(c[0] == "dividend" or goal["operation"] == "exact_division", "only a division has a quotient")
    if any(c[1] == "expected_support" for c in checks):
        exact(goal.get("expected_support"), ("terms", "extrema"), what="expected support")
    if goal["operation"] == "exact_division":
        require(bool(dividend), "a zero dividend has no exact quotient to certify here")
    return variables, dividend, parsed, checks


def product_of(ring, factors):
    """The product of nonzero factors and its shift; Ring sees only shifted exponents."""
    total, shift = ring.const(1), [0] * ring.n
    for table, m in factors:
        normal, low = shifted(table)
        ring.bound(normal)
        total = ring.mul(total, ring.pow(normal, m))
        shift = [s + m * x for s, x in zip(shift, low)]
    require(all(INT32[0] <= x <= INT32[1] for x in shift), "a shift leaves the signed 32-bit range")
    return restore(total, shift), shift


def multiply(ring, a, b):
    if not a or not b:
        return {}
    na, la = shifted(a)
    nb, lb = shifted(b)
    return restore(ring.mul(na, nb), [x + y for x, y in zip(la, lb)])


def collect(pairs):
    out = {}
    for e, c in pairs:
        v = out.get(e, 0) + c
        if v:
            out[e] = v
        else:
            out.pop(e, None)
    return out


def negate(t):
    return {e: -c for e, c in t.items()}


def rule(name, table, goal, n):
    """Recompute one requested rule. Returns a JSON value or raises Rejected."""
    labels = range(1, n)
    if name == "alternating_swaps":
        for i, j in combinations(labels, 2):
            swapped = {tuple(e[j] if k == i else e[i] if k == j else x for k, x in enumerate(e)): c
                       for e, c in table.items()}
            require(swapped == negate(table), f"swapping labels {i} and {j} does not negate the table")
        return len(list(combinations(labels, 2)))
    if name == "reflections":
        for i in labels:
            left = {tuple(-x if k == i else x for k, x in enumerate(e)): c for e, c in table.items()}
            right = collect((tuple(x - e[0] if k == i else x for k, x in enumerate(e)), -c) for e, c in table.items())
            require(left == right, f"F(T; X_{i}^-1) differs from -F(T/X_{i}; X)")
        return n - 1
    if name == "joint_inversion":
        require({tuple(-x for x in e): c for e, c in table.items()} == negate(table), "F(T^-1; X^-1) is not -F(T; X)")
        return True
    if name == "zero_substitutions":
        for mask in product((0, 1), repeat=n - 1):
            image = collect((tuple(x - e[0] * m for x, m in zip(e[1:], mask)), c) for e, c in table.items())
            require(not image, f"F does not vanish at T = X_I^-1 for I = {list(mask)}")
        return 1 << (n - 1)
    if name == "expected_support":
        want = goal["expected_support"]
        require(len(table) == want["terms"], f"the table has {len(table)} terms, not {want['terms']}")
        require(box(table) == want["extrema"], "the extrema differ from the expected support")
        return {"terms": len(table), "extrema": box(table)}
    raise Rejected(f"unknown rule {name}")


def check(goal, evidence, work=WORK):
    variables, dividend, factors, checks = read_goal(goal)
    exact(evidence, ("format", "goal_sha256", "quotient_or_null", "normalization_offsets", "extrema",
                     "product_digest", "checks"), what="evidence")
    require(evidence["format"] == EVIDENCE, "unknown evidence format")
    require(evidence["goal_sha256"] == digest(goal), "the evidence answers another goal")
    ring = polynomial.Ring(["v%d" % i for i in range(len(variables))], work=work)
    try:
        divisor, shift = product_of(ring, factors)
        quotient = None
        if goal["operation"] == "expand":
            require(evidence["quotient_or_null"] is None, "an expansion has no quotient")
            product_table = divisor
        else:
            raw = evidence["quotient_or_null"]
            require(raw is not None, "a division needs its quotient as evidence")
            quotient = read_table(raw, variables, "the quotient")
            product_table = multiply(ring, quotient, divisor)
    except polynomial.PolynomialError as error:
        raise Rejected(f"{error.kind}: {error}") from None
    require(product_table == dividend, "the product differs from the dividend")
    offsets = [shifted(t)[1] for t, _ in factors]
    require(evidence["normalization_offsets"] == {"factors": offsets, "divisor": shift},
            "the normalization offsets differ")
    factor_boxes = [box(t) for t, _ in factors]
    divisor_box = [[sum(m * b[i][0] for (_, m), b in zip(factors, factor_boxes)),
                    sum(m * b[i][1] for (_, m), b in zip(factors, factor_boxes))] for i in range(len(variables))]
    require(box(divisor) == divisor_box, "box arithmetic fails: the factors are not in an integral domain")
    extrema = {"divisor": divisor_box, "dividend": box(dividend)}
    if quotient is not None:
        extrema["quotient"] = box(quotient)
        require(box(dividend) == [[q[0] + d[0], q[1] + d[1]] for q, d in zip(box(quotient), divisor_box)],
                "the quotient box plus the divisor box is not the dividend box")
    require(evidence["extrema"] == extrema, "the extrema differ")
    require(evidence["product_digest"] == digest(write_table(product_table, variables)), "the product digest differs")
    results = {}
    for target, name in checks:
        table = dividend if target == "dividend" else quotient
        results[f"{target}:{name}"] = rule(name, table, goal, len(variables))
    require(evidence["checks"] == results, "the requested check results differ")
    return {"operation": goal["operation"], "terms": len(dividend), "extrema": extrema, "checks": results,
            "scope": "this Laurent identity over Q; a bounding box is not a support"}


def canonical(value):
    return json.dumps(value, separators=(",", ":"), sort_keys=True, ensure_ascii=False).encode()


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def strict_load(data):
    def pairs(items):
        keys = [k for k, _ in items]
        require(len(keys) == len(set(keys)), "duplicate JSON keys")
        return dict(items)

    def no_float(_):
        raise Rejected("floats are not allowed")
    return json.loads(data, object_pairs_hook=pairs, parse_float=no_float)


def main(argv):
    if len(argv) != 2:
        print(__doc__ or "usage: GOAL.json EVIDENCE.json", file=sys.stderr)
        return 2
    try:
        result = check(strict_load(Path(argv[0]).read_bytes()), strict_load(Path(argv[1]).read_bytes()))
    except (Rejected, json.JSONDecodeError) as error:
        print(json.dumps({"error": f"rejected: {error}", "kind": "certificate_rejected"}))
        return 1
    print(json.dumps(dict(result, checked=True), separators=(",", ":"), sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
