"""Discover exact displacement charts and solve through certified structures."""

from collections import defaultdict
from dataclasses import dataclass
from fractions import Fraction
from math import gcd, isqrt

from .common import BudgetStop
from .displacement_verify import parse_problem

ZERO, ONE = Fraction(0), Fraction(1)
PRIMES = (65521, 65519, 65497, 65479, 104729, 130363, 1000003)
FAMILIES = ("scaled-cauchy", "toeplitz", "hankel", "permuted-toeplitz")


@dataclass(frozen=True)
class Representation:
    family: str
    data: dict


def _input(problem, work):
    a, b = parse_problem(problem)
    for row in a + [b]:
        for q in row:
            work.tick()
            work.observe(q)
    return a, b


def _dot(left, right, work):
    result = ZERO
    for a, b in zip(left, right, strict=True):
        if a and b:
            result = work.add(result, work.mul(a, b))
    return result


def _cross(a, b, c, d, work):
    return work.sub(work.mul(a, b), work.mul(c, d))


def _reciprocal_rank_two(a, work):
    n = len(a)
    for row in a:
        work.tick(n)
        if not all(row):
            raise ValueError("scaled Cauchy needs a zero-free matrix")
    if n < 2:
        raise ValueError("reciprocal rank-two route needs at least two rows")
    p = [work.div(ONE, row[0]) for row in a]
    q = None
    for j in range(1, n):
        col = [work.div(ONE, row[j]) for row in a]
        for i in range(1, n):
            determinant = _cross(p[0], col[i], p[i], col[0], work)
            if determinant:
                q = col
                k = i
                break
        if q is not None:
            break
    if q is None:
        raise ValueError("reciprocal array has rank one")
    r, s = [], []
    for j in range(n):
        top = work.div(ONE, a[0][j])
        bottom = work.div(ONE, a[k][j])
        rj = work.div(_cross(top, q[k], bottom, q[0], work), determinant)
        sj = work.div(_cross(p[0], bottom, p[k], top, work), determinant)
        for i in range(n):
            value = work.add(work.mul(p[i], rj), work.mul(q[i], sj))
            if work.mul(value, a[i][j]) != ONE:
                raise ValueError("reciprocal array exceeds rank two")
        r.append(rj)
        s.append(sj)
    return p, q, r, s


def _cauchy(a, work):
    p, q, r, s = _reciprocal_rank_two(a, work)
    # A shear moves zeros off the designated projective denominators.
    forbidden = {work.div(-qi, pi) for pi, qi in zip(p, q) if pi}
    forbidden.update(work.div(rj, sj) for rj, sj in zip(r, s) if sj)
    for count in range(2 * len(a) + 1):
        t = Fraction((count + 1) // 2 * (-1 if count % 2 == 0 else 1))
        work.tick()
        if t not in forbidden:
            break
    left = [work.add(qi, work.mul(t, pi)) for pi, qi in zip(p, q)]
    right = [work.sub(rj, work.mul(t, sj)) for rj, sj in zip(r, s)]
    x = [work.div(pi, qi) for pi, qi in zip(p, left)]
    y = [work.div(-sj, rj) for sj, rj in zip(s, right)]
    work.tick(len(a))
    if len(set(x)) != len(a) or len(set(y)) != len(a) or set(x) & set(y):
        raise ValueError("Cauchy axes repeat within an axis or meet across axes")
    return Representation("scaled-cauchy", {
        "row_nodes": x,
        "column_nodes": y,
        "row_weights": [work.div(ONE, qi) for qi in left],
        "column_weights": [work.div(ONE, rj) for rj in right],
    })


def _diagonals(a, row_order, column_order, work):
    n = len(a)
    d = [a[row_order[0]][column_order[j]] for j in range(n - 1, 0, -1)]
    d += [a[row_order[i]][column_order[0]] for i in range(n)]
    for i, orig_i in enumerate(row_order):
        for j, orig_j in enumerate(column_order):
            work.tick()
            if a[orig_i][orig_j] != d[n - 1 + i - j]:
                return None
    return d


def _path(edges, n, work):
    """Recover a directed or undirected Hamilton path from like-valued positions."""
    if len(edges) == n - 1:
        successors = {}
        predecessors = set()
        for i, j in edges:
            work.tick()
            if i in successors or j in predecessors:
                return None
            successors[i] = j
            predecessors.add(j)
        starts = set(range(n)) - predecessors
        if len(starts) != 1:
            return None
        order = [min(starts)]
        while order[-1] in successors and len(order) < n:
            work.tick()
            order.append(successors[order[-1]])
        return order if len(order) == n and len(set(order)) == n else None
    if len(edges) == 2 * (n - 1):
        edge_set = set(edges)
        adj = [[] for _ in range(n)]
        for i, j in edges:
            work.tick()
            if (j, i) not in edge_set:
                return None
            adj[i].append(j)
        starts = [i for i in range(n) if len(adj[i]) == 1]
        if len(starts) != 2 or any(len(row) not in (1, 2) for row in adj):
            return None
        order = [starts[0]]
        last = None
        while len(order) < n:
            work.tick()
            nxt = next((j for j in adj[order[-1]] if j != last), None)
            if nxt is None:
                break
            last = order[-1]
            order.append(nxt)
        return order if len(order) == n and len(set(order)) == n else None
    return None


def _shift_representation(a, family, work):
    n = len(a)
    ordinary = list(range(n))
    if family != "permuted-toeplitz":
        columns = ordinary if family == "toeplitz" else ordinary[::-1]
        diagonals = _diagonals(a, ordinary, columns, work)
        if diagonals is None:
            raise ValueError(f"no exact {family} identity in original order")
        return Representation(family, {"row_order": ordinary, "column_order": columns,
                                       "diagonals": diagonals})
    if n < 3:
        raise ValueError("permutation discovery needs at least three indices")
    cells = defaultdict(list)
    for i, row in enumerate(a):
        for j, value in enumerate(row):
            work.tick()
            cells[value].append((i, j))
    candidates = []
    path_colours = []
    for positions in cells.values():
        work.tick()
        if len(positions) == n and len({i for i, j in positions}) == n and len({j for i, j in positions}) == n:
            candidates.append(positions)
        if len(positions) in (n - 1, 2 * (n - 1)):
            path_colours.append(positions)
    for positions in candidates:
        matching = dict(positions)
        align = {j: i for i, j in positions}
        for edges in path_colours:
            work.tick()
            aligned = [(i, align[j]) for i, j in edges]
            if any(i == j for i, j in aligned):
                continue
            order = _path(aligned, n, work)
            if order is None:
                continue
            columns = [matching[i] for i in order]
            diagonals = _diagonals(a, order, columns, work)
            if diagonals is not None:
                return Representation(family, {"row_order": order, "column_order": columns,
                                               "diagonals": diagonals})
    raise ValueError("no verified Toeplitz permutation in the diagonal-colour path class")


def discover(problem, budget, family=None):
    """Construct an exact chart. No metadata describing its hidden nodes is accepted."""
    a, _ = _input(problem, budget)
    if family is not None and family not in FAMILIES:
        raise ValueError("unsupported displacement family")
    reasons = []
    for candidate in (family,) if family is not None else FAMILIES:
        try:
            if candidate == "scaled-cauchy":
                return _cauchy(a, budget)
            return _shift_representation(a, candidate, budget)
        except ValueError as exc:
            reasons.append(str(exc))
    raise ValueError("; ".join(reasons))


def _products(left, right, work, derivative=False):
    result = []
    for i, ai in enumerate(left):
        product = ONE
        for j, bj in enumerate(right):
            if derivative and i == j:
                continue
            product = work.mul(product, work.sub(ai, bj))
        result.append(product)
    return result


def _cauchy_solve(data, b, work):
    x, y = data["row_nodes"], data["column_nodes"]
    alpha, beta = data["row_weights"], data["column_weights"]
    # P(x_i) = Q(x_i)b_i/alpha_i. The second transform evaluates its
    # Lagrange interpolant at y_j without constructing any coefficients.
    q_at_x = _products(x, y, work)
    lprime_at_x = _products(x, x, work, derivative=True)
    l_at_y = _products(y, x, work)
    qprime_at_y = _products(y, y, work, derivative=True)
    coefficients = [
        work.div(work.mul(q, bi), work.mul(ai, p))
        for q, bi, ai, p in zip(q_at_x, b, alpha, lprime_at_x, strict=True)
    ]
    solution = []
    for j, node in enumerate(y):
        v = ZERO
        for i, xi in enumerate(x):
            v = work.add(v, work.div(coefficients[i], work.sub(node, xi)))
        solution.append(work.div(work.mul(l_at_y[j], v), work.mul(beta[j], qprime_at_y[j])))
    return solution


def _levinson(diagonals, b, work):
    n = len(b)
    origin = n - 1
    a0 = diagonals[origin]
    if not a0:
        raise ValueError("Levinson cannot start with a zero leading pivot")
    # A one-sided first difference has constant leading pivots. Solve it in
    # the direction of dependence, even for an arbitrary signed right side.
    # One step x = (b - edge * previous) / a0 grows numerator/denominator
    # width by at most 3*w + 1. Keep the old path under narrow bit limits.
    if n > 2 and not any(diagonals[:origin-1]) and not any(diagonals[origin+2:]):
        upper, lower = diagonals[origin-1], diagonals[origin+1]
        if not (upper and lower):
            width = max(max(q.numerator.bit_length(), q.denominator.bit_length())
                        for q in (*b, a0, upper, lower))
            if n * (3 * width + 1) <= work.max_bits:
                edge = upper or lower
                order = range(n-1, -1, -1) if upper else range(n)
                x = [ZERO] * n
                previous = ZERO
                for i in order:
                    rhs = work.sub(b[i], work.mul(edge, previous)) if edge and previous else b[i]
                    previous = x[i] = work.div(rhs, a0)
                return x, [a0] * n
    x = [work.div(b[0], a0)]
    pivots = [a0]
    if n == 1:
        return x, pivots
    f = [work.div(diagonals[origin - 1], a0)]
    g = [work.div(diagonals[origin + 1], a0)]
    for k in range(1, n):
        last_row = [diagonals[origin + k - j] for j in range(k)]
        first_row = [diagonals[origin - 1 - j] for j in range(k)]
        bottom = work.sub(a0, _dot(last_row, f, work))
        if not bottom:
            raise ValueError(f"Levinson leading block of order {k + 1} is singular")
        z = work.div(work.sub(b[k], _dot(last_row, x, work)), bottom)
        x = [work.sub(xi, work.mul(fi, z)) for xi, fi in zip(x, f)] + [z]
        pivots.append(bottom)
        if k + 1 == n:
            continue
        top = work.sub(a0, _dot(first_row, g, work))
        if not top:
            raise ValueError("Levinson inverse border is singular")
        a = work.div(work.sub(diagonals[origin - k - 1], _dot(first_row, f, work)), top)
        c = work.div(work.sub(diagonals[origin + k + 1], _dot(last_row, g, work)), bottom)
        new_f = [a] + [work.sub(fi, work.mul(gi, a)) for fi, gi in zip(f, g)]
        g = [work.sub(gi, work.mul(fi, c)) for fi, gi in zip(f, g)] + [c]
        f = new_f
    return x, pivots


def _shift_factors(d, n, work):
    v1 = [-d[n - 1 - (j + 1) % n] for j in range(n)]
    u2 = [ZERO] + [work.sub(d[(i - 1) - (n - 1) + n - 1], d[i + n - 1]) for i in range(1, n)]
    return [[ONE] + [ZERO] * (n - 1), u2], [v1, [ZERO] * (n - 1) + [ONE]]


def _wire(values):
    return [str(x) for x in values]


def _prime_for(pivots, values, work):
    for p in PRIMES:
        work.tick(len(pivots) + len(values))
        if (all(x.numerator % p and x.denominator % p for x in pivots) and
                all(x.denominator % p for x in values)):
            return p
    return None


def _dominant(a, row_order, column_order, work):
    try:
        for i, original_row in enumerate(row_order):
            off = ZERO
            for j, original_column in enumerate(column_order):
                if i != j:
                    entry = a[original_row][original_column]
                    if entry:
                        off = work.add(off, abs(entry))
                    else:
                        work.tick()
            if abs(a[original_row][column_order[i]]) <= off:
                return False
    except BudgetStop as error:
        if str(error) != "exact rational width cap reached":
            raise
        return False
    return True

def execute(problem, representation, budget):
    """Solve using the discovered local representation. Return an exact certificate."""
    a, b = _input(problem, budget)
    family = representation.family
    data = representation.data
    if family == "scaled-cauchy":
        solution = _cauchy_solve(data, b, budget)
        return {"family": family, "solution": _wire(solution),
                **{name: _wire(v) for name, v in data.items()}}
    if family not in FAMILIES:
        raise ValueError("unsupported structured execution family")
    row, col, d = (data[key] for key in ("row_order", "column_order", "diagonals"))
    transformed, pivots = _levinson(d, [b[i] for i in row], budget)
    solution = [ZERO] * len(a)
    for j, q in zip(col, transformed, strict=True):
        solution[j] = q
    u, v = _shift_factors(d, len(a), budget)
    if _dominant(a, row, col, budget):
        uniqueness = {"kind": "strict-diagonal-dominance"}
    else:
        p = _prime_for(pivots, d, budget)
        if p:
            uniqueness = {"kind": "prime", "prime": p}
        else:
            det = ONE
            for value in pivots:
                det = budget.mul(det, value)
            uniqueness = {"kind": "determinant", "value": str(det)}
    return {"family": family, "solution": _wire(solution), "row_order": row,
            "column_order": col, "diagonals": _wire(d), "u": [_wire(x) for x in u],
            "v": [_wire(x) for x in v], "uniqueness": uniqueness}


def propose(problem, budget, family=None):
    if family is not None:
        return execute(problem, discover(problem, budget, family), budget)
    reasons = []
    for candidate in FAMILIES:
        try:
            return execute(problem, discover(problem, budget, candidate), budget)
        except ValueError as exc:
            reasons.append(str(exc))
    raise ValueError("; ".join(reasons))


def _integer_rows(a, b, work):
    m, scales = [], []
    for row, bi in zip(a, b, strict=True):
        denom = 1
        for x in row + [bi]:
            work.tick(3)
            denom = denom // gcd(denom, x.denominator) * x.denominator
            work.observe(denom)
        scales.append(denom)
        padded = []
        for x in row + [bi]:
            work.tick(2)
            v = x.numerator * (denom // x.denominator)
            work.observe(v)
            padded.append(v)
        m.append(padded)
    return m, scales


def _back_substitute(m, work):
    n = len(m)
    out = [ZERO] * n
    for i in range(n - 1, -1, -1):
        rhs = work.sub(Fraction(m[i][n]), _dot([Fraction(x) for x in m[i][i + 1:n]],
                                              out[i + 1:], work))
        out[i] = work.div(rhs, Fraction(m[i][i]))
    return out


def _integer_cross(left, right, x, y, divisor, work):
    work.tick(4)
    a, b = left * right, x * y
    work.observe(a)
    work.observe(b)
    result = a - b
    work.observe(result)
    out, remainder = divmod(result, divisor)
    if remainder:
        raise ArithmeticError("non-exact Bareiss division")
    work.observe(out)
    return out


def fraction_free(problem, budget):
    """Classical row-scaled, pivoted fraction-free Bareiss control."""
    a, b = _input(problem, budget)
    m, scales = _integer_rows(a, b, budget)
    n = len(m)
    old_pivot = 1
    sign = 1
    for k in range(n):
        pivot = next((i for i in range(k, n) if m[i][k]), None)
        if pivot is None:
            raise ValueError("fraction-free control found a singular system")
        if pivot != k:
            m[pivot], m[k] = m[k], m[pivot]
            sign = -sign
        now = m[k][k]
        for i in range(k + 1, n):
            for j in range(k + 1, n + 1):
                m[i][j] = _integer_cross(m[i][j], now, m[i][k], m[k][j], old_pivot, budget)
            m[i][k] = 0
        old_pivot = now
    solution = _back_substitute(m, budget)
    order = range(len(a))
    if _dominant(a, order, order, budget):
        return {"family": "fraction-free", "solution": _wire(solution),
                "uniqueness": {"kind": "strict-diagonal-dominance"}}
    p = _prime_for([Fraction(old_pivot)], [Fraction(1, q) for q in scales], budget)
    if p:
        uniqueness = {"kind": "prime", "prime": p}
    else:
        det = Fraction(sign * old_pivot)
        for q in scales:
            det = budget.div(det, Fraction(q))
        uniqueness = {"kind": "determinant", "value": str(det)}
    return {"family": "fraction-free", "solution": _wire(solution), "uniqueness": uniqueness}


def _modular_inverse(integer, p, work):
    n = len(integer)
    m = [[q % p for q in row[:n]] + [int(i == j) for j in range(n)]
         for i, row in enumerate(integer)]
    work.tick(n * n)
    work.observe(p - 1)
    for k in range(n):
        i = next((i for i in range(k, n) if m[i][k]), None)
        if i is None:
            return None
        m[k], m[i] = m[i], m[k]
        inv = pow(m[k][k], -1, p)
        work.tick()
        pivot = [(q * inv) % p for q in m[k]]
        work.tick(4 * n)
        for i in range(n):
            if i != k and m[i][k]:
                factor = m[i][k]
                m[i] = [(a - factor * b) % p for a, b in zip(m[i], pivot)]
                work.tick(6 * n)
        m[k] = pivot
    return [row[n:] for row in m]


def _reconstruct(residue, modulus, work):
    bound = isqrt(modulus // 2)
    previous, current = modulus, residue
    old_denominator, denominator = 0, 1
    while current > bound:
        quotient, remainder = divmod(previous, current)
        work.tick(4)
        previous, current = current, remainder
        old_denominator, denominator = denominator, old_denominator - quotient * denominator
        work.observe(denominator)
    if not denominator or abs(denominator) > bound or gcd(denominator, modulus) != 1:
        return None
    if gcd(denominator, current) != 1:
        return None
    work.tick(4)
    if (current - residue * denominator) % modulus:
        return None
    return work.observe(Fraction(current, denominator))


def dixon(problem, budget, max_digits=48):
    """Bounded p-adic lifting and rational reconstruction control."""
    if type(max_digits) is not int or not 1 <= max_digits <= 128:
        raise ValueError("Dixon digit limit must be in [1,128]")
    a, b = _input(problem, budget)
    integer, scales = _integer_rows(a, b, budget)
    n = len(a)
    inverse = None
    for p in PRIMES:
        budget.tick(n)
        if any(scale % p == 0 for scale in scales):
            continue
        inverse = _modular_inverse(integer, p, budget)
        if inverse is not None:
            break
    if inverse is None:
        raise ValueError("Dixon did not find a usable prime in the bounded set")
    residual = [row[n] for row in integer]
    residues = [0] * n
    modulus = 1
    for _ in range(max_digits):
        digits = []
        reduced_rhs = [q % p for q in residual]
        budget.tick(n)
        for row in inverse:
            budget.tick(2 * n + 1)
            digit = sum(aij * q for aij, q in zip(row, reduced_rhs)) % p
            digits.append(digit - p if digit > p // 2 else digit)
        for i in range(n):
            budget.tick(2 * n + 4)
            products = [aij * q for aij, q in zip(integer[i][:n], digits)]
            for value in products:
                budget.observe(Fraction(value))
            right = residual[i] - sum(products)
            budget.observe(Fraction(right))
            residual[i], rem = divmod(right, p)
            if rem:
                raise ArithmeticError("Dixon digit did not cancel the residual")
            residues[i] += modulus * digits[i]
            budget.observe(Fraction(residues[i]))
        modulus *= p
        budget.tick()
        budget.observe(Fraction(modulus))
        candidate = [_reconstruct(q % modulus, modulus, budget) for q in residues]
        if all(x is not None for x in candidate) and all(
                _dot(row, candidate, budget) == rhs for row, rhs in zip(a, b, strict=True)):
            return {"family": "dixon", "solution": _wire(candidate),
                    "uniqueness": {"kind": "prime", "prime": p}}
    raise ValueError("Dixon exhausted the p-adic digit limit before a verified solution")
