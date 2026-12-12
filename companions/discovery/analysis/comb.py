"""Construct extremal periodic gap witnesses and check finite degree obstructions."""
from math import comb, isqrt
from fractions import Fraction as Q
from functools import lru_cache

MAX_COEFFICIENT_BITS = 2048
MAX_PRODUCTS = 256
FEASIBILITY = "feasibility/1"


def parameters(goal):
    fields = {"kind", "spacing_inverse", "gap_steps"}
    if (type(goal) is not dict or set(goal) not in (fields, fields | {"query"})
            or ("query" in goal and goal["query"] != FEASIBILITY)
            or goal["kind"] != "signed-comb" or type(goal["spacing_inverse"]) is not int
            or goal["spacing_inverse"] not in (4, 8)):
        raise ValueError("expected a signed-comb goal on a quarter or eighth lattice")
    m, gap = goal["spacing_inverse"], goal["gap_steps"]
    if type(gap) is not int or not m <= gap <= m * m // 2:
        raise ValueError("gap_steps specifies an open gap of radius at least one")
    return m, gap


def combine(a, b, sign=1):
    return tuple(x + sign * y for x, y in zip(a, b, strict=True))


def chebyshev_ring(n):
    """Compute in Z[x]/C_d where C_d(2 cos t) = 2 cos(dt), d=n/4."""
    d = n // 4
    polys = [[2] + [0] * d, [0, 1] + [0] * (d - 1)]
    for _ in range(2, d + 1):
        polys.append(combine([0, *polys[-1][:-1]], polys[-2], -1))
    relation = tuple((k, c) for k, c in enumerate(polys[-1][:d]) if c)

    # One proposal owns this cache. At d <= 16 each input has <= 16 entries
    # of <= 2048 bits. Each product coefficient starts below 2**4100, and
    # <= 15 reductions grow it by at most 673 each (largest |c| is 672).
    # Thus 256 keys and products retain < 4.1 MiB of coefficient payload.
    @lru_cache(maxsize=MAX_PRODUCTS)
    def multiply(a, b):
        terms = [0] * (2 * d - 1)
        for i, x in enumerate(a):
            if x:
                for j, y in enumerate(b):
                    terms[i + j] += x * y
        for j in reversed(range(d, len(terms))):
            if terms[j]:
                for k, c in relation:
                    terms[j - d + k] -= terms[j] * c
        return tuple(terms[:d])

    table = [tuple(values[:d]) for values in polys[:2]]
    while len(table) < n:
        table.append(combine(multiply(table[-1], table[1]), table[-2], -1))
    return table, multiply


@lru_cache(maxsize=2)
def _endpoint(m):
    """Immutable low half of z^h times the product of z² - C_r(x) z + 1."""
    n = m * m
    h = n // 4
    table, multiply = chebyshev_ring(n)
    zero = (0,) * h
    poly = [(1,) + zero[1:]] + [zero] * h
    for r in range(h):
        # Descending updates preserve the previous two coefficients. Higher
        # powers cannot contribute back to this half of the reciprocal product.
        for j in range(min(h, 2 * r + 2), 0, -1):
            row = combine(poly[j], multiply(table[r], poly[j - 1]), -1)
            poly[j] = combine(row, poly[j - 2]) if j >= 2 else row
    return (zero,) * h + tuple(poly)


def propose(goal):
    m, gap = parameters(goal)
    n = m * m
    if gap > n // 4:
        if "query" not in goal:
            raise ArithmeticError("no finite signed witness, use query feasibility/1 for the obstruction")
        return {"obstruction": "degree/1", "degree_bound": n - 2 * gap,
                "required_roots": 2 * gap - 1}
    # Reuse the endpoint polynomial for every smaller open gap. Each proof
    # owns its wire arrays, even when two requests use the same polynomial.
    return {"half_weights": [list(row) for row in _endpoint(m)]}


def cyclotomic(row, n):
    """Expand x^r=(z+z^-1)^r, z^n=1 and z^(n/2)=-1."""
    coefficients = [0] * (n // 2)
    for degree, value in enumerate(row):
        if value:
            for k in range(degree + 1):
                sign, index = divmod((degree - 2 * k) % n, n // 2)
                coefficients[index] += (-1 if sign else 1) * value * comb(degree, k)
    return coefficients


def real_intervals(weights, m):
    """Integer interval Horner evaluation at the positive nested square root."""
    for bits in (48, 128, 384, 1024, 3072):
        unit = 1 << bits
        lo = hi = 0
        for _ in range(2 if m == 4 else 4):
            lo = isqrt((2 * unit + lo) * unit)
            hi = isqrt((2 * unit + hi) * unit) + 1
        bounds = []
        for row in weights:
            lower = upper = 0
            for c in reversed(row):
                lower = c * unit + min(lo * lower, hi * lower) // unit
                upper = c * unit - (-max(lo * upper, hi * upper) // unit)
            if any(row) and lower <= 0 <= upper:
                break
            bounds.append((Q(lower, unit), Q(upper, unit)))
        if len(bounds) == len(weights):
            return bounds
    raise ArithmeticError("algebraic sign separation exhausted")


def verify(goal, cert):
    m, gap = parameters(goal)
    n = m * m
    if type(cert) is not dict:
        raise ValueError("expected a signed-comb proof")
    if "query" in goal and set(cert) == {"obstruction", "degree_bound", "required_roots"}:
        # The support [gap, n-gap] gives W(z)=z^gap P(z). Every missing
        # Fourier mode forces a different nonzero root of P. Reconstruct the
        # missing residues directly, independently of the proposer's cutoff.
        degree = (n - gap) - gap
        roots = len({k % n for k in range(1 - gap, gap)})
        if (cert["obstruction"] != "degree/1"
                or type(cert["degree_bound"]) is not int or cert["degree_bound"] != degree
                or type(cert["required_roots"]) is not int or cert["required_roots"] != roots
                or roots <= degree):
            raise ValueError("false signed-comb degree obstruction")
        return {"status": "established", "scope": "finite Fourier gap obstruction",
                "period_steps": n, "spacing": str(Q(1, m)), "gap_radius": str(Q(gap, m)),
                "feasible": False, "obstruction": "degree/1", "degree_bound": degree,
                "required_roots": roots}
    if set(cert) != {"half_weights"}:
        raise ValueError("expected half_weights")
    half = cert["half_weights"]
    if (type(half) is not list or len(half) != n // 2 + 1
            or any(type(p) is not list or len(p) != n // 4 or any(
                type(c) is not int or c.bit_length() > MAX_COEFFICIENT_BITS for c in p) for p in half)):
        raise ValueError("invalid real cyclotomic coefficients")
    if any(any(row) for row in half[:gap]):
        raise ValueError("an atom is inside the requested gap")
    slots = [cyclotomic(row, n) for row in half]
    vectors = slots + slots[-2:0:-1]
    active = [(j, [(t, x) for t, x in enumerate(row) if x])
              for j, row in enumerate(vectors) if any(row)]
    for k, expected in enumerate(vectors):
        actual = [0] * (n // 2)
        for j, row in active:
            for t, value in row:
                sign, slot = divmod((t - j * k) % n, n // 2)
                actual[slot] += -value if sign else value
        if actual != [m * x for x in expected]:
            raise ValueError("DFT eigenrelation failed")
    bounds = real_intervals(half, m)
    positive = [j for j, (a, _) in enumerate(bounds) if j % m and a > 0]
    negative = [j for j, (_, b) in enumerate(bounds) if j % m and b < 0]
    if not positive or not negative:
        raise ValueError("both off-lattice signs are required")
    # Radius m/2 covers both copies of every off-integer mode in one period.
    mass = 2 * sum(bounds[j][0] for j in positive)
    lower = 4 * mass / (Q(22, 7) * (m // 2) * m) ** 2
    max_weight = max(max(abs(lo), abs(hi)) for lo, hi in bounds)
    return {**({"feasible": True} if "query" in goal else {}),
            "status": "established", "scope": "finite Fourier and sign identities",
            "period_steps": n, "spacing": str(Q(1, m)), "gap_radius": str(Q(gap, m)),
            "positive_off_grid": positive, "negative_off_grid": negative,
            "variation_growth_constant": str(2 * m * max_weight),
            "lift": {"status": "conditional", "premises": [
                "Poisson summation for shifted combs under the 2pi convention",
                "Zeta23 signed gap negative weighted mass theorem"],
                "off_lattice_negative_sinc2_mass_lower": str(lower)}}


def samples():
    return [{"kind": "signed-comb", "spacing_inverse": m, "gap_steps": m} for m in (4, 8)]
