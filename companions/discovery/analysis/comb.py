"""Search for periodic gap witnesses by projection. Replay in a second ring."""
from math import comb, gcd, isqrt
from fractions import Fraction as Q
from functools import lru_cache

MAX_COEFFICIENT_BITS = 2048
MAX_PRODUCTS = 256


def parameters(goal):
    if (type(goal) is not dict or set(goal) != {"kind", "spacing_inverse", "gap_steps"}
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


def primitive(vector):
    common = gcd(*(abs(x) for row in vector for x in row))
    if not common:
        return None
    return tuple(tuple(x // common for x in row) for row in vector)


def candidates(m, gap):
    """Project even coordinate pairs by m I + DFT, then eliminate gap rows."""
    n = m * m
    table, multiply = chebyshev_ring(n)
    columns = []
    for j in range(n // 2 + 1):
        column = []
        for k in range(n // 2 + 1):
            row = table[(j * k) % n]
            if j in (0, n // 2):
                row = tuple(x // 2 for x in row)
            if j == k:
                row = (row[0] + m, *row[1:])
            column.append(row)
        columns.append(column)
    for k in range(gap):
        pivot = next((vec for vec in columns if any(vec[k])), None)
        if pivot is None:
            continue
        survivors = []
        for vec in columns:
            if vec is pivot:
                continue
            if any(vec[k]):
                vec = primitive([combine(multiply(pivot[k], b), multiply(vec[k], a), -1)
                                 for a, b in zip(pivot, vec, strict=True)])
            if vec is not None and any(abs(x).bit_length() > MAX_COEFFICIENT_BITS
                                       for row in vec for x in row):
                raise ArithmeticError("projected column exceeded the coefficient budget")
            if vec is not None:
                survivors.append(vec)
        columns = survivors
    for vec in columns:
        yield {"half_weights": [list(row) for row in vec]}


def propose(goal):
    m, gap = parameters(goal)
    # Stable sorting preserves the original tie-break among valid witnesses.
    ordered = sorted(candidates(m, gap), key=lambda p: len(str(p["half_weights"])))
    for candidate in ordered:
        try:
            verify(goal, candidate)
        except (ValueError, ArithmeticError):
            continue
        return candidate
    raise ArithmeticError("no signed witness with both off-lattice signs found")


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
    if type(cert) is not dict or set(cert) != {"half_weights"}:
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
    return {"status": "established", "scope": "finite Fourier and sign identities",
            "period_steps": n, "spacing": str(Q(1, m)), "gap_radius": str(Q(gap, m)),
            "positive_off_grid": positive, "negative_off_grid": negative,
            "variation_growth_constant": str(2 * m * max_weight),
            "lift": {"status": "conditional", "premises": [
                "Poisson summation for shifted combs under the 2pi convention",
                "Zeta23 signed gap negative weighted mass theorem"],
                "off_lattice_negative_sinc2_mass_lower": str(lower)}}


def samples():
    return [{"kind": "signed-comb", "spacing_inverse": m, "gap_steps": m} for m in (4, 8)]
