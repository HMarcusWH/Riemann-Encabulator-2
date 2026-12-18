"""Sharp aggregate spectra under several positive-rank and trace budgets.

This is a research solver for small lists of groups, independent of matrix
dimension. See README.md for the model, proof and certificate semantics.
"""

from fractions import Fraction as Q


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def rational(text):
    require(type(text) is str, "expected a rational string")
    try:
        value = Q(text)
    except (ValueError, ZeroDivisionError) as error:
        raise ValueError("invalid rational") from error
    require(str(value) == text, "expected a reduced rational")
    return value


def count(value, upper):
    require(type(value) is int and 0 <= value <= upper, "invalid dimension")
    return value


def read(goal):
    keys = {"n", "p", "a", "T", "tail", "other", "power", "budget"}
    require(type(goal) is dict and goal.keys() == keys, "invalid goal fields")
    n = goal["n"]
    require(type(n) is int and n >= 1, "invalid ambient dimension")
    p = count(goal["p"], n)
    power = goal["power"]
    require(type(power) is int and 1 <= power <= 16, "expected power in 1..16")
    a, t, tail, budget = (rational(goal[k]) for k in ("a", "T", "tail", "budget"))
    require(min(a, tail, budget) >= 0, "negative budget")
    require(type(goal["other"]) is list, "expected a list of disturbances")
    groups = []
    for item in goal["other"]:
        require(type(item) is list and len(item) == 2, "expected a pair")
        r, b = count(item[0], n), rational(item[1])
        require(b >= 0, "negative positive-trace cap")
        if r:
            groups.append((r, b))
    if tail:
        groups.append((n, tail))
    return n, p, a, max(t, Q(0)), groups, power, budget


def envelope(n, p, total, groups):
    """Return the decreasing slopes of the least concave majorant, in runs."""
    ordered = sorted(groups, key=lambda group: group[1] / group[0], reverse=True)
    y = total - sum(b for _, b in ordered)
    if not p and y > 0:
        return None
    points = [(0, Q(0))]
    if 0 < p < n:
        points.append((p, y))
    x = p
    for r, b in ordered:
        x += r
        y += b
        if x >= n:
            break
        points.append((x, y))
    points.append((n, total))
    hull = []
    for x, y in points:
        while len(hull) >= 2:
            i, u = hull[-2]
            j, v = hull[-1]
            if (v - u) * (x - j) > (y - v) * (j - i):
                break
            hull.pop()
        hull.append((x, y))
    return [(j - i, (v - u) / (j - i))
            for (i, u), (j, v) in zip(hull, hull[1:])]


def encode(profile):
    if profile is None:
        return "trace"
    return [[d, str(rate)] for d, rate in profile]


def propose(goal):
    n, p, a, total, groups, power, budget = read(goal)

    def spectrum(r):
        return envelope(n, p, total, groups + ([(r, a)] if r else []))

    lo, hi = 0, n + 1
    while lo < hi:
        mid = (lo + hi) // 2
        trial = spectrum(mid)
        if trial is None or sum(d * rate**power for d, rate in trial) > budget:
            lo = mid + 1
        else:
            hi = mid
    return {
        "rank": lo if lo <= n else None,
        "attain": encode(spectrum(lo)) if lo <= n else [],
        "exclude": encode(spectrum(lo - 1)) if lo else [],
    }


def check_profile(n, p, total, groups, profile):
    """Check all prefix constraints and support of each interior corner.

    A nonincreasing spectrum with both properties is simultaneously attainable
    and a universal lower bound. No hull construction or rank search is run.
    """
    if profile == "trace":
        require(not p and sum(b for _, b in groups) < total, "false trace obstruction")
        return None
    require(type(profile) is list and profile, "empty profile")
    corners = {0: Q(0)}
    x, y, previous = 0, Q(0), None
    runs = []
    for row in profile:
        require(type(row) is list and len(row) == 2, "invalid spectrum block")
        width, rate = count(row[0], n), rational(row[1])
        require(width and rate >= 0 and (previous is None or previous > rate),
                "expected positive widths and strictly decreasing nonnegative levels")
        x += width
        y += width * rate
        corners[x] = y
        previous = rate
        runs.append((width, rate))
    require(x == n and y == total, "wrong dimension or trace")

    # Traverse the smallest cap per dimension first, independently of the
    # proposer. Dropping groups from the prefix increases its complement cap.
    active = {0, n}
    k = p + sum(r for r, _ in groups)
    bound = total
    idx = len(runs) - 1
    for r, b in sorted(groups, key=lambda group: group[1] / group[0]) + [(0, Q(0))]:
        if k <= n:
            while idx >= 0 and k < x - runs[idx][0]:
                width, rate = runs[idx]
                x -= width
                y -= width * rate
                idx -= 1
            require(idx >= 0, "invalid prefix length")
            actual = y - (x - k) * runs[idx][1]
            require(actual >= bound, "prefix fails a trace inequality")
            if actual == bound:
                active.add(k)
        k -= r
        bound -= b
    require(corners.keys() <= active, "unsupported interior corner")
    return runs


def verify(goal, proof):
    n, p, a, total, groups, power, budget = read(goal)
    require(type(proof) is dict and proof.keys() == {"rank", "attain", "exclude"},
            "wrong certificate fields")

    def check(r, profile):
        runs = check_profile(n, p, total, groups + ([(r, a)] if r else []), profile)
        if runs is None:
            return None
        return sum(d * rate**power for d, rate in runs)

    rank = proof["rank"]
    if rank is None:
        require(proof["attain"] == [], "unexpected spectrum")
        competitor = n
    else:
        count(rank, n)
        value = check(rank, proof["attain"])
        require(value is not None and value <= budget, "failed attainment")
        competitor = rank - 1
    if competitor >= 0:
        value = check(competitor, proof["exclude"])
        require(value is None or value > budget, "failed strict exclusion")
    else:
        require(proof["exclude"] == [], "unexpected exclusion")
    return rank


def permits_tail(n, p, r, a, total, energy, tail):
    """Independent inverse test for a single signal and a soft disturbance.

    All scalar budgets are Fractions. The proof in README.md reduces the
    continuum of weighted inequalities to at most three rational evaluations.
    """
    require(type(n) is int and n >= 1, "invalid dimension")
    count(p, n)
    count(r, n - p)
    for value in (a, total, energy, tail):
        require(type(value) in (int, Q) and value >= 0, "nonnegative rational required")
    t, f = Q(total), Q(energy)
    slack = f - t * t / n
    if slack < 0:
        return False
    d = n - p - r
    u, v = d * t / n - tail, r * t / n - a

    # q(x) = slack * variance - (u + v*x)^2.
    quadratic = slack * (r - Q(r * r, n)) - v * v
    linear = -slack * Q(2 * r * d, n) - 2 * u * v
    constant = slack * (d - Q(d * d, n)) - u * u
    points = [Q(0), Q(1)]
    if quadratic > 0:
        vertex = -linear / (2 * quadratic)
        if 0 < vertex < 1:
            points.append(vertex)
    for x in points:
        if u + v * x > 0 and (quadratic * x + linear) * x + constant < 0:
            return False
    return True
