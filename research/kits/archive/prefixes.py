"""Determine admissible next observations for the archived short prefixes."""
from collections import Counter
from fractions import Fraction
from itertools import combinations
from math import gcd


def demand(condition, why):
    if not condition:
        raise ValueError(why)


def det(rows):
    """Fraction-free elimination with row interchanges."""
    n = len(rows)
    a = [list(row) for row in rows]
    demand(all(len(row) == n for row in a), "square matrix required")
    sign = previous = 1
    for i in range(n):
        k = next((k for k in range(i, n) if a[k][i]), None)
        if k is None:
            return 0
        if k != i:
            a[i], a[k] = a[k], a[i]
            sign *= -1
        pivot = a[i][i]
        for j in range(i + 1, n):
            for l in range(i + 1, n):
                num = pivot * a[j][l] - a[j][i] * a[i][l]
                a[j][l], remainder = divmod(num, previous)
                demand(remainder == 0, "nonintegral elimination")
        previous = pivot
    return sign * previous


def minor(rows, cols):
    return det([[row[j] for j in cols] for row in rows])


def index(rows):
    """Index of the column lattice when the integer rows are independent."""
    return gcd(*(minor(rows, cols)
                 for cols in combinations(range(len(rows[0])), len(rows))))


def windows(values, d):
    return [values[i:i+d] for i in range(len(values) - d + 1)]


def next_value(values, taps):
    return -sum(x * a for x, a in zip(values[-(len(taps)-1):], taps[:-1], strict=True))


def inspect(prefix, taps):
    """Validate a supplied monic minimal law and predict its next value."""
    d = len(taps) - 1
    demand(1 <= d <= len(prefix) < 2*d and taps[-1] == 1, "invalid monic law")
    demand(all(type(v) is int for v in prefix+taps), "integer observations and taps required")
    values = prefix[:d]
    while len(values) < 2*d:
        values.append(next_value(values, taps))
    demand(values[:len(prefix)] == prefix, "law fails the prefix")
    demand(det(windows(values[:-1], d)), "law has a shorter recurrence")
    return values[len(prefix)]


def classify(prefix, taps):
    """Return one value, integer spacing and the exceptional rational (if any)."""
    d = len(taps) - 1
    k = len(prefix) - d
    demand(0 <= k < d, "expected d through 2d-1 terms")
    y = inspect(prefix, taps)
    rows = windows(prefix, d)
    step, rest = divmod(index(rows), index(rows[:-1]) if k else 1)
    demand(rest == 0 and step > 0, "invalid index ratio")
    # Appending y gives one extra row unless d rows are already fixed.
    if len(rows) == d:
        return y, step, None
    trial = rows + [rows[-1][1:] + [0]]
    forbidden = None
    for cols in combinations(range(d), len(trial)):
        trial[-1][-1] = 0
        b = minor(trial, cols)
        trial[-1][-1] = 1
        a = minor(trial, cols) - b
        if not a:
            if b:
                return y, step, None
        else:
            root = Fraction(-b, a)
            if forbidden is not None and root != forbidden:
                return y, step, None
            forbidden = root
    demand(forbidden is not None and forbidden != y, "missing rank certificate")
    return y, step, forbidden


def solve(rows, rhs):
    """Integer particular solution by Euclidean column operations, or None."""
    n = len(rows[0])
    # Stack an identity block under the system to track the parameter change.
    a = [list(row) for row in rows] + [[int(i == j) for j in range(n)] for i in range(n)]
    for i in range(len(rows)):
        for j in range(i+1, n):
            while a[i][j]:
                q = a[i][i] // a[i][j]
                for row in a:
                    row[i], row[j] = row[j], row[i] - q*row[j]
        demand(a[i][i], "dependent equations")
    z = []
    for i, b in enumerate(rhs):
        value, rem = divmod(b - sum(x*y for x, y in zip(a[i], z)), a[i][i])
        if rem:
            return None
        z.append(value)
    return [sum(x*y for x, y in zip(row, z)) for row in a[len(rows):]]


def complete(prefix, d, target):
    """Construct an integer law with the prescribed next term, or reject it."""
    demand(type(d) is int and 1 <= d <= len(prefix) < 2*d, "invalid dimensions")
    demand(type(target) is int and all(type(v) is int for v in prefix), "integer inputs required")
    values = prefix[:]
    while True:
        rows = windows(values, d)
        right = values[d:] + [target]
        taps = solve(rows, right)
        if taps is None:
            return None
        if len(rows) == d:
            return [-c for c in taps] + [1]
        values.append(target)
        rows = windows(values, d)
        if not index(rows):
            return None
        # The current coefficients give a legal continuation. If the next row
        # loses independence, move by a whole lattice spacing to avoid it.
        target = sum(x*y for x, y in zip(rows[-1], taps, strict=True))
        if len(rows) < d and not index(windows(values+[target], d)):
            target += index(rows)//index(rows[:-1])


def replay(cases):
    expected = {(i, kind) for i in range(125) for kind in ("same_law", "changed_weight")}
    demand(len(cases) == 250 and {(c["group"], c["case"]) for c in cases} == expected,
           "short-prefix panel changed")
    stats = Counter()
    for c in cases:
        d, prefix = c["degree"], c["prefix"]
        demand(d in range(4, 8) and len(prefix) == d+3 and c["full_rank"] == 3
               and c["free_coefficients"] == d-3, "wrong panel dimensions")
        demand(all(len(c[k]) == d+1 for k in ("actual", "alternative")), "law dimensions")
        y, step, bad = classify(prefix, c["actual"])
        z = inspect(prefix, c["alternative"])
        demand(y == c["actual_next"] and z == c["alternative_next"] and y != z,
               "different forecasts required")
        demand((z-y) % step == 0 and z != bad, "invalid alternative")
        for y2 in (y-step, y+step):
            law = complete(prefix, d, y2)
            demand(law is not None and inspect(prefix, law) == y2, "construction failed")
        if step > 1:
            demand(complete(prefix, d, y+1) is None, "off-progression point accepted")
        stats["proper lattice"] += int(step > 1)
        stats["rational exclusion"] += int(bad is not None)
        stats["lattice exclusion"] += int(bad is not None and (bad-y) % step == 0)
        stats["unit gap"] += int(abs(z-y) == step)
    # A true exception is needed. With prefix [1,0] and d=2, any nonzero
    # integer next value gives rank two, while zero forces a zero tail.
    demand(classify([1, 0], [-1, 0, 1]) == (1, 1, 0), "exception control")
    demand(classify([1, 0, 1, 0], [0, 0, 0, 1]) == (0, 1, 1), "rank loss")
    demand(complete([1, 0, 1, 0], 3, 1) is None, "excluded term accepted")
    demand(stats == {"proper lattice": 82, "rational exclusion": 60,
                     "lattice exclusion": 0, "unit gap": 38}, "unexpected progression counts")
    print("Short prefixes: 250 pairs,", dict(stats))
