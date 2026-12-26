"""Finite two-phase checks on the one-pair correction from RE2 issue #52."""

from itertools import combinations_with_replacement, permutations, product
import json
from pathlib import Path
import os
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import direct16 as d
import one_pair


def matrix(rows, cols):
    where = {v: i for i, v in enumerate(rows)}
    return dict(
        rows=len(rows),
        columns=len(cols),
        entries=sorted([where[k], j, str(c)] for j, col in enumerate(cols) for k, c in col.items() if c),
    )


def reduction(s, t, expect):
    with tempfile.TemporaryDirectory() as tmp:
        a, b, cert = [Path(tmp) / name for name in ("S.json", "T.json", "proof.json")]
        for path, doc in [(a, s), (b, t)]:
            path.write_text(json.dumps(doc))
        binary = os.environ.get("ENCABULATOR_LINEAR", "encabulator-linear")
        subprocess.run([binary, "reduce", a, b, "--out", cert], check=True, capture_output=True)
        result = one_pair.linear.check(json.loads(cert.read_bytes()), s, t)
        d.need(result["residual_dimension"] == expect, "R1 dimension")
        return expect


def moment_certificate(group, labels, keys, terms, basis, targets):
    """Factor the small odd matrix once, then emit the ordinary R1 proof."""
    from fractions import Fraction

    sub = group.sub
    rows = list(product(labels, repeat=2))
    odd = [v for v in labels if v < group.neg(v)]

    def pi(row):
        t = sub(*row)
        h = group.neg(t)
        return {} if h == t else {min(t, h): 1 if t < h else -1}

    def project(col):
        out = {}
        for row, v in col.items():
            d.axpy(out, pi(row), v)
        return out

    def H(v):
        return {(v, group.zero): Fraction(1, 2), (group.neg(v), group.zero): Fraction(-1, 2)}

    d.need(all(project(H(i)) == {i: 1} for i in odd), "odd section")
    d.need(not any(map(project, basis)), "moment hits a correction column")
    moments = []
    weights = []
    for term, target in zip(terms, targets, strict=True):
        m = d.odd_moment(group, term)
        d.need(project(target) == m, "signed moment")
        w = {k: Fraction(c, 4) for k, c in d.column4(group, term).items()}
        reduced = d.local_expansion(group, w)
        for i, v in m.items():
            d.axpy(reduced, H(i), v)
        d.need(reduced == target, "quadratic correction with odd remainder")
        moments.append(m)
        weights.append(w)
    # Row operations give Z. Columns of the transformed matrix at I are the identity.
    z = [{i: Fraction(1)} for i in odd]

    def apply(row, col):
        return sum((c * col.get(k, 0) for k, c in row.items()), Fraction())

    selected = []
    for j, m in enumerate(moments):
        i = len(selected)
        pivot = next((k for k in range(i, len(z)) if apply(z[k], m)), None)
        if pivot is None:
            continue
        z[i], z[pivot] = z[pivot], z[i]
        value = apply(z[i], m)
        z[i] = {k: v / value for k, v in z[i].items()}
        for k, r in enumerate(z):
            if k != i:
                d.axpy(r, z[i], -apply(r, m))
        selected.append(j)
    z = z[: len(selected)]

    def coordinates(col):
        return {k: v for k, r in enumerate(z) if (v := apply(r, col))}

    C = list(map(coordinates, moments))
    X = []
    for w, col in zip(weights, C, strict=True):
        x = w.copy()
        for k, v in col.items():
            d.axpy(x, weights[selected[k]], -v)
        X.append(x)
    g = range(len(z))
    return dict(
        I=selected,
        C=matrix(g, C),
        Y=matrix(g, [coordinates(pi(row)) for row in rows]),
        X=matrix(keys, X),
        field="Q",
    )


def verify_moments(s, t, body):
    linear = one_pair.linear
    cert = dict(
        format=linear.CERTIFICATE_FORMAT,
        kind="reduce",
        S_sha256=linear.Matrix(s).digest(),
        T_sha256=linear.Matrix(t).digest(),
        certificate=body,
    )
    result = linear.check(cert, s, t)
    with tempfile.TemporaryDirectory() as tmp:
        paths = [Path(tmp) / name for name in ("proof", "S", "T")]
        for path, value in zip(paths, [cert, s, t], strict=True):
            path.write_text(json.dumps(value))
        binary = os.environ.get("ENCABULATOR_LINEAR", "encabulator-linear")
        subprocess.run([binary, "check", *paths], check=True, capture_output=True)
    return result["residual_dimension"]


def local(p):
    group, terms = d.prime_cubics(p)
    pairs = list(combinations_with_replacement(range(p + 1), 2))
    keys = [(x, y) for x, y in permutations(pairs, 2) if group.total(x) == group.total(y)]
    basis = [d.local_expansion(group, {k: 1}) for k in keys]
    targets = []
    for term in terms:
        P, O, z = term
        v = {}
        for h, c in [*((x, 1) for x in P), (z, -1)]:
            for x in O:
                d.bump(v, (x, h), c)
            for x in P:
                d.bump(v, (x, h), -c)
        targets.append(v)
    rows = list(product(range(p + 1), repeat=2))
    s, t = matrix(rows, basis), matrix(rows, targets)
    proof = moment_certificate(group, range(p + 1), keys, terms, basis, targets)
    g = verify_moments(s, t, proof)
    d.need(g == (p - 1) // 2, "moment dimension")
    if p <= 7:
        reduction(s, t, g)
    return len(rows), len(basis), len(targets), g


def replay(p, cubics, q, l):
    d.need(type(p) is int and p in one_pair.EXPECTED, "unsupported field")
    def check_labels(labels):
        d.need(all(type(i) is int and 0 <= i <= p for i in labels), "invalid field label")
    # Validate labels before combining terms. Invalid terms may cancel exactly.
    for poles, ones, z in cubics:
        check_labels((*poles, *ones, z))
    for left, right in q:
        check_labels((*left, *right))
    for triple in l:
        check_labels(triple)
    group, terms = d.prime_cubics(p)
    d.need(set(cubics) <= set(terms), "incompatible normalized quadratic fibre or extra zero")
    initial = d.remainder(group, cubics, {}, {})
    second = d.remainder(group, cubics, q, {})
    d.need(all(d.B not in row for row in second), "quadratic phase")
    d.need(not d.remainder(group, cubics, q, l), "degree-one phase")
    return len(initial), len(second), 0


def field_example(native=False):
    a, _ = d.prime_cubics(5)
    v = {((0, 0, 0), (1, 1, 2), 5): -2, ((0, 0, 0), (1, 3, 5), 2): 1, ((0, 0, 0), (2, 2, 2), 4): 1}
    m, q, l = d.correct(a, v)
    d.need(not m, "odd obstruction")
    sizes = replay(5, v, q, l)
    if native:
        # Keep B and infinity as separate coordinates in both stages.
        cols = [d.j_column((d.B,), x, y) for x, y in sorted(q)]
        cols.extend(d.j_column((i,), (j,), (k,)) for i, j, k in sorted(l))
        target = d.remainder(a, v, {}, {})
        rows = sorted(set(target).union(*cols), key=lambda row: tuple(-1 if k is d.B else k for k in row))
        reduction(matrix(rows, cols), matrix(rows, [target]), 0)
    return sizes


def held_out():
    for orders in [(2, 2), (0, 3)]:

        def add(a, b):
            return tuple((x + y) % m if m else x + y for x, y, m in zip(a, b, orders))

        g = d.Group((0, 0), add, lambda x: add((0, 0), tuple(-a for a in x)))
        labels = list(product(range(2) if orders[0] else range(-1, 2), range(orders[1])))
        for triple in product(labels, repeat=3):
            d.check_identity(g, *triple)


if __name__ == "__main__":
    held_out()
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--full", action="store_true")
    for p in (3, 5, 7, 11, 13) if parser.parse_args().full else (3, 5, 7):
        print(p, local(p))
    print("F5 phases", field_example(True))
