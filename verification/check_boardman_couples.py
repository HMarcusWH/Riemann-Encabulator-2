"""Independent exact-couple replay on the symbolic families in BOARDMAN-COUPLES.

The verification uses integer extrema at the real vertex's neighbours, the
preimage/kernel definitions of cycles and boundaries, and support predicates
for the tail products. No Rust constructors or reports are trusted here.
"""
from math import isqrt


def _check(test):
    if not test:
        raise ValueError("invalid unrolled exact couple")


def _fields(x, required, extra=""):
    _check(isinstance(x, dict))
    keys = set(required.split())
    _check(keys <= x.keys() <= keys.union(extra.split()))


def _integer(x, lo, hi):
    _check(type(x) is int and lo <= x <= hi)
    return x


def _poly(v, singleton=False):
    _check(type(v) is list and len(v) == 3)
    p = [_integer(i, -10000, 10000) for i in v]
    _check(not singleton or p[1:] == [0, 0])
    return p


def _at(p, n):
    return sum(c * n**i for i, c in enumerate(p))


def _bounds(p):
    """Integer lower and upper bounds, None on the unbounded side."""
    a, b, c = p
    if not c:
        return (None if b < 0 else a, None if b > 0 else a)
    k = max(0, -b // (2 * c))
    values = [_at(p, x) for x in [0, k, k + 1]]
    return (min(values), None) if c > 0 else (None, max(values))


def _constant(p):
    return p[1:] == [0, 0]


def _bar(b, reverse):
    if isinstance(b, dict) and "model" in b:
        _fields(b, "model completion")
        _check(b["model"] == "boardman_fold" and b["completion"] in ("product", "sum"))
        return [0, 0, 0], [0, -1, 0], [0, 1, 0], b["completion"]
    _fields(b, "module domain degree left right", "maps")
    mod = b["module"]
    if isinstance(mod, dict) and "prime" in mod:
        _fields(mod, "prime")
        p = _integer(mod["prime"], 2, 65521)
        _check(all(p % j for j in range(2, 1 + isqrt(p))))
    elif isinstance(mod, dict):
        _fields(mod, "cyclic")
        _integer(mod["cyclic"], 2, 1000000)
    else:
        _check(mod in ("Q", "Z"))
    if "maps" in b:
        _check(all(abs(x) == 1 for x in _poly(b["maps"])))
    _check(b["domain"] in ("N", "one"))
    d, l, r = [_poly(b[k], b["domain"] == "one") if b[k] is not None else None
               for k in ("degree", "left", "right")]
    _check(d is not None)
    if reverse:
        d = [-x for x in d]
    return d, l, r, None


def _probe(ordinary, item, bar):
    n = _integer(item["n"], 0, 0 if ordinary.get("domain") == "one" else 10**6)
    s = _integer(item["s"], -(10**17), 10**17)
    depth = _integer(item["depth"], 0, 10**17)
    page = _integer(item["page"], 1, 10**17)
    degree, left, right, _ = bar
    lower = _at(left, n) if left is not None else None
    upper = _at(right, n) if right is not None else None
    degree = _at(degree, n)

    def supports(j):
        return (lower is None or j >= lower) and (upper is None or j <= upper)

    # At fold columns, coordinates of the kernel are differences of
    # successive generators. Its image under k lifts through the folded
    # arrows precisely while the lower index is still available.
    a = supports(s)
    k = supports(s + 1) and not a
    j = a and not supports(s + 1)
    z = j or (k and supports(s + page))
    boundary = j and not supports(s - page + 1)
    arrow = 0
    i_sign, j_sign, k_sign = ordinary.get("maps", [1, 1, 1])
    lift = pow(i_sign, page - 1) * j_sign
    if k and z and not supports(s + page + 1):
        arrow = k_sign * lift
    folded = "model" in ordinary
    i_r = []
    if supports(s + 1) and supports(s + page):
        if a:
            i_r = [[n, i_sign]]
        elif folded:
            i_r = [[n + 1, 1]]
    j_r = lift if a and upper == s + page - 1 else 0
    k_r = []
    if k and z:
        k_r = [[n, 1], [n + 1, -1]] if folded else [[n, k_sign]]
    page_after = (k and supports(s + page + 1)) or (j and supports(s - page))
    zinf = j or (k and upper is None)
    binf = j and lower is not None
    im = a and supports(s + depth)
    return {
        "A": a, "D_r": a and supports(s + page - 1),
        "i_r": i_r, "j_r": j_r, "k_r": k_r, "E_next": page_after,
        "E1": degree if j else (degree - 1 if k else None),
        "Z_r": z, "B_r": boundary, "E_r": z and not boundary,
        "d_r": arrow, "Z_infty": zinf, "B_infty": binf,
        "E_infty": zinf and not binf, "K_depth": a and not supports(s - depth),
        "K_infty": a and lower is not None, "Im_depth": im,
        "T": im and lower is not None,
    }


def _cross(d, source, dest):
    unit = [1, 0, 0]
    if source is None or dest is None:
        return [unit, unit]
    floor, _ = _bounds(source)
    if floor is not None:
        return [[max(1, 1 - floor), 0, 0], unit]
    _, ceiling = _bounds(dest)
    if ceiling is not None:
        return [unit, [max(1, 1 + ceiling), 0, 0]]
    if _constant(d):
        return None

    # Recover the polynomial bound by interpolation at 0,1,2. Its input
    # is the absolute total degree of a possible differential source.
    def bound(m):
        cap = abs(d[0]) + abs(d[1]) + 2 + m
        return 2 + abs(1 + source[0]) + abs(source[1]) * cap + abs(source[2]) * cap**2

    q = (bound(2) - 2*bound(1) + bound(0)) // 2
    return [[bound(0), bound(1) - bound(0) - q, q], unit]


def _classify(d, l, r, fold):
    source = None if l is None else [l[0] - 1, *l[1:]]
    ends = [p for p in (source, r) if p is not None]
    span = None
    low = high = None
    if len(ends) == 2:
        span = [b - a for a, b in zip(source, r, strict=True)]
        low, high = _bounds(span)
        _check(low is not None and low > 0)
        cycles = {"through": span, "boundary_after": span}
    else:
        cycles = {"permanent": "k" if source is not None else "j" if r is not None else "none"}
    # A reduced product can only occur in one fixed degree, and only
    # with a cofinal set of distinct finite right endpoints.
    tail = _constant(d) and r is not None and _bounds(r)[1] is None
    visible = l is None or _bounds(l)[1] is not None
    moving_lower = l is not None and _bounds(l)[0] is None
    ml = not (tail and visible)
    cycle_tails = tail and l is not None and _constant(l)
    inner = not ml and l is not None
    survives = inner and moving_lower
    outer = "zero"
    if inner:
        outer = "cofinal_isomorphisms" if survives else "killed_at_lower_endpoint"
    colim = "sum" if l is None else "zero"
    if fold:
        colim = "Z" if fold == "sum" else "product_mod_finite_zero_sum"
    lim = "zero"
    if r is None:
        lim = "product" if _constant(d) and not visible else "sum"
    return {
        "degree": d, "source": source, "destination": r, "cycles": cycles,
        "exactness": "sum_adjacent_fibres" if fold else "signed_split",
        "min_delay": low, "max_delay": high, "limit": lim, "colimit": colim, "ML": ml,
        "derived_limit": "zero" if ml or fold == "product" else "product_mod_sum",
        "RE": "product_mod_sum" if cycle_tails else "zero",
        "inner_lim1": "product_mod_sum" if inner else "zero", "outer_map": outer,
        "W": "product_mod_sum" if survives else "zero",
        "crossing_bounds": _cross(d, source, r),
    }


def _filtration(exhaustive, separated, onto, identified):
    return dict(exhaustive=exhaustive, hausdorff=separated, complete=separated and onto,
                completion_surjective=onto, graded_iso=identified,
                strong=exhaustive and separated and onto and identified)


def certify(data):
    _fields(data, "grading bars", "probes")
    _check(data["grading"] in ("cohomological", "homological"))
    probes = data.get("probes", [])
    _check(type(data["bars"]) is list and len(data["bars"]) <= 32)
    _check(type(probes) is list and len(probes) <= 96)
    reverse = data["grading"] == "homological"
    bars, rows, grids = {}, [], []
    for i, b in enumerate(data["bars"]):
        if isinstance(b, dict) and b.get("model") == "recurrence_grid":
            grids.append(_grid(b, reverse))
            rows.append(grids[-1])
        else:
            bars[i] = _bar(b, reverse)
            rows.append(_classify(*bars[i]))
    checks = []
    for p in probes:
        _check(type(p) is dict)
        i = _integer(p.get("bar"), 0, len(rows) - 1)
        if i in bars:
            _fields(p, "bar n s page depth")
            checks.append(_probe(data["bars"][i], p, bars[i]))
        else:
            checks.append(_grid_probe(data["bars"][i], p, rows[i]))
    ends = [_bounds(p) for row in rows if "source" in row
            for p in (row["source"], row["destination"]) if p is not None]
    grid_empty = all(r["min_delay"] is None for r in grids)
    grid_finite = all(not (r["unbounded_u"] or r["unbounded_v"]) for r in grids)
    bars = bars.values()
    unbounded = [row for row in rows if row["min_delay"] and row["max_delay"] is None]
    stable = None if unbounded else 1 + max((row["max_delay"] or 0 for row in rows), default=0)
    bounds = None
    if all(row["crossing_bounds"] for row in rows):
        bounds = [[max([1 if i == 0 else 0] + [r["crossing_bounds"][side][i] for r in rows])
                   for i in range(3)] for side in range(2)]
    line = any(l is None and r is None for d, l, r, f in bars)
    left = any(l is None and r is not None for d, l, r, f in bars)
    right = any(r is None and l is not None for d, l, r, f in bars)
    hausdorff = not line and not any(f for d, l, r, f in bars)
    onto = not any(l is None and r is not None and _constant(d) and
                   _bounds(r)[1] is None for d, l, r, f in bars)

    def vanishes(k):
        return all(r[k] == "zero" for r in rows)

    _check((bounds is not None) == vanishes("W"))
    return {
        "exact": True,
        "entering": grid_empty and all(a is not None and a >= 0 for a, b in ends),
        "exiting": grid_empty and all(b is not None and b <= 0 for a, b in ends),
        "bounded": grid_finite and all(a is not None and b is not None for a, b in ends),
        "uniform_stable_from": stable,
        "bidegree_stable": grid_finite and not any(_constant(row["degree"]) and
            (_constant(row["source"]) or _constant(row["destination"])) for row in unbounded),
        "limit_zero": vanishes("limit"), "colimit_zero": vanishes("colimit"),
        "derived_limit_zero": vanishes("derived_limit"), "ML": all(r["ML"] for r in rows),
        "RE_zero": vanishes("RE"), "W_zero": vanishes("W"),
        "crossing": bounds is not None, "crossing_bounds": bounds,
        "E_infty_zero": not left and not right,
        "filtration": {"colimit": _filtration(True, hausdorff, onto, not right),
                       "limit": _filtration(not line, True, True, not left)},
        "rows": rows, "probes": checks,
    }



def _grid(b, reverse):
    _fields(b, "model prime degree u v seed")
    prime = _integer(b["prime"], 2, 65521)
    _check(all(prime % j for j in range(2, 1 + isqrt(prime))))
    degree = _integer(b["degree"], -10000, 10000) * (-1 if reverse else 1)

    def vector(v):
        _check(type(v) is list and 1 <= len(v) <= 8)
        return [_integer(x, 0, prime - 1) for x in v]

    u, v = vector(b["u"]), vector(b["v"])
    d, e = len(u), len(v)
    _check(type(b["seed"]) is list and len(b["seed"]) == d)
    rows = [vector(line) for line in b["seed"]]
    _check(all(len(line) == e for line in rows))
    delays = [i+j+2 for i, line in enumerate(rows) for j, x in enumerate(line) if x]
    # Advance directly along each axis instead of reducing powers in a
    # polynomial quotient. A column is infinite iff its shifted state lives.
    for i in range(d):
        rows.append([sum(k*r[j] for k, r in zip(u, rows[i:])) % prime for j in range(e)])
    for row in rows:
        for j in range(e):
            row.append(sum(k*x for k, x in zip(v, row[j:])) % prime)
    tail = [row[e:] for row in rows[d:]]
    zero = not any(map(any, tail))
    long_u = any(any(row[:e]) for row in rows[d:])
    long_v = any(any(row[e:]) for row in rows[:d])
    return dict(
        exactness="recurrence_grid", source_degree=degree,
        shifted_seed=tail, unbounded_u=long_u, unbounded_v=long_v,
        min_delay=min(delays, default=None),
        max_delay=None if long_u or long_v else max(delays, default=None),
        limit="zero", colimit="zero", ML=not long_v,
        derived_limit="tail_cokernel" if long_v else "zero",
        RE="persistent_vertical" if long_v else "zero",
        inner_lim1="tail_cokernel" if long_v else "zero",
        outer_map=("surviving_diagonal" if not zero else
                   "killed_below_stripes" if long_v else "zero"),
        W="zero" if zero else "nonzero",
        nested_crossing_cap=max(d, e) if zero else None,
        crossing_bounds=[[d+1, 0, 0], [e+1, 0, 0]] if zero else None,
    )


def _grid_probe(b, item, row):
    _fields(item, "bar u v s page depth")
    u = _integer(item["u"], 1, 10**6)
    v = _integer(item["v"], 1, 10**6)
    prime = b["prime"]

    def transform(c, n):
        size = len(c)
        mat = [[int(i + 1 == j) for j in range(size)] for i in range(size-1)] + [c]
        vec = [1] + [0]*(size-1)

        def product(xs, ys):
            cols = list(zip(*ys))
            return [[sum(a*b for a, b in zip(x, y)) % prime for y in cols] for x in xs]

        n -= 1
        while n:
            if n & 1:
                vec = product([vec], mat)[0]
            n //= 2
            if n:
                mat = product(mat, mat)
        return vec

    left = transform(b["u"], u)
    right = transform(b["v"], v)
    c = sum(x*y*b["seed"][i][j] for i, x in enumerate(left)
            for j, y in enumerate(right)) % prime
    spec = ([row["source_degree"] + 1, 0, 0], [1-u, 0, 0], [v, 0, 0], None)
    leaf = _probe({"maps": [1, 1, c]}, dict(item, n=0), spec)
    return dict(coordinate=c, summand=leaf if c else None)
