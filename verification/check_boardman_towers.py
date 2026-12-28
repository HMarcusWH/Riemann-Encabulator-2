"""Independent exact replay for the bounded syntax of infinite towers.

The only tail assertions are consequences of the family constructors. No
observed prefix supplies a completion. Prefix and cycle arrays use map order.
"""

import json
import math
from fractions import Fraction


def require(ok):
    if not ok:
        raise ValueError("invalid or unsupported tower")


def keys(v, *names):
    require(type(v) is dict and v.keys() == set(names))


def natural(x, limit):
    require(type(x) is int and 0 <= x <= limit)
    return x


def block(v):
    require(type(v) is list and len(v) <= 32)
    require(all(type(x) is int and abs(x) <= 1_000_000 for x in v))
    return v


def factors(m):
    p = 2
    while p * p <= m:
        if m % p:
            p += 1
            continue
        e = 0
        while m % p == 0:
            e += 1
            m //= p
        yield p, e
    if m > 1:
        yield m, 1


def ring_mod(ring):
    require(type(ring) is str)
    if ring in ("Z", "Q"):
        return None
    require(ring[:2] in ("F:", "Z/") and 3 <= len(ring) <= 7)
    m = int(ring[2:])
    require(2 <= m <= 65521 and str(m) == ring[2:])
    if ring.startswith("F:"):
        require(list(factors(m)) == [(m, 1)])
    return m


def scalar_image(c, m):
    # Determine each nilpotence index from valuations rather than iterating
    # images of cyclic groups. The unit factors survive in their entirety.
    g = 1
    h = 0
    for p, e in factors(m):
        if c % p:
            continue
        g *= p**e
        v = 1
        while v < e and c % p ** (v + 1) == 0:
            v += 1
        h = max(h, (e + v - 1) // v)
    return h, g


def scalar(ring, f, inv):
    keys(f, "kind", "prefix", "cycle")
    start = len(block(f["prefix"]))
    cycle = block(f["cycle"])
    require(cycle)
    m = ring_mod(ring)
    c = math.prod(cycle)
    info = {"cofinal": {"start": start, "stride": len(cycle)}, "period_product": str(c)}
    if not c:
        info.update(stable_after_periods=1, object="zero")
        return True, True, "zero_composite", info
    if m:
        h, g = scalar_image(c, m)
        info.update(stable_after_periods=h, stable_generator=g % m, stable_order=m // g)
        return g == m, True, "finite_stable_image", info
    if ring == "Q" or abs(c) == 1:
        info.update(stable_after_periods=0, object="coefficient_module")
        return False, True, "cofinal_isomorphism", info
    if not inv:
        info.update(object="integer_localization", invert=str(abs(c)))
        return False, False, "integral_localization", info
    # On a double period use targets 1 followed by zeros. The product-
    # difference equation forces (c^2-1)*x+1 to be infinitely divisible.
    base = math.prod(cycle + cycle)
    require(base >= 4)
    info.update(
        rhs={"first": start, "stride": 2 * len(cycle), "value": 1, "else": 0},
        divisibility_base=str(base),
        offset_coefficient=str(base - 1),
        object="zero",
    )
    return True, False, "integral_divisibility", info


def recurrence(ring, f, inv):
    keys(f, "kind", "seed", "multiplier")
    a, b = block([f["seed"], f["multiplier"]])
    c = a * b
    info = {"initial": a, "ratio": b, "start": 1}
    m = ring_mod(ring)
    if not c:
        info.update(stable_after=1)
        return True, True, "recurrence_zero", info
    if m:
        h, g = scalar_image(c, m)
        info.update(stable_after=h, stable_generator=g % m, stable_order=m // g)
        return m == g, True, "recurrence_finite_image", info
    if ring == "Q" or abs(c) == 1:
        info.update(stable_after=0)
        return False, True, "recurrence_units", info
    if not inv:
        info.update(invert=str(abs(c)))
        return False, False, "recurrence_localization", info
    require(abs(a * b) * abs(a * b * b) >= 4)
    info.update(
        paired_index={"start": 1, "step": 2},
        minimum_index=4,
        rhs="one_at_odd_indices_zero_elsewhere",
    )
    return True, False, "recurrence_integral_obstruction", info


def identity(n):
    return [[int(i == j) for j in range(n)] for i in range(n)]


def apply(a, x):
    return [sum(s * t for s, t in zip(row, x, strict=True)) for row in a]


def product(a, b):
    return list(
        map(list, zip(*(apply(a, v) for v in zip(*b, strict=True)), strict=True))
    )


def independent_columns(a, p=None):
    # Incrementally reduce target vectors against normalized earlier columns.
    basis = {}
    selected = []
    for j, col in enumerate(zip(*a, strict=True)):
        v = [x % p if p else Fraction(x) for x in col]
        for i, b in basis.items():
            w = [x - v[i] * y for x, y in zip(v, b, strict=True)]
            v = [x % p for x in w] if p else w
        if not any(v):
            continue
        k = next(i for i, x in enumerate(v) if x)
        if p:
            basis[k] = [x * pow(v[k], -1, p) % p for x in v]
        else:
            basis[k] = [x / v[k] for x in v]
        selected.append(j)
    return selected


def profile(t, p=None):
    d = len(t)
    a = identity(d)
    ranks = [d]
    old = list(range(d))
    for h in range(d + 1):
        a = product(t, a)
        new = independent_columns(a, p)
        r = len(new)
        ranks.append(r)
        if ranks[-1] == ranks[-2]:
            return r, {
                "ranks": ranks,
                "stable_power": h,
                "image_columns": old,
                "kernel_dimension": d - r,
                "cokernel_dimension": d - r,
            }
        old = new
    raise ValueError("inconsistent image ranks")


def lattice_index(t, rank):
    # Newton identities for the nonzero part of the characteristic polynomial.
    a = identity(len(t))
    elementary = [1]
    traces = [0]
    for k in range(1, rank + 1):
        a = product(a, t)
        traces.append(sum(row[i] for i, row in enumerate(a)))
        num = sum(
            (-1) ** (j - 1) * elementary[k - j] * traces[j] for j in range(1, k + 1)
        )
        require(num % k == 0)
        elementary.append(num // k)
    return abs(elementary[-1])


def eigen(t, x):
    a = [row.copy() for row in t]
    for i, r in enumerate(a):
        r[i] -= x
    return len(independent_columns(a)) < len(a)


def matrix(ring, f, inv):
    keys(f, "kind", "prefix", "cycle")
    pfx, cycle = f["prefix"], f["cycle"]
    require(
        type(pfx) is list
        and len(pfx) <= 8
        and type(cycle) is list
        and 1 <= len(cycle) <= 8
    )
    d = len(cycle[0])
    require(1 <= d <= 5)
    for a in pfx + cycle:
        require(type(a) is list and len(a) == d)
        for row in a:
            require(type(row) is list and len(row) == d)
            require(all(type(x) is int and abs(x) <= 10000 for x in row))
    m = ring_mod(ring)
    # Construct one period by propagating the individual basis vectors.
    columns = identity(d)
    for a in reversed(cycle) if inv else cycle:
        columns = [apply(a, v) for v in columns]
    t = [[x % m if m else x for x in row] for row in zip(*columns, strict=True)]
    info = {
        "cofinal": {"start": len(pfx), "stride": len(cycle)},
        "period_matrix": [list(map(str, row)) for row in t],
    }
    if ring.startswith("Z/"):
        parts = []
        order = 1
        bound = 0
        for p, e in factors(m):
            rank, rec = profile(t, p)
            parts.append({"prime": p, "exponent": e, "rank": rank, "reduction": rec})
            bound = max(e * d, bound)
            order *= p ** (rank * e)
        info.update(primary=parts, stable_order=str(order), stable_after_periods=bound)
        return order == 1, True, "primary_stable_image", info
    r, info["image"] = profile(t, m)
    if ring != "Z":
        info.update(dimension=r)
        return r == 0, True, "field_stable_image", info
    idx = lattice_index(t, r)
    require(idx > 0)
    info.update(lattice_index=str(idx))
    if idx == 1:
        info.update(free_rank=r)
        return r == 0, True, "integral_stable_image", info
    if not inv:
        info.update(object="ascending_union_of_inverse_images_of_stable_lattice")
        return False, False, "integral_direct_union", info
    info.update(obstruction="strict_nested_cosets_in_countable_image")
    if eigen(t, 1) or eigen(t, -1):
        info.update(kernel_test="unit_line")
        zero = False
    elif r == 3 and (eigen(t, idx) or eigen(t, -idx)):
        info.update(kernel_test="unit_plane")
        zero = False
    elif r <= 3:
        info.update(kernel_test="no_unit_factor")
        zero = True
    else:
        info.update(kernel_test="higher_factor_unresolved")
        zero = None
    return zero, False, "integral_nonsurjective", info


def sections(f, ring, inv):
    keys(f, "kind", "cycle")
    cycle = f["cycle"]
    require(inv and ring in ("Q", "Z") and type(cycle) is list and 1 <= len(cycle) <= 8)
    d = len(cycle[0][0])
    require(1 <= d <= 3)
    for pair in cycle:
        require(type(pair) is list and len(pair) == 2)
        for block_matrix in pair:
            require(type(block_matrix) is list and len(block_matrix) == d)
            for row in block_matrix:
                require(type(row) is list and len(row) == d)
                require(all(type(x) is int and abs(x) <= 10000 for x in row))
    out = []
    for i, (a, b) in enumerate(cycle):
        aug = [list(map(Fraction, x + y)) for x, y in zip(a, identity(d), strict=True)]
        den = Fraction(1)
        for j in range(d):
            pivot = next((k for k in range(j, d) if aug[k][j]), None)
            require(pivot is not None)
            aug[j], aug[pivot] = aug[pivot], aug[j]
            den *= abs(aug[j][j])
            aug[j] = [x / aug[j][j] for x in aug[j]]
            for k in range(d):
                if k != j:
                    aug[k] = [
                        x - aug[k][j] * y for x, y in zip(aug[k], aug[j], strict=True)
                    ]
        require(den.denominator == 1 and (ring == "Q" or den == 1))
        num = [[str(x * den) for x in row[d:]] for row in aug]
        c, e = cycle[(i + 1) % len(cycle)]
        first = [x + y for x, y in zip(a, b, strict=True)]
        second = [x + y + [0] * d for x, y in zip(c, e, strict=True)] + [
            [0] * d + x + y for x, y in zip(c, e, strict=True)
        ]
        dense = product(first, second)
        bands = [
            [list(map(str, r[j : j + d])) for r in dense] for j in range(0, 3 * d, d)
        ]
        for col in identity(6 * d):
            z, source, next_source = col[: 3 * d], col[3 * d : 4 * d], col[4 * d :]
            mid = [s + t for s, t in zip(next_source, apply(second, z), strict=True)]
            x = [
                u + v + w
                for u, v, w in zip(
                    source, apply(first, next_source), apply(dense, z), strict=True
                )
            ]
            require(
                all(
                    t - y == s
                    for t, y, s in zip(x, apply(first, mid), source, strict=True)
                )
            )
            require(
                all(
                    t - y == s
                    for t, y, s in zip(mid, apply(second, z), next_source, strict=True)
                )
            )
        out.append(
            {
                "section_numerator": num,
                "section_denominator": str(den),
                "compressed": bands,
                "lift_basis_columns": 6 * d,
                "residual_rows": 0,
            }
        )
    return (
        False,
        True,
        "periodic_block_section",
        {
            "period": out,
            "block_dimension": d,
            "blocks": "n+1",
            "quantifier": "all_product_targets",
            "initial": "zero",
            "recurrence": "section_n(x_n-y_n)",
            "last_block": "zero",
            "stabilization": "n",
        },
    )


def analyze(direction, ring, f):
    inv = direction == "inverse"
    require(type(f) is dict and type(f["kind"]) is str)
    kind = f["kind"]
    if kind == "simultaneous":
        return sections(f, ring, inv)
    if kind == "diagram":
        return diagram(ring, f)
    if kind == "unknown":
        keys(f, "kind", "prefix")
        return (
            None,
            None,
            "unknown_tail",
            {"observed_steps": len(block(f["prefix"])), "missing": ["universal_tail"]},
        )
    if kind == "finite":
        keys(f, "kind", "maps")
        return False, True, "finite_endpoint", {"last": len(block(f["maps"]))}
    if kind == "eventual_zero":
        keys(f, "kind", "prefix")
        return (
            True,
            True,
            "eventually_zero",
            {"first_zero_object": len(block(f["prefix"])) + 1},
        )
    if kind == "periodic":
        return scalar(ring, f, inv)
    if kind == "matrix":
        return matrix(ring, f, inv)
    if kind == "recurrence":
        return recurrence(ring, f, inv)
    if kind == "diagonal":
        keys(f, "kind", "factors")
        require(
            ring == "Z" and type(f["factors"]) is list and 1 <= len(f["factors"]) <= 16
        )
        parts = []
        for row in f["factors"]:
            keys(row, "modulus", "prefix", "cycle")
            mod = natural(row["modulus"], 65521)
            parts.append(
                certify(
                    {
                        "direction": direction,
                        "ring": "Z/" + str(mod) if mod else "Z",
                        "family": {
                            "kind": "periodic",
                            "prefix": row["prefix"],
                            "cycle": row["cycle"],
                        },
                    }
                )
            )
        return (
            all(a["limit_zero" if inv else "colimit_zero"] for a in parts),
            all(a["ml"] for a in parts),
            "finite_direct_sum",
            {"summands": parts},
        )
    if kind == "projection":
        keys(f, "kind")
        method = "split_projection" if inv else "split_inclusion"
        return (
            False,
            True,
            method,
            {
                "dimension": "n",
                "map": "drop_last" if inv else "append_zero",
                "object": "countable_product" if inv else "countable_direct_sum",
            },
        )
    if kind == "affine_zero":
        keys(f, "kind", "slope", "intercept")
        a = natural(f["slope"], 1_000_000)
        b = natural(f["intercept"], 1_000_000)
        return (
            True,
            True,
            "degreewise_zero",
            {
                "degree_domain": "integers",
                "zero_from": {"abs_degree_coefficient": a, "constant": b},
                "stabilization": "max(n,zero_from(degree))",
                "uniform_in_degree": a == 0,
            },
        )
    keys(f, "kind")
    require(kind == "sparse_zero")
    return (
        True,
        True,
        "power_of_two_cuts",
        {
            "zero_edge": "n+1_is_power_of_two",
            "stabilization": "least_power_of_two_ge_n_plus_one",
            "uniform_delay": False,
        },
    )


def certify(data):
    """Classify a finite presentation without importing any producer."""
    try:
        require(
            len(json.dumps(data, separators=(",", ":"), ensure_ascii=False).encode())
            <= 65536
        )
        keys(data, "direction", "ring", "family")
        ring, direction = data["ring"], data["direction"]
        require(direction in ("inverse", "direct"))
        ring_mod(ring)
        zero, ml, method, proof = analyze(direction, ring, data["family"])
        inv = direction == "inverse"
        if method == "unknown_tail":
            construction = "no_tail_rule"
        elif method == "finite_endpoint":
            construction = (
                "last_object_and_backward_composites"
                if inv
                else "last_object_and_forward_composites"
            )
        else:
            construction = (
                "kernel_and_cokernel_of_product_difference"
                if inv
                else "direct_sum_mod_transition_relations"
            )
        proof["construction"] = construction
        if inv and ml is not None:
            if not ml:
                proof["lim1_argument"] = (
                    "unsolvable_product_difference"
                    if method == "integral_divisibility"
                    else "explicit_factor_or_nested_cosets_in_countable_lattice"
                )
            elif method == "finite_endpoint":
                proof["lim1_argument"] = "finite_backward_substitution"
            elif method in ("split_projection", "periodic_block_section"):
                proof["lim1_argument"] = "recursive_coordinate_section"
            else:
                proof["lim1_argument"] = "stable_images_and_pro_zero_quotient"
        return {
            "direction": direction,
            "ring": ring,
            "method": method,
            "limit_zero": zero if inv else None,
            "colimit_zero": None if inv else zero,
            "lim1_zero": ml if inv else None,
            "ml": ml if inv else None,
            "proof": proof,
        }
    except (TypeError, KeyError, IndexError, ArithmeticError, RecursionError) as exc:
        raise ValueError("invalid tower") from exc


def smith_diagonal(a):
    """Integer row and column operations independent of determinantal divisors."""
    b = [r[:] for r in a]
    diagonal = []
    while b and b[0]:
        nz = [(abs(v), i, j) for i, r in enumerate(b) for j, v in enumerate(r) if v]
        if not nz:
            break
        _, i, j = min(nz)
        b[0], b[i] = b[i], b[0]
        for r in b:
            r[0], r[j] = r[j], r[0]
        if b[0][0] < 0:
            b[0] = [-x for x in b[0]]
        d = b[0][0]
        for r in b[1:]:
            q = r[0] // d
            for j, c in enumerate(b[0]):
                r[j] -= q * c
        if any(r[0] for r in b[1:]):
            continue
        for j in range(1, len(b[0])):
            q = b[0][j] // d
            for r in b:
                r[j] -= q * r[0]
        if any(b[0][1:]):
            continue
        rest = next((r for r in b if any(v % d for v in r)), None)
        if rest:
            b[0] = [x + y for x, y in zip(b[0], rest, strict=True)]
            continue
        diagonal.append(d)
        b = [r[1:] for r in b[1:]]
    return diagonal


def diagram(ring, f):
    keys(f, "kind", "operation", "maps")
    op = f["operation"]
    maps = f["maps"]
    arity = {
        "kernel": 1,
        "cokernel": 1,
        "image": 1,
        "coimage": 1,
        "pullback": 2,
        "pushout": 2,
        "intersection": 2,
        "homology": 2,
        "commuting_submodule": 4,
    }
    require(type(maps) is list and len(maps) == arity[op])
    for a in maps:
        require(type(a) is list and 1 <= len(a) <= 3)
        for row in a:
            require(type(row) is list and 1 <= len(row) == len(a[0]) <= 3)
            require(all(type(x) is int and abs(x) <= 10000 for x in row))
    m = ring_mod(ring)
    p = {"transition": "identity", "operation": op}

    def zero(a):
        return not any(x % m if m else x for row in a for x in row)

    def mul(a, b):
        require(len(a[0]) == len(b))
        return product(a, b)

    t = maps[0]
    kind = op
    if op in ("pullback", "intersection"):
        require(len(t) == len(maps[1]))
        t = [r + [-x for x in s] for r, s in zip(t, maps[1], strict=True)]
        if op == "pullback":
            kind = "kernel"
    elif op == "pushout":
        require(len(t[0]) == len(maps[1][0]))
        t = t + [[-x for x in s] for s in maps[1]]
        kind = "cokernel"
    elif op == "homology":
        require(zero(mul(maps[1], t)))
        p["zero_composite"] = True
    elif op == "commuting_submodule":
        a, b = mul(maps[3], t), mul(maps[1], maps[2])
        require(len(a) == len(b) and len(a[0]) == len(b[0]))
        t = [
            [x - y for x, y in zip(r, s, strict=True)]
            for r, s in zip(a, b, strict=True)
        ]
        p["commutes"] = zero(t)
        kind = "kernel"
    ds = smith_diagonal(t)
    inputs = [smith_diagonal(a) for a in maps]
    p.update(
        input_smith=[list(map(str, v)) for v in inputs],
        operator_smith=list(map(str, ds)),
    )
    rows, cols = len(t), len(t[0])
    if m:

        def image(d):
            return math.prod(m // math.gcd(m, x) for x in d)

        order = image(ds)
        if kind == "kernel":
            order = m**cols // order
        elif kind == "cokernel":
            order = m**rows // order
        elif kind == "homology":
            order = m**rows // (order * image(inputs[1]))
        elif kind == "intersection":
            order = math.prod(map(image, inputs)) // order
        p.update(
            order=str(order),
            operator_isomorphism=rows == cols == len(ds)
            and all(math.gcd(x, m) == 1 for x in ds),
        )
        trivial = order == 1
    else:
        rank = len(ds)
        if kind == "kernel":
            rank = cols - rank
        elif kind == "cokernel":
            rank = rows - rank
        elif kind == "homology":
            rank = rows - rank - len(inputs[1])
        elif kind == "intersection":
            rank = sum(map(len, inputs)) - rank
        torsion = [
            str(x)
            for x in ds
            if x > 1 and ring == "Z" and kind in ("cokernel", "homology")
        ]
        p.update(
            rank=rank,
            torsion=torsion,
            operator_isomorphism=rows == cols == len(ds)
            and (ring == "Q" or math.prod(ds) == 1),
        )
        trivial = not rank and not torsion
    if kind == "homology":
        p["exact_at_middle"] = trivial
    return trivial, True, "constant_diagram", p


def replay_corpus():
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    fixtures = json.loads(
        (root / "companions/boardman/data/towers/replay.json").read_bytes()
    )
    passed = fixtures["cases"]
    rejected = fixtures["rejections"]
    require(len(passed) == 98 and len(rejected) == 24)
    for case in passed:
        expected = json.dumps(case["certificate"], sort_keys=True)
        if json.dumps(certify(case["input"]), sort_keys=True) != expected:
            raise ValueError(f"replay mismatch on {case['name']}")
    for data in rejected:
        try:
            certify(data)
        except ValueError:
            continue
        raise ValueError("invalid input accepted by replay")
    print(f"PASS {len(passed)} tower certificates and {len(rejected)} rejected inputs")


if __name__ == "__main__":
    replay_corpus()
