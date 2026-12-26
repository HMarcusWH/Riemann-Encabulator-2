"""Finite maps and character orbits for #52, over exact coefficients."""

from collections import Counter
from fractions import Fraction
from itertools import product, permutations
from math import lcm, prod
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_linear import Matrix, rational, index, require, canonical


def fields(obj, names):
    require(type(obj) is dict and set(obj) == set(names.split()), "unexpected fields")


def matrix(doc):
    require(
        index(doc["rows"]) <= 40000 and index(doc["columns"]) <= 40000 and len(doc["entries"]) <= 40000,
        "finite map limit",
    )
    return Matrix(doc)


def pullback(goal, proof):
    """Expand every signed image, including collisions, then replay on original rows."""
    fields(goal, "labels images dimension relations targets")
    fields(proof, "functional pairing" + (" downstairs factors" if "downstairs" in proof else ""))
    s, t = map(matrix, (goal["relations"], goal["targets"]))
    n = index(goal["dimension"], 40001)
    labels = goal["labels"]
    require(
        all(type(k) is str for k in labels)
        and len(set(labels)) == len(labels) == s.rows == t.rows == len(goal["images"]),
        "label coverage",
    )
    require(len(proof["functional"]) == n, "functional dimension")
    f = list(map(rational, proof["functional"]))
    images = []
    for label, (key, terms) in zip(labels, goal["images"], strict=True):
        require(key == label, "label order")
        col = Counter()
        for i, v in terms:
            col[index(i, n)] += rational(v)
        images.append(col)
    y = [sum((f[i] * q for i, q in c.items()), Fraction()) for c in images]
    if "downstairs" in proof:
        d, h = map(matrix, (proof["downstairs"], proof["factors"]))
        require(
            d.rows == n and d.columns == h.rows and h.columns == s.columns and not any(d.apply_left(f)),
            "downstairs functional",
        )
        result = Counter()
        work = 0
        for k, j, c in s.entries:
            work += len(images[k])
            require(work <= 2000000, "pullback work limit")
            for i, a in images[k].items():
                result[i, j] += a * c
        for i, k, a in d.entries:
            work += len(h.by_row[k])
            require(work <= 2000000, "factor work limit")
            for j, c in h.by_row[k]:
                result[i, j] -= a * c
        require(not any(result.values()), "P S differs from D H")
    require(not any(s.apply_left(y)), "functional hits an allowed column")
    values = t.apply_left(y)
    require(values == list(map(rational, proof["pairing"])), "target pairing")
    return dict(
        pullback=list(map(str, y)),
        pairing=list(map(str, values)),
        obstructed=[i for i, v in enumerate(values) if v],
    )


def symmetry(goal, proof):
    """Intertwine signed involutions, verify projector and lift membership if requested."""
    fields(goal, "relations targets rows columns parity")
    s, t = map(matrix, (goal["relations"], goal["targets"]))
    require(t.rows == s.rows and s.rows <= 256 and s.columns <= 256, "involution size")
    sign = goal["parity"]
    require(type(sign) is int and sign in (-1, 1), "parity")

    def action(action, n):
        require(len(action) == n, "action length")
        for i, (j, c) in enumerate(action):
            require(type(c) is int and c in (-1, 1) and action[index(j, n)] == [i, c], "signed involution")
        return action

    a, b = action(goal["rows"], s.rows), action(goal["columns"], s.columns)
    left = {(a[i][0], j): a[i][1] * q for i, j, q in s.entries}
    right = {(i, b[j][0]): b[j][1] * q for i, j, q in s.entries}
    require(left == right, "failed intertwining")
    fields(proof, "projection section" + (" coefficients" if "coefficients" in proof else ""))
    p, l = map(matrix, (proof["projection"], proof["section"]))
    require(p.columns == l.rows == s.rows and p.rows == l.columns <= s.rows, "projector shape")
    for j in range(p.rows):
        v = [int(i == j) for i in range(p.rows)]
        require(p.apply(l.apply(v)) == v, "P L differs from identity")
    for j, (k, c) in enumerate(a):
        v = [int(i == j) for i in range(s.rows)]
        target = [Fraction(x, 2) for x in v]
        target[k] += Fraction(sign * c, 2)
        require(l.apply(p.apply(v)) == target, "wrong section or projector")
    if "coefficients" in proof:
        x = matrix(proof["coefficients"])
        require(x.rows == s.columns and x.columns == t.columns <= 256, "coefficient shape")
        for i, row in enumerate(s.by_row):
            got = Counter()
            for k, q in row:
                for j, v in x.by_row[k]:
                    got[j] += q * v
            require({j: q for j, q in got.items() if q} == dict(t.by_row[i]), "unlifted remainder")
    return dict(dimension=p.rows, full_membership="coefficients" in proof)


def character_table(goal):
    """Kernel frequencies on products of cyclic groups, in exact residue coordinates."""
    fields(goal, "orders directions")
    orders = goal["orders"]
    require(
        isinstance(orders, list) and len(orders) <= 12 and all(type(m) is int and m > 0 for m in orders),
        "cyclic orders",
    )
    require(prod(orders) <= 32 and len(goal["directions"]) <= 64, "character enumeration limit")
    labels = list(product(*(range(m) for m in orders)))
    zero = (0,) * len(orders)
    den = lcm(*orders)

    def add(*xs):
        return tuple(sum(t) % m for t, m in zip(zip(*xs), orders))

    def neg(x):
        return tuple(-i % m for i, m in zip(x, orders))

    allowed = []
    for d in goal["directions"]:
        fields(d, "order image")
        v = d["image"]
        require(
            type(d["order"]) is int
            and d["order"] > 0
            and len(v) == len(orders)
            and all(type(i) is int and 0 <= i < m and i * d["order"] % m == 0 for i, m in zip(v, orders)),
            "direction does not descend",
        )
    for x in labels:
        if all(
            sum(i * j * (den // m) for i, j, m in zip(x, d["image"], orders)) % den == 0
            for d in goal["directions"]
        ):
            allowed.append(list(x))
    exceptional, orbits = set(), {}
    for a, b, c in product(labels, repeat=3):
        if all(y == zero or add(x, y) == zero or add(y, z) == zero for x, y, z in permutations((a, b, c))):
            exceptional.add(tuple(sorted((a, b, c))))
        if zero in (a, c, add(a, c), add(b, c), add(a, b, c)):
            continue
        images = {(a, b, c), (neg(a), b, add(a, c)), (a, neg(b), add(b, c)), (neg(a), neg(b), add(a, b, c))}
        orbits[min(images)] = len(images)
    return dict(
        allowed=allowed,
        dimension=len(orbits),
        orbits=[[[list(x) for x in k], v, 4 // v] for k, v in sorted(orbits.items())],
        exceptional=[[list(x) for x in k] for k in sorted(exceptional)],
    )


def characters(goal, proof):
    table = character_table(goal)
    require(canonical(table) == canonical(proof), "frequency, orbit or congruence mismatch")
    return dict(
        dimension=table["dimension"], allowed=len(table["allowed"]), exceptional=len(table["exceptional"])
    )


def substitution_table(goal):
    """Expand the three KRS cyclic blocks at a specific Q(t) or F_p(t) substitution.

    A pair is stored unreduced, including every pole of its construction. This
    ledger certifies a single substitution. It does not assert branch coverage.
    """
    from flint import fmpq_poly, nmod_poly
    from check_linear import is_prime

    fields(goal, "characteristic arguments evaluation")
    p = index(goal["characteristic"], 1 << 31)
    require(p == 0 or is_prime(p), "base must be a field")
    poly = (lambda c: nmod_poly(c, p)) if p else fmpq_poly

    def read(c):
        require(
            isinstance(c, list) and 1 <= len(c) <= 33 and all(type(i) is int and abs(i) < 1 << 64 for i in c),
            "polynomial input",
        )
        return poly(c)

    def pair(a, b):
        require(a and b, "zero argument or pole")
        if goal["evaluation"] is not None:
            v = goal["evaluation"]
            require(type(v) is int and abs(v) < 1 << 64 and a(v) and b(v), "specialization guard")
        return a, b

    def mul(*args):
        return pair(prod(a for a, _ in args), prod(b for _, b in args))

    def inv(q):
        return q[1], q[0]

    def coeff(poly):
        return [str(v) for v in poly]

    require(len(goal["arguments"]) == 3, "three arguments")
    xs = [pair(read(a), read(b)) for a, b in goal["arguments"]]
    unit = poly([1])
    minus = (-unit, unit)
    us = []
    for i, (a, b) in enumerate(xs):
        c, d = xs[i - 1]
        us.append(pair(b * d + (c - d) * a, b * d))
    terms = []
    for i in range(3):
        a, b, c = xs[i], xs[(i + 1) % 3], xs[i - 1]
        u, w = us[i], us[i - 1]
        terms.extend(
            [
                (1, u),
                (1, mul(u, inv(c), inv(a))),
                (1, mul(w, inv(u), inv(b))),
                (-1, mul(u, inv(c))),
                (1, mul(minus, w, a, inv(u))),
                (-1, mul(w, inv(u), inv(b), inv(c))),
                (1, a),
            ]
        )
    terms.extend([(1, mul(minus, *xs)), (-3, (unit, unit))])
    ledger = []
    for sign, (a, b) in terms:
        g = a.gcd(b)
        x, y = a // g, b // g
        require(x * b == y * a and x * g == a and y * g == b, "cancellation")
        ledger.append(
            dict(
                weight=sign,
                numerator=coeff(x),
                denominator=coeff(y),
                difference=coeff(y - x),
                common=coeff(g),
                degree=max(x.degree(), y.degree()),
                infinity=y.degree() - x.degree(),
            )
        )
    return ledger


def substitution(goal, proof):
    fields(proof, "terms")
    ledger = substitution_table(goal)
    require(canonical(ledger) == canonical(proof["terms"]), "substitution ledger")
    return dict(
        degrees=[t["degree"] for t in ledger],
        constant_correction=-3,
        characteristic=goal["characteristic"],
        scope="single_substitution",
    )


def lp_conflict(goal, proof):
    """Inclusion-minimal inconsistent rows of Ax <= b over Q, unrestricted x."""
    fields(goal, "matrix rhs labels")
    fields(proof, "support multiplier deletions")
    m = matrix(goal["matrix"])
    names = goal["labels"]
    require(
        len(names) == m.rows == len(goal["rhs"]) <= 128
        and m.columns <= 128
        and all(type(k) is str for k in names)
        and len(set(names)) == m.rows,
        "row labels",
    )
    b = list(map(rational, goal["rhs"]))
    y = list(map(rational, proof["multiplier"]))
    require(
        len(y) == m.rows
        and all(v >= 0 for v in y)
        and not any(m.apply_left(y))
        and sum(a * c for a, c in zip(y, b)) < 0,
        "inequality separator",
    )
    ids = [i for i, v in enumerate(y) if v]
    require([names[i] for i in ids] == proof["support"], "support mismatch")
    for skip, point in zip(ids, proof["deletions"], strict=True):
        require(len(point) == m.columns, "dimension")
        image = m.apply(list(map(rational, point)))
        require(all(image[i] <= b[i] for i in ids if i != skip), "infeasible deletion")
    return dict(status="inclusion_minimal", support=proof["support"])
