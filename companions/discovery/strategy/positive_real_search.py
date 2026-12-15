"""Untrusted finite filter search. Only the independent leaf accepts a minimum."""
from itertools import combinations, islice
from .common import BudgetStop, ONE, ZERO, dot, vector


def dictionary(d):
    yield [ONE] + [ZERO]*(d-1)
    for j in range(1, d):
        for sign in (-ONE, ONE):
            a = [ONE] + [ZERO]*(d-1)
            a[j] = sign
            yield a


def solve_square(rows, rhs, work):
    """Small rational Gauss-Jordan recovery, declining singular active sets."""
    m = [[*r, x] for r, x in zip(rows, rhs, strict=True)]
    for k in range(len(rows)):
        j = next((j for j in range(k, len(m)) if m[j][k]), None)
        if j is None:
            return None
        m[k], m[j] = m[j], m[k]
        m[k] = [work.div(x, m[k][k]) for x in m[k]]
        for i in range(len(m)):
            if i != k and m[i][k]:
                m[i] = work.scaled_subtract(m[i], m[i][k], m[k])
    return [r[-1] for r in m]


def candidates(matrix, d, active, work):
    yield from dictionary(d)
    if active:
        # A vanishing output fixes a linear equation in the free coefficients.
        # Several tied rows can name the same breakpoint. Charge each solve
        # but score a repeated scalar breakpoint only once, in first-seen order.
        seen = set()
        for basis in islice(combinations(matrix, d-1), 4096):
            work.tick()
            solution = solve_square([r[1:] for r in basis], [-r[0] for r in basis], work)
            if solution is not None:
                norm = ZERO
                for x in solution:
                    norm = work.add(norm, abs(x))
                if norm <= 1:
                    if d == 2:
                        work.tick()
                        if solution[0] in seen:
                            continue
                        seen.add(solution[0])
                    yield [ONE, *solution]


def _fill_scalar(matrix, free, residual, work):
    """For one equation the available moments form a closed interval.

    Take whole matching contributions in row order, then at most one
    fractional contribution. Opposite slopes can only reduce capacity.
    """
    pairs = []
    for i in free:
        work.tick()
        slope = matrix[i][1]
        if not slope or (slope > 0) != (residual > 0):
            continue
        if abs(slope) >= abs(residual):
            pairs.append([i, str(work.div(residual, slope))])
            return pairs
        pairs.append([i, "1"])
        residual = work.sub(residual, slope)
    return None


def _fill_box(matrix, free, rhs, work):
    """Exact bounded phase I for M_free^T u = rhs with 0 <= u <= 1.

    Only the nonconstant columns are equations. Start with one artificial
    basic variable per equation, minimizing their sum. Complement any real
    variable at its upper bound so every nonbasic variable stays at zero.
    The tableau has at most 23 rows, even for thousands of ties.
    """
    n, m = len(free), len(rhs)
    work.tick(m*(n+m+1))
    basis = list(range(n, n+m))
    flipped = set()
    rows = []
    for j, b in enumerate(rhs):
        col = [matrix[i][j+1] for i in free]
        if b < 0:
            col = [work.sub(ZERO, v) for v in col]
        rows.append(col + [ONE if j == k else ZERO for k in range(m)] + [abs(b)])

    for _ in range(4096):
        work.tick(m)
        artificial = [k for k, i in enumerate(basis) if i >= n]
        if not any(rows[k][-1] for k in artificial):
            values = [ZERO]*n
            for k, i in enumerate(basis):
                if i < n:
                    values[i] = rows[k][-1]
            for i in flipped:
                values[i] = work.sub(ONE, values[i])
            work.tick(n)
            return [[i, str(x)] for i, x in zip(free, values, strict=True) if x]

        # Bland ordering gives deterministic choices at degenerate vertices.
        basic = set(basis)
        for j in range(n+m):
            work.tick()
            if j in basic:
                continue
            cost = ZERO if j < n else ONE
            for k in artificial:
                cost = work.sub(cost, rows[k][j])
            if cost < 0:
                break
        else:
            return None

        # A basic variable can hit either bound, or the entering variable
        # can reach one before any basic variable leaves.
        steps = [(ONE, j, None, True)] if j < n else []
        for k, i in enumerate(basis):
            a, b = rows[k][j], rows[k][-1]
            if a > 0:
                steps.append((work.div(b, a), i, k, False))
            elif a < 0 and i < n:
                steps.append((work.div(work.sub(b, ONE), a), i, k, True))
        if not steps:
            return None
        _, leaving, pivot, upper = min(steps)
        if pivot is not None:
            basis[pivot] = j
            row = rows[pivot]
            rows[pivot] = [work.div(x, row[j]) for x in row]
            for k in range(m):
                if k != pivot and rows[k][j]:
                    rows[k] = work.scaled_subtract(rows[k], rows[k][j], rows[pivot])
        if upper:
            flipped.symmetric_difference_update((leaving,))
            for row in rows:
                row[-1] = work.sub(row[-1], row[leaving])
                row[leaving] = work.sub(ZERO, row[leaving])
    # A search limit gives no mathematical infeasibility claim.
    return None


def _fixed_suffices(matrix, fixed, rhs, sign, target, work):
    """Retain a successful old box, including slack at the other sign.

    A metered Schur test is only a search preference. All proposed boxes
    still go through the independent admission checker.
    """
    diag = ZERO
    for i, _ in fixed:
        diag = work.add(diag, matrix[i][0])
    diag = work.sub(diag if sign == 1 else -diag, target)
    if len(rhs) == 1:
        return diag >= abs(rhs[0])
    if diag <= 0:
        return False  # The zero-moment case was already handled.
    moments = [diag, *[(-x if sign == 1 else x) for x in rhs]]
    d = len(moments)
    work.tick(d*d)
    a = [[moments[abs(i-j)] for j in range(d)] for i in range(d)]
    for k in range(d):
        if a[k][k] < 0:
            return False
        if not a[k][k]:
            if any(a[k][k+1:]):
                return False
            continue
        for i in range(k+1, d):
            if a[k][i]:
                ratio = work.div(a[k][i], a[k][k])
                for j in range(i, d):
                    a[i][j] = work.sub(a[i][j], work.mul(ratio, a[k][j]))
    return True


def dual(matrix, values, s, active, work, target):
    d = len(matrix[0])
    fixed, free = [], []
    for i, value in enumerate(values):
        work.tick()
        if value*s > 0:
            fixed.append([i, "1"])
        elif not value:
            free.append(i)
    if not active or d == 1 or not free:
        return fixed

    rhs = [ZERO]*(d-1)
    for i, _ in fixed:
        rhs = [work.sub(u, v) for u, v in zip(rhs, matrix[i][1:], strict=True)]
    # Preserve the original sparse basis and row ordering when it works.
    for indices in islice(combinations(free, d-1), 4096):
        work.tick()
        system = [[matrix[i][j] for i in indices] for j in range(1, d)]
        x = solve_square(system, rhs, work)
        if x is not None and all(0 <= v <= 1 for v in x):
            return sorted(fixed + [[i, str(v)] for i, v in zip(indices, x, strict=True) if v])
    if not any(rhs) or (d == 2 and len(free) == 1):
        return fixed
    if _fixed_suffices(matrix, fixed, rhs, s, target, work):
        return fixed
    extra = (_fill_scalar(matrix, free, rhs[0], work) if d == 2
             else _fill_box(matrix, free, rhs, work))
    return sorted(fixed + extra) if extra else fixed


def propose(problem, work, active):
    d, h = problem["dimension"], problem["rows"]
    data = vector(problem["rowMajor"], d*h, work)
    matrix = [data[i:i+d] for i in range(0, len(data), d)]
    best = {}
    for a in candidates(matrix, d, active, work):
        work.tick(h)
        values = [dot(row, a, work) for row in matrix]
        for s in map(int, problem["signs"]):
            q = ZERO
            for value in values:
                if s*value > 0:
                    q = work.add(q, s*value)
            if s not in best or q < best[s][0]:
                best[s] = q, a, values
    winner = min(best, key=lambda s: (best[s][0], -s))
    q, a, _ = best[winner]
    lower = []
    for s, (_, _, values) in best.items():
        box = dual(matrix, values, s, active, work, q) if q else []
        lower.append({"sign": str(s), "box": box})
    try:
        witness = {"a": list(map(str, a)), "boundary": "l1", "value": str(q),
                   "sign": str(winner), "lower": lower}
    except ValueError as exc:
        raise BudgetStop("filter output width") from exc
    return witness
