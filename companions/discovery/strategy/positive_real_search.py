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
        for basis in islice(combinations(matrix, d-1), 4096):
            work.tick()
            solution = solve_square([r[1:] for r in basis], [-r[0] for r in basis], work)
            if solution is not None:
                norm = ZERO
                for x in solution:
                    norm = work.add(norm, abs(x))
                if norm <= 1:
                    yield [ONE, *solution]


def dual(matrix, values, s, active, work):
    d = len(matrix[0])
    fixed, free = [], []
    for i, value in enumerate(values):
        work.tick()
        if value*s > 0:
            fixed.append([i, "1"])
        elif not value:
            free.append(i)
    if active and d > 1 and len(free) >= d-1:
        # Fill zero rows fractionally to cancel all off-diagonal moments.
        rhs = [ZERO]*(d-1)
        for i, _ in fixed:
            rhs = [work.sub(u, v) for u, v in zip(rhs, matrix[i][1:], strict=True)]
        for indices in islice(combinations(free, d-1), 4096):
            work.tick()
            system = [[matrix[i][j] for i in indices] for j in range(1, d)]
            x = solve_square(system, rhs, work)
            if x is not None and all(0 <= v <= 1 for v in x):
                return sorted(fixed + [[i, str(v)] for i, v in zip(indices, x, strict=True) if v])
    return fixed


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
        box = dual(matrix, values, s, active, work) if q else []
        lower.append({"sign": str(s), "box": box})
    try:
        witness = {"a": list(map(str, a)), "boundary": "l1", "value": str(q),
                   "sign": str(winner), "lower": lower}
    except ValueError as exc:
        raise BudgetStop("filter output width") from exc
    return witness
