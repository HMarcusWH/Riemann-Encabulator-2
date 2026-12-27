"""Optional active-set refinement of a verified positive-real interval.

Floating-point iteration proposes contact locations only. The rational
checker must accept the polynomial and both lower bounds on the original
matrix before a narrower interval can replace its predecessor.
"""
from fractions import Fraction as Q

if __package__:
    from . import positive_real as oracle, positive_real_lp as lp
else:
    import positive_real as oracle
    import positive_real_lp as lp


def _clusters(contacts):
    """Two nearby mesh contacts can approximate one interior minimum."""
    nodes = []
    for location, mass in contacts:
        x, t = Q(location), Q(mass)
        if (nodes and nodes[-1][2] == 1 and -1 < nodes[-1][0] < x < 1
                and x - nodes[-1][0] < Q(1, 256)):
            y, u, _ = nodes.pop()
            nodes.append(((t*x + u*y)/(t+u), t+u, 2))
        else:
            nodes.append((x, t, 1))
    return nodes


def _locations(matrix, witness, lower, active, full, np):
    """Six Newton steps for the complementary hinge and contact equations."""
    nodes = _clusters(lower["contacts"])
    sign = int(witness["sign"])
    a = np.array([float(Q(v)) for v in witness["a"]])
    weights = np.array([float(Q(v)) for _, v in lower["box"] if v != "1"])
    x = np.array([float(z) for z, _, _ in nodes])
    masses = np.array([float(t) for _, t, _ in nodes])
    signed = sign * np.asarray(matrix, dtype=float)
    _iterate(np, a, weights, x, masses, signed[active], signed[full].sum(axis=0),
             solve=np.linalg.solve, steps=6)
    if not (np.abs(x) <= 1).all():
        raise ValueError("contact outside interval")
    return [(Q(float(z)), node[2]) for z, node in zip(x, nodes, strict=True)]


def _iterate(np, a, weights, x, masses, hinges, saturated, *, solve, steps, tolerance=None):
    """Update the proposal in place, also supporting a high-precision diagnostic."""
    degree = len(a) - 1
    interior = np.abs(x) < 1
    # Unknowns are the nonconstant coefficients, interior box weights,
    # contact masses and movable nodes. Endpoints stay fixed.
    i = degree + len(weights)
    j = i + len(x)
    jac = np.zeros((j + int(interior.sum()),) * 2, dtype=a.dtype)
    jac[:degree, degree:i] = hinges[:, 1:].T
    jac[degree:i, :degree] = hinges[:, 1:]
    for _ in range(steps):
        # T_k(x), T'_k(x), T''_k(x) for all proposed nodes.
        values = np.zeros((len(x), degree+1), dtype=a.dtype)
        slope = np.zeros_like(values)
        curvature = np.zeros_like(values)
        values[:, 0], values[:, 1], slope[:, 1] = 1, x, 1
        for k in range(2, degree+1):
            values[:, k] = 2*x*values[:, k-1] - values[:, k-2]
            slope[:, k] = 2*values[:, k-1] + 2*x*slope[:, k-1] - slope[:, k-2]
            curvature[:, k] = 4*slope[:, k-1] + 2*x*curvature[:, k-1] - curvature[:, k-2]
        # Match nonconstant moments. A partial box entry requires a tied
        # hinge. P vanishes at each contact and P' at interior contacts.
        moments = saturated + weights @ hinges - masses @ values
        residual = np.r_[moments[1:], hinges @ a, values @ a, slope[interior] @ a]
        if tolerance is not None and max(map(abs, residual)) < tolerance:
            break
        jac[:degree, i:j] = -values[:, 1:].T
        jac[:degree, j:] = -slope[interior, 1:].T * masses[interior]
        jac[i:j, :degree] = values[:, 1:]
        jac[j:, :degree] = slope[interior, 1:]
        jac[i:j, j:] = np.diag(slope @ a)[:, interior]
        jac[j:, j:] = np.diag(curvature[interior] @ a)
        change = solve(jac, -residual)
        if a.dtype.kind == "f" and not np.isfinite(change).all():
            raise ValueError("nonfinite contact step")
        a[1:] += change[:degree]
        weights += change[degree:i]
        masses += change[i:j]
        x[interior] += change[j:]


def _bracket(x, limit):
    """Bracket x by continued-fraction neighbours with small denominators."""
    if x.denominator <= limit:
        return x - Q(1, limit), x + Q(1, limit)
    n, d = x.as_integer_ratio()
    p, q, r, s = 0, 1, 1, 0
    while d:
        k = n // d
        if q + k*s > limit:
            break
        p, q, r, s = r, s, p + k*r, q + k*s
        n, d = d, n - k*d
    k = (limit - q) // s
    return sorted((Q(r, s), Q(p + k*r, q + k*s)))


def _lower(matrix, sign, active, full, nodes):
    # Split a double contact across its two rational neighbours to retain
    # the number of free masses. Singleton nodes get a finer approximation.
    points = []
    for x, count in nodes:
        if count == 2:
            points.extend(_bracket(x, 1 << 17))
        else:
            points.append(x.limit_denominator(1 << 21))
    d = len(matrix[0])
    rows = [lp._row(x, d) for x in points]
    equations = ([sign*matrix[i][k] for i in active] + [-row[k] for row in rows]
                 + [-sign*sum(matrix[i][k] for i in full)] for k in range(1, d))
    solution = lp.solve(equations, d-1, [0]*(d-1))
    weights = dict.fromkeys(full, Q(1))
    weights.update(zip(active, solution[:len(active)], strict=True))
    masses = solution[len(active):]
    value = sign*sum(matrix[i][0]*v for i, v in weights.items()) - sum(masses)
    return dict(sign=str(sign), value=str(value),
                box=[[i, str(v)] for i, v in sorted(weights.items()) if v],
                contacts=[[str(z), str(t)] for z, t in zip(points, masses, strict=True) if t])


def _upper(matrix, sign, active, nodes, lower):
    d = len(matrix[0])
    equations = [matrix[i][1:] + [-matrix[i][0]] for i in active]
    for location, count in nodes:
        x = Q(round(location * 2**31), 2**31)
        row = lp._row(x, d)
        # A small positive offset leaves room for rounding and subdivision.
        equations.append(row[1:] + [Q(2, 10**16) - 1])
        if count == 2:
            slope = [Q(0), Q(1)]
            for k in range(1, d-1):
                slope.append(2*row[k] + 2*x*slope[-1] - slope[-2])
            equations.append(slope[1:] + [Q(0)])
    coefficients = lp.solve(equations, d-1, [0]*(d-1))
    # Limit the transmitted digits. The Bernstein proof covers these
    # rounded coefficients, including the gaps between contact locations.
    a = [Q(1)] + [Q(round(v*10**21), 10**21) for v in coefficients]
    return lp._upper(matrix, sign, a, lp._Face(lower, Q(lower["value"]), None, active), oracle)


def tighten(problem, report):
    """Return a checked subinterval or keep the original bounded LP report."""
    if report["status"] != "bounded":
        raise ValueError("expected an interval report")
    witness = report["witness"]
    goal = oracle.verify_bounds(problem, witness)
    if goal != report["goal"] or goal["problemSha256"] != report["problemSha256"]:
        raise ValueError("filter report mismatch")
    lower = next(item for item in witness["lower"] if item["sign"] == witness["sign"])
    active = [i for i, v in lower["box"] if v != "1"]
    full = [i for i, v in lower["box"] if v == "1"]
    if (goal["lower"] == goal["upper"] or not lower["contacts"]
            or len(active) + len(lower["contacts"]) != len(witness["a"])-1):
        return report
    try:
        import numpy as np
    except ImportError:
        return report
    try:
        matrix = oracle.validate(problem, lp._meter(oracle))
        sign = int(witness["sign"])
        with np.errstate(over="raise", invalid="raise", divide="raise"):
            nodes = _locations(matrix, witness, lower, active, full, np)
        improved = _lower(matrix, sign, active, full, nodes)
        upper = _upper(matrix, sign, active, nodes, improved)
        bounds = [improved if item["sign"] == witness["sign"] else item for item in witness["lower"]]
        value = min(Q(item["value"]) for item in bounds)
        if not Q(goal["lower"]) <= value <= upper.cost <= Q(goal["upper"]):
            return report
        candidate = dict(witness, a=upper.coefficients, upper=str(upper.cost),
                         boundary=upper.boundary, lower=bounds, value=str(value))
        claim = oracle.verify_bounds(problem, candidate)
        if claim == goal:
            return report
        oracle.encode_filter(problem, candidate, claim)
    except (ValueError, ArithmeticError, np.linalg.LinAlgError):
        return report
    attempt = dict(method="active-set", status="bounded", sign=witness["sign"],
                   previousLower=goal["lower"], previousUpper=goal["upper"])
    return dict(report, witness=candidate, goal=claim, attempts=[*report["attempts"], attempt])
