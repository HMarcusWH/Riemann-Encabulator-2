"""Compose exact physical reducing frames with full-interval inertia profiles."""
from fractions import Fraction as Q
from pathlib import Path
import sys

import matrix_bounds
import spectral

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from strategy import check, engine
from strategy.common import MAX_BITS


MAX_COEFFICIENT_MAPS = 6


class SectorSearchOpen(ArithmeticError):
    """The reducing-frame search found no checked proper split."""


def _matmul(a, b):
    columns = list(zip(*b, strict=True))
    return [[sum(x * y for x, y in zip(row, col, strict=True))
             for col in columns] for row in a]


def _metric_factor(raw, n):
    metric = spectral._square(raw, n)
    try:
        lower, diagonal = matrix_bounds.factor(metric, Q(0))
    except matrix_bounds._ZeroPivotError as error:
        raise ValueError("metric is not positive definite") from error
    spectral._require(min(diagonal) > 0, "metric is not positive definite")
    return tuple(map(tuple, lower)), tuple(diagonal)


def _solve_metric(factor, matrix):
    lower, diagonal = factor
    n = len(lower)
    forward = [list(row) for row in matrix]
    for i in range(n):
        for j in range(n):
            forward[i][j] -= sum(lower[i][k] * forward[k][j] for k in range(i))
    solved = [[value / diagonal[i] for value in row] for i, row in enumerate(forward)]
    for i in reversed(range(n)):
        for j in range(n):
            solved[i][j] -= sum(lower[k][i] * solved[k][j] for k in range(i + 1, n))
    return solved


def _encode(a):
    return [[str(q) for q in row] for row in a]


def _prepared(goal, kind):
    spectral._fields(goal, ("kind", "interval", "metric", "coefficients"))
    spectral._require(goal["kind"] == kind, "wrong routed spectral goal" if kind == "spectral-auto"
                      else "wrong sector goal")
    pencil = {"kind": "spectral-inertia", "coefficients": goal["coefficients"],
              "interval": goal["interval"]}
    lo, hi, coeff = spectral._pencil(pencil)
    n = len(coeff[0])
    factor = _metric_factor(goal["metric"], n)
    return pencil, (lo, hi, tuple(tuple(map(tuple, matrix)) for matrix in coeff)), factor


def _block_goal(goal, coeff, factor):
    if len(coeff) > MAX_COEFFICIENT_MAPS:
        raise ValueError("at most six coefficient maps in the reducing profile")
    return {"kind": "block_decomposition", "dimension": len(coeff[0]), "metric": goal["metric"],
            "operators": [_encode(_solve_metric(factor, a)) for a in coeff]}


def _children(goal, coeff, block, frame):
    result = check.admit(block, frame)["result"]
    if not result["proper_reduction"]:
        raise SectorSearchOpen("no checked proper sector reduction")
    sizes = result["sizes"]
    columns = frame["proof"]["certificate"]["basis"]
    basis = [[Q(x) for x in row] for row in columns]
    tags = [j for j, size in enumerate(sizes) for _ in range(size)]
    all_forms = []
    for a in coeff:
        lifted = _matmul(list(zip(*basis, strict=True)), _matmul(a, basis))
        if any(x for i, row in enumerate(lifted) for j, x in enumerate(row)
               if tags[i] != tags[j]):
            raise ValueError("off-sector leakage in the original form")
        all_forms.append(lifted)
    children = []
    start = 0
    for size in sizes:
        section = slice(start, start + size)
        matrices = [_encode([row[section] for row in a[section]]) for a in all_forms]
        children.append({"kind": "spectral-inertia", "interval": goal["interval"],
                         "coefficients": matrices})
        start += size
    return children


def _product(polys):
    # Characteristic coefficients in descending lambda, ascending t.
    acc = [(Q(1),)]
    for factor in polys:
        rows = [[] for _ in range(len(acc) + len(factor) - 1)]
        for i, p in enumerate(acc):
            for j, q in enumerate(factor):
                row = rows[i + j]
                terms = spectral._convolve(p, q)
                row.extend([Q(0)] * max(0, len(terms) - len(row)))
                for k, a in enumerate(terms):
                    row[k] = spectral._within(row[k] + a)
        acc = []
        for row in rows:
            while len(row) > 1 and not row[-1]:
                row.pop()
            acc.append(tuple(row))
    return acc


def propose(goal):
    _, pencil, factor = _prepared(goal, "spectral-sectors")
    return _propose(goal, pencil, _block_goal(goal, pencil[2], factor))


def _propose(goal, pencil, block):
    lo, hi, coeff = pencil
    proposal = engine.solve(block, "auto", 2_000_000, MAX_BITS)
    if proposal["status"] != "verified":
        raise SectorSearchOpen("the discovery engine left the split open")
    frame = proposal["evidence"]
    children = _children(goal, coeff, block, frame)
    # A shared coefficient problem is stored once, including repeated sectors.
    proofs = {spectral._source(child): spectral.propose(child) for child in
              {spectral._source(c): c for c in children}.values()}
    rows = _product([[tuple(map(Q, row)) for row in proofs[spectral._source(c)]["charpoly"]]
                     for c in children])
    rank_poly = next(row for row in reversed(rows) if any(row))
    boxes = spectral._isolators(spectral._interior_factor(rank_poly, lo, hi), lo, hi)
    return {"frame": frame, "blocks": proofs,
            "boxes": [[str(a), str(b)] for a, b in boxes]}


def verify(goal, cert):
    _, pencil, factor = _prepared(goal, "spectral-sectors")
    return _verify(goal, cert, pencil, _block_goal(goal, pencil[2], factor))


def _verify(goal, cert, pencil, block):
    lo, hi, coeff = pencil
    spectral._fields(cert, ("frame", "blocks", "boxes"))
    children = _children(goal, coeff, block, cert["frame"])
    needed = {spectral._source(c): c for c in children}
    spectral._fields(cert["blocks"], needed)
    checked = {}
    for key, child in needed.items():
        proof = cert["blocks"][key]
        spectral.verify(child, proof)
        checked[key] = [tuple(map(Q, row)) for row in proof["charpoly"]]
    rows = _product([checked[spectral._source(c)] for c in children])
    boxes = cert["boxes"]
    if type(boxes) is not list or len(boxes) > spectral.MAX_TOTAL:
        raise ValueError("root coverage cap")
    intervals = [tuple(spectral._read(x, 1024) for x in spectral._array(box, 2)) for box in boxes]
    profile = spectral._profile(rows, lo, hi, intervals)
    return {"status": "established", "scope": "original inertia via constant congruence",
            "sizes": [len(c["coefficients"][0]) for c in children],
            "unique_sector_proofs": len(needed), "profile": profile}


def samples():
    transform = [[1, 1, 0], [0, 1, 1], [0, 0, 1]]

    def pencil(diagonal):
        return _encode(_matmul(list(zip(*transform, strict=True)),
                               [[v * x for x in row] for v, row in zip(diagonal, transform, strict=True)]))

    return [{"kind": "spectral-sectors", "metric": pencil([1, 1, 1]), "interval": ["-2", "2"],
             "coefficients": [pencil(diag) for diag in ([0, -1, 2], [1, 1, 0], [0, 0, 1])]},
            {"kind": "spectral-sectors", "metric": [["1", "0"], ["0", "1"]],
             "interval": ["-2", "2"], "coefficients": [
                 [["0", "0"], ["0", "0"]], [["1", "0"], ["0", "1"]]]}]
