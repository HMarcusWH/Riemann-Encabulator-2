"""Opt-in numerical proposal and independent exact replay on a frozen matrix.

The fast path fits both scalar faces. A fallback adds rational Chebyshev
contacts and can refine them to produce a separate, opt-in bounds claim.
The numerical solver only proposes. Rational replay decides each conclusion.
"""
from fractions import Fraction as Q
from typing import NamedTuple


def solve(rows, width, estimate):
    """Select exact pivots. Keep rational approximations only in free columns."""
    reduced = []
    for row in rows:
        a = list(map(Q, row))
        for pivot, basis in reduced:
            if a[pivot]:
                a = [x - y*a[pivot] for x, y in zip(a, basis)]
        pivot = next((i for i in range(width) if a[i]), None)
        if pivot is None:
            if a[-1]:
                raise ValueError("inconsistent active set")
            continue
        reduced.append((pivot, [x/a[pivot] for x in a]))
    x = [Q(float(v)).limit_denominator(10**6) for v in estimate]
    for i, row in reversed(reduced):
        x[i] = row[-1] - sum(row[j]*x[j] for j in range(width) if j != i)
    return x


def _dual(matrix, b, sign, np, linprog):
    """Produce a scalar Toeplitz lower witness in the ORIGINAL sign convention."""
    _, d = b.shape
    result = linprog(-sign*b[:, 0], A_eq=b[:, 1:].T, b_eq=np.zeros(d-1),
                     bounds=(0, 1), method="highs", options={"maxiter": 100_000})
    if not result.success or not np.isfinite(result.x).all():
        raise ValueError(f"dual LP status {result.status}")
    full = [i for i, x in enumerate(result.x) if x >= 1-1e-8]
    partial = [i for i, x in enumerate(result.x) if 1e-8 < x < 1-1e-8]
    weights = solve(([matrix[i][j] for i in partial]+[-sum(matrix[i][j] for i in full)]
                     for j in range(1, d)), len(partial), result.x[partial])
    u = dict.fromkeys(full, Q(1))
    u.update(zip(partial, weights, strict=True))
    lower = dict(sign=str(sign), box=[[i, str(v)] for i, v in sorted(u.items()) if v])
    value = sign*sum(v*matrix[i][0] for i, v in u.items())
    return lower, value, partial, result.x


def _candidate(matrix, b, duals, sign, np, linprog):
    """Fit the primal on one sign's active face, preserving both sign bounds."""
    h, d = b.shape
    _, value, partial, weights = duals[sign]
    # At a saturated box coordinate s*Ba >= 0. At an empty one s*Ba <= 0.
    # Interior coordinates impose equality. Sampled cosine constraints are
    # hints only. The exact oracle subsequently checks the entire circle.
    direction = -sign*np.where(weights > .5, 1, -1)[:, None]
    circle = np.cos(np.linspace(0, np.pi, 513)[:, None]*np.arange(1, d))
    a_ub = np.vstack([np.column_stack([direction*b[:, 1:], np.zeros(h)]),
                      np.column_stack([-circle, np.ones(len(circle))])])
    b_ub = np.r_[-direction[:, 0]*b[:, 0], np.ones(len(circle))]
    eq = np.column_stack([b[partial, 1:], np.zeros(len(partial))])
    fit = linprog(np.r_[np.zeros(d-1), -1], A_ub=a_ub, b_ub=b_ub,
                  A_eq=eq, b_eq=-b[partial, 0], bounds=(None, None), method="highs",
                  options={"maxiter": 100_000})
    if not fit.success or not np.isfinite(fit.x).all():
        raise ValueError(f"primal LP status {fit.status}")
    active = np.where(abs(b[:, 0]+b[:, 1:]@fit.x[:-1]) < 1e-6)[0]
    a = [Q(1)]+solve((matrix[i][1:]+[-matrix[i][0]] for i in active), d-1, fit.x[:-1])
    return dict(a=list(map(str, a)), value=str(value), sign=str(sign),
                lower=[duals[s][0] for s in (-1, 1)],
                boundary="l1" if sum(map(abs, a[1:])) <= 1 else "chebyshev")


class _Face(NamedTuple):
    lower: dict
    value: Q
    estimate: object
    active: list


def _meter(oracle):
    return oracle.Meter(oracle.MAX_WORK, oracle.MAX_BITS)


def _row(x, d):
    terms = [Q(1), x]
    while len(terms) < d:
        terms.append(2*x*terms[-1] - terms[-2])
    return terms


def _contacts(matrix, b, sign, nodes, np, linprog, oracle, margin=0):
    """Solve for box entries and nonnegative contact masses on a rational grid.

    A positive margin helps find interior *upper* witnesses. The certified
    lower objective always subtracts the full mass, even during refinement.
    """
    h, d = b.shape
    rows = [_row(x, d) for x in nodes]
    c = np.r_[-sign*b[:, 0], np.full(len(rows), 1-margin)]
    constraint = np.vstack([sign*b[:, 1:], -np.asarray(rows, dtype=float)[:, 1:]])
    options = dict(maxiter=100_000)
    if margin:
        options.update(dual_feasibility_tolerance=1e-9, primal_feasibility_tolerance=1e-9)
    fit = linprog(c, A_eq=constraint.T, b_eq=np.zeros(d-1), method="highs",
                  bounds=[(0, 1)]*h+[(0, None)]*len(rows), options=options)
    if not fit.success or not np.isfinite(fit.x).all() or not np.isfinite(fit.eqlin.marginals).all():
        raise ValueError(f"contact LP status {fit.status}")
    full = [i for i in range(h) if fit.x[i] >= 1-1e-8]
    partial = [i for i in range(h) if 1e-8 < fit.x[i] < 1-1e-8]
    support = [k for k in range(len(rows)) if fit.x[h+k] > 1e-8]
    if len(partial) + len(support) > d:
        raise ValueError("contact basis exceeds dimension")
    equations = ([sign*matrix[i][j] for i in partial] + [-rows[k][j] for k in support]
                 + [-sign*sum(matrix[i][j] for i in full)] for j in range(1, d))
    estimates = [fit.x[i] for i in partial] + [fit.x[h+k] for k in support]
    values = solve(equations, len(estimates), estimates)
    weights = dict.fromkeys(full, Q(1))
    weights.update(zip(partial, values[:len(partial)], strict=True))
    masses = values[len(partial):]
    q = sign*sum(matrix[i][0]*u for i, u in weights.items()) - sum(masses)
    lower = dict(sign=str(sign), value=str(q),
                 box=[[i, str(v)] for i, v in sorted(weights.items()) if v],
                 contacts=[[str(nodes[k]), str(t)] for k, t in zip(support, masses, strict=True) if t])
    oracle.check_contacts(matrix, lower, str(sign), _meter(oracle))
    estimate = np.r_[1, fit.eqlin.marginals]
    tied = set(np.flatnonzero(abs(b @ estimate) < 1e-7))
    return _Face(lower, q, estimate, partial + sorted(tied.difference(partial)))


def _grid(den):
    return [Q(i, den) for i in range(-den, den+1)]


def _coarse(matrix, b, sign, scalar, np, linprog, oracle):
    """Prefer a strict improvement, keeping exact scalar contacts as a fallback."""
    box, q = scalar[:2]
    best = None
    for den in (1, 8, 64):
        try:
            face = _contacts(matrix, b, sign, _grid(den), np, linprog, oracle)
        except (ArithmeticError, ValueError):
            continue
        if best is None or face.value >= best.value:
            best = face
        if face.value > q:
            break
    if best is None or best.value < q:
        lower = dict(box, value=str(q), contacts=[])
        oracle.check_contacts(matrix, lower, str(sign), _meter(oracle))
        return _Face(lower, q, None, [])
    return best


def _interpolate(matrix, face):
    """Recover a rational primal from active hinges and supported boundary points."""
    d = len(matrix[0])
    rows = [matrix[i] for i in face.active]
    for node, _ in face.lower["contacts"]:
        x = Q(node)
        t = _row(x, d)
        rows.append(t)
        if -1 < x < 1:
            # At any interior zero a nonnegative polynomial has zero derivative.
            derivative = [Q(0), Q(1)]
            for j in range(1, d-1):
                derivative.append(2*t[j] + 2*x*derivative[-1] - derivative[-2])
            rows.append(derivative)
    equations = (row[1:]+[-row[0]] for row in rows)
    return [Q(1)] + solve(equations, d-1, face.estimate[1:])


class _Upper(NamedTuple):
    cost: Q
    sign: int
    coefficients: list
    boundary: dict


def _upper(matrix, sign, a, face, oracle):
    if __package__:
        from . import positive_real_bernstein as bernstein
    else:
        import positive_real_bernstein as bernstein
    meter = _meter(oracle)
    roots = [Q(x) for x, _ in face.lower["contacts"]]
    boundary = bernstein.propose(a, roots, meter)
    bernstein.verify(a, boundary, meter)
    return _Upper(oracle.hinge(matrix, sign, a, meter), sign, list(map(str, a)), boundary)


def _refine(matrix, b, sign, best, upper, np, linprog, oracle):
    """Search near minima on progressively finer grids. Only exact inequalities count."""
    nodes = set(_grid(64))
    cheb = np.polynomial.chebyshev
    for step in range(13):
        margin = (1e-4, 1e-5, 1e-6, 1e-7, 1e-8)[min(4, step//2)]
        try:
            face = _contacts(matrix, b, sign, sorted(nodes), np, linprog, oracle, margin)
        except (ArithmeticError, ValueError):
            break
        if face.value > best.value:
            best = face
        try:
            a = [Q(1)] + [Q(round(float(x)*10**13), 10**13) for x in face.estimate[1:]]
            candidate = _upper(matrix, sign, a, face, oracle)
            if upper is None or candidate.cost < upper.cost:
                upper = candidate
        except (ArithmeticError, ValueError):
            pass  # The proposed polynomial can dip below zero between sample points.
        if upper is not None and (upper.cost-best.value)*10**7 < best.value:
            break
        den = 1 << min(step+7, 18)
        try:
            roots = cheb.chebroots(cheb.chebder(face.estimate))
            for root in roots:
                x = float(root.real)
                if abs(root.imag) < 1e-7 and -1 < x < 1 and cheb.chebval(x, face.estimate) < 1.1*margin:
                    nodes.add(Q(round(x*den), den))
        except (ArithmeticError, ValueError, np.linalg.LinAlgError):
            break
    return best, upper


def _fallback(problem, matrix, b, duals, candidates, report, allow_bounds, np, linprog, oracle):
    signs = (-1, 1)
    faces = {s: _coarse(matrix, b, s, duals[s], np, linprog, oracle) for s in signs}
    joint = min(face.value for face in faces.values())
    boxes = [dict(sign=str(s), box=faces[s].lower["box"]) for s in signs]
    uppers = {s: None for s in signs}
    for s, face in faces.items():
        if face.value != joint:
            continue
        coeffs = []
        if s in candidates:
            coeffs.append(list(map(Q, candidates[s]["a"])))
        if face.estimate is not None:
            try:
                coeffs.append(_interpolate(matrix, face))
            except (ArithmeticError, ValueError):
                pass
        for a in coeffs:
            # Prefer the existing optimum rule. Replay its PSD check on both boxes.
            witness = dict(a=list(map(str, a)), value=str(joint), sign=str(s), lower=boxes,
                           boundary="l1" if sum(map(abs, a[1:])) <= 1 else "chebyshev")
            try:
                claim = oracle.verify(problem, witness)
            except (ArithmeticError, ValueError):
                if allow_bounds:
                    try:
                        upper = _upper(matrix, s, a, face, oracle)
                        if uppers[s] is None or upper.cost < uppers[s].cost:
                            uppers[s] = upper
                    except (ArithmeticError, ValueError):
                        pass
                continue
            report["attempts"].append(dict(sign=str(s), method="contacts", status="verified"))
            return dict(report, status="verified", witness=witness, goal=claim,
                        contacts=[faces[t].lower for t in signs])
    if not allow_bounds:
        return report
    if not any(u is not None and u.cost == joint for u in uppers.values()):
        for s in signs:
            faces[s], uppers[s] = _refine(matrix, b, s, faces[s], uppers[s], np, linprog, oracle)
    feasible = [u for u in uppers.values() if u is not None]
    if not feasible:
        return dict(report, reason="no certified upper polynomial")
    upper = min(feasible, key=lambda u: u.cost)
    q = min(face.value for face in faces.values())
    witness = dict(a=upper.coefficients, boundary=upper.boundary, sign=str(upper.sign), value=str(q),
                   upper=str(upper.cost), lower=[faces[s].lower for s in signs])
    claim = oracle.verify_bounds(problem, witness)
    report["attempts"].append(dict(sign=witness["sign"], method="contacts", status="bounded"))
    return dict(report, status="bounded", witness=witness, goal=claim)


def recover(matrix, *, allow_bounds=False):
    """Try negative then positive, with independent exact admission before return.

    Negative wins a scalar tie. The optional bounds path can return status
    "bounded" with a distinct type, even for equal endpoints. Invalid input is rejected.
    An open report has no candidate, goal or claimed bound. A solver failure
    or exhausted exact checker is inconclusive, never an infeasibility result.
    """
    if type(allow_bounds) is not bool:
        raise ValueError("expected boolean bounds opt-in")
    if (type(matrix) not in (list, tuple) or not 1 <= len(matrix) <= 4096
            or type(matrix[0]) not in (list, tuple) or not 1 <= len(matrix[0]) <= 24
            or any(type(row) not in (list, tuple) or len(row) != len(matrix[0]) for row in matrix)
            or any(type(x) not in (int, str, Q) for row in matrix for x in row)):
        raise ValueError("expected a rectangular matrix of exact rational entries")
    if __package__:
        from . import positive_real as oracle
    else:
        import positive_real as oracle
    original = dict(kind="positiveRealHingeV1", rows=len(matrix), columns=len(matrix[0]),
                    rowMajor=[str(x) for row in matrix for x in row], signs=["-1", "1"])
    exact = oracle.validate(original, oracle.Meter(oracle.MAX_WORK, oracle.MAX_BITS))
    identity = oracle.problem_sha256(original)
    attempts = []
    report = dict(status="open", problemSha256=identity, attempts=attempts)
    if original["columns"] == 1:
        # There is no free polynomial coefficient. The exact endpoint checker
        # handles this case directly, including zero and tied objectives.
        try:
            candidate = oracle.propose(original)
            claim = oracle.verify(original, candidate)
        except (ValueError, ArithmeticError) as error:
            return dict(report, reason=f"constant recovery: {error}")
        attempts.append(dict(sign=candidate["sign"], status="verified"))
        return dict(report, status="verified", witness=candidate, goal=claim)

    try:
        import numpy as np
        from scipy.optimize import linprog
    except ImportError:
        return dict(report, reason="optional LP dependencies unavailable")
    try:
        with np.errstate(over="raise", invalid="raise"):
            b = np.asarray(exact, dtype=float)
            if not np.isfinite(b).all():
                return dict(report, reason="nonfinite floating input")
    except (ValueError, ArithmeticError) as error:
        return dict(report, reason=f"floating input: {error}")
    result = _search(original, exact, b, report, allow_bounds, np, linprog, oracle)
    if result["status"] != "open":
        return result

    # Uniformly tiny coefficients can disappear within absolute LP tolerances,
    # and large ones can exceed the solver's matrix limits. Only retry outside
    # the usual range, using a single power of two to preserve relative weights.
    # All exact equations, hinge sums and certificate checks use the original.
    scale = np.max(np.abs(b))
    if 0 < scale < 1e-5 or scale > 1e12:
        with np.errstate(under="ignore"):
            normalized = np.ldexp(b, -np.frexp(scale)[1])
        retry = _search(original, exact, normalized, dict(report, attempts=[]),
                        allow_bounds, np, linprog, oracle)
        if retry["status"] != "open":
            return retry
    return result


def _search(original, exact, b, report, allow_bounds, np, linprog, oracle):
    attempts = report["attempts"]
    identity = report["problemSha256"]
    try:
        with np.errstate(over="raise", invalid="raise"):
            # Share the two lower witnesses between the primal attempts.
            duals = {s: _dual(exact, b, s, np, linprog) for s in (-1, 1)}
    except (ValueError, ArithmeticError) as error:
        return dict(report, reason=f"dual recovery: {error}")
    candidates = {}
    for sign in (-1, 1):
        try:
            with np.errstate(over="raise", invalid="raise"):
                candidate = _candidate(exact, b, duals, sign, np, linprog)
            if candidate["lower"] != [duals[s][0] for s in (-1, 1)] or candidate["sign"] != str(sign):
                return dict(report, reason="inconsistent scalar candidate")
            candidates[sign] = candidate
            claim = oracle.verify(original, candidate)
        except (ValueError, ArithmeticError) as error:
            attempts.append(dict(sign=str(sign), status="open", reason=str(error)))
            continue
        if claim["problemSha256"] != identity or candidate["sign"] != str(sign):
            raise ValueError("recovery identity mismatch")
        attempts.append(dict(sign=str(sign), status="verified"))
        return dict(report, status="verified", witness=candidate, goal=claim)
    try:
        with np.errstate(over="raise", invalid="raise"):
            return _fallback(original, exact, b, duals, candidates, report, allow_bounds, np, linprog, oracle)
    except (ValueError, ArithmeticError) as error:
        return dict(report, reason=f"contact recovery: {error}")


def propose(matrix):
    """Compatibility interface returning only a complete, verified witness."""
    result = recover(matrix)
    if result["status"] == "verified":
        return result["witness"]
    reasons = [item["reason"] for item in result["attempts"]]
    raise ValueError("recovery open: " + result.get("reason", "; ".join(reasons)))
