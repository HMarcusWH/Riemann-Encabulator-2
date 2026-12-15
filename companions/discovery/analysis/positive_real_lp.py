"""Opt-in numerical proposal and independent exact replay on a frozen matrix.

The LP searches scalar Toeplitz lower bounds, then fits one feasible filter
on each candidate face. A numerical optimizer can fail to find valid evidence.
Only the existing rational checker decides whether the requested optimum holds.
"""
from fractions import Fraction as Q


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
                     bounds=(0, 1), method="highs")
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
                  A_eq=eq, b_eq=-b[partial, 0], bounds=(None, None), method="highs")
    if not fit.success or not np.isfinite(fit.x).all():
        raise ValueError(f"primal LP status {fit.status}")
    active = np.where(abs(b[:, 0]+b[:, 1:]@fit.x[:-1]) < 1e-6)[0]
    a = [Q(1)]+solve((matrix[i][1:]+[-matrix[i][0]] for i in active), d-1, fit.x[:-1])
    return dict(a=list(map(str, a)), value=str(value), sign=str(sign),
                lower=[duals[s][0] for s in (-1, 1)],
                boundary="l1" if sum(map(abs, a[1:])) <= 1 else "chebyshev")


def recover(matrix):
    """Try negative then positive, with independent exact admission before return.

    The first verified orientation wins a tie. Invalid input is rejected.
    An open report has no candidate, goal or claimed bound. A solver failure
    or exhausted exact checker is inconclusive, never an infeasibility result.
    """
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
            # Share the two lower witnesses between the primal attempts.
            duals = {s: _dual(exact, b, s, np, linprog) for s in (-1, 1)}
    except (ValueError, ArithmeticError) as error:
        return dict(report, reason=f"dual recovery: {error}")
    for sign in (-1, 1):
        try:
            with np.errstate(over="raise", invalid="raise"):
                candidate = _candidate(exact, b, duals, sign, np, linprog)
            claim = oracle.verify(original, candidate)
        except (ValueError, ArithmeticError) as error:
            attempts.append(dict(sign=str(sign), status="open", reason=str(error)))
            continue
        if claim["problemSha256"] != identity or candidate["sign"] != str(sign):
            raise ValueError("recovery identity mismatch")
        attempts.append(dict(sign=str(sign), status="verified"))
        return dict(report, status="verified", witness=candidate, goal=claim)
    return report


def propose(matrix):
    """Compatibility interface returning only a complete, verified witness."""
    result = recover(matrix)
    if result["status"] == "verified":
        return result["witness"]
    reasons = [item["reason"] for item in result["attempts"]]
    raise ValueError("recovery open: " + result.get("reason", "; ".join(reasons)))
