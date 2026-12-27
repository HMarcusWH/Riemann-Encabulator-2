"""Exact replay of two finite encodings from the Zeta23 tensor route.

Gain is a model implication on a specified progression. It does not check the
arithmetic supplier, realized tensor prices, or the analytic source of a cap.
Lifts cover the specified scenarios or a closed band of step functions. Neither accepts code or floats.
"""
from fractions import Fraction
from hashlib import sha256
from itertools import product
import json
from math import comb, lcm, prod
import re

GAIN = "encabulator/gain-exclusion-v1"
LIFTS = "encabulator/simultaneous-lifts-v1"
BAND = "encabulator/interval-lifts-v1"
MAX_INDEX = 10**12
MAX_ENUM = 4096


def require(ok, message):
    if not ok:
        raise ValueError(message)


def fields(obj, *keys):
    require(type(obj) is dict and obj.keys() == set(keys), "unexpected fields")


def digest(goal):
    return sha256((json.dumps(goal, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
                   + "\n").encode()).hexdigest()


def rational(x):
    require(type(x) is str and len(x) <= 64
            and re.fullmatch(r"-?(?:0|[1-9][0-9]*)(?:/[1-9][0-9]*)?", x), "bounded rational expected")
    q = Fraction(x)
    require(str(q) == x, "noncanonical rational")
    return q


def vector(xs, size):
    require(type(xs) is list and len(xs) == size, "wrong vector length")
    return tuple(map(rational, xs))


def progression(goal):
    """One context, scale and pricing schedule for both sides, by construction."""
    fields(goal, "format", "family", "origin", "stride", "cap_from", "cap", "epsilon",
           "lanes", "initial_price", "final_price", "charge", "admissibility")
    require(goal["format"] == GAIN and type(goal["family"]) is str
            and re.fullmatch(r"[a-zA-Z0-9_.-]{1,96}", goal["family"]), "invalid family")
    for key in ("origin", "stride", "cap_from"):
        k = goal[key]
        require(type(k) is int and int(key == "stride") <= k <= MAX_INDEX, "invalid " + key)
    cap, eps = rational(goal["cap"]), rational(goal["epsilon"])
    require(eps > 0, "need a strictly positive price gap")
    extra = goal["admissibility"]
    require(type(extra) is list and 1 <= len(extra) <= 8, "provide 1..8 admissibility slacks")
    polys = []
    scale = 1
    for raw in [goal[k] for k in ("lanes", "initial_price", "final_price", "charge")] + extra:
        require(type(raw) is list and 1 <= len(raw) <= 9, "polynomial degree limit")
        p = vector(raw, len(raw))
        require(len(p) == 1 or p[-1], "leading zero")
        for q in p:
            scale = lcm(scale, q.denominator)
            require(scale.bit_length() <= 1024, "coefficient denominator limit")
        polys.append(p)
    require(all(x.denominator == 1 for x in polys[0]), "integer lane polynomial required")
    return cap, eps, polys


def check_gain(goal, evidence):
    """Verify Newton polynomials by equality at d+1 points, independently of search."""
    cap, eps, polys = progression(goal)
    fields(evidence, "goal_sha256", "start_index", "newton")
    require(evidence["goal_sha256"] == digest(goal), "gain context mismatch")
    start = evidence["start_index"]
    require(type(start) is int and 0 <= start <= MAX_INDEX, "invalid start index")
    first = goal["origin"] + goal["stride"] * start
    require(first >= goal["cap_from"], "upper cap not yet available")
    size = max(map(len, polys))
    rows = evidence["newton"]
    require(type(rows) is list and len(rows) == len(polys) - 2, "wrong obligations")
    coefficients = []
    for row in rows:
        require(type(row) is list and len(row) == size, "wrong Newton degree")
        require(all(type(q) is str and len(q) <= 2048 for q in row), "invalid Newton coefficient")
        coefficients.append([Fraction(0)] * size)
    # Recover coefficients by triangular interpolation. Comparing their canonical
    # strings means no untrusted expression is ever passed to Fraction here.
    for j in range(size):
        s = first + j * goal["stride"]
        lanes, initial, final, charge, *slacks = (
            sum(q * s**i for i, q in enumerate(p)) for p in polys)
        values = [lanes - 1, final - initial - charge - (cap + eps) * lanes, *slacks]
        for k, value in enumerate(values):
            c = coefficients[k]
            c[j] = value - sum(c[i] * comb(j, i) for i in range(j))
            require(c[j] >= 0 and str(c[j]) == rows[k][j], "negative or incorrect Newton coefficient")
    return dict(status="gain_separated", family=goal["family"], first_scale=first,
                stride=goal["stride"], cap=str(cap), gain_at_least=str(cap + eps),
                admissibility_checks=len(polys)-4,
                conditional_on=["excess-implies-cap-for-model-" + digest(goal)])


def _band(goal):
    """Partition a closed rational band at every possible change of membership."""
    fields(goal, "format", "band", "threshold", "cells")
    lo, hi = vector(goal["band"], 2)
    require(lo <= hi, "reversed band")
    cuts, intervals = {lo, hi}, []
    for cell in goal["cells"]:
        options = []
        for option in cell:
            require(type(option) is list and len(option) <= 8, "interval count")
            pieces = [vector(term, 3) for term in option]
            for left, right, weight in pieces:
                require(lo <= left <= right <= hi, "interval outside band")
                cuts.update((left, right))
                require(len(cuts) <= 16, "breakpoint limit")
            options.append(pieces)
        intervals.append(options)
    ordered = sorted(cuts)
    points = sorted(ordered + [(a+b)/2 for a, b in zip(ordered, ordered[1:])])
    cells = [[tuple(sum((w for a, b, w in option if a <= x <= b), Fraction(0))
                    for x in points) for option in cell] for cell in intervals]
    return (rational(goal["threshold"]),) * len(points), cells


def _lift_data(goal):
    require(type(goal) is dict, "expected lift goal")
    cells = goal.get("cells")
    require(type(cells) is list and 1 <= len(cells) <= 32, "cell count")
    for cell in cells:
        require(type(cell) is list and 1 <= len(cell) <= 8, "lift count")
    if goal.get("format") == BAND:
        thresholds, parsed = _band(goal)
    else:
        fields(goal, "format", "thresholds", "cells")
        require(goal["format"] == LIFTS, "unknown lift format")
        bounds = goal["thresholds"]
        require(type(bounds) is list and 1 <= len(bounds) <= 32, "scenario count")
        thresholds = vector(bounds, len(bounds))
        parsed = [[vector(row, len(bounds)) for row in cell] for cell in cells]
    scale = 1
    for row in [thresholds] + [v for cell in parsed for v in cell]:
        for q in row:
            scale = lcm(scale, q.denominator)
            require(scale.bit_length() <= 1024, "lift denominator limit")
    return thresholds, parsed, scale


def lift_data(goal):
    thresholds, cells, _ = _lift_data(goal)
    return thresholds, cells


def check_lifts(goal, evidence):
    thresholds, cells, scale = _lift_data(goal)
    fields(evidence, "goal_sha256", "choices")
    require(evidence["goal_sha256"] == digest(goal), "lift context mismatch")
    choices = evidence["choices"]
    if choices is None:
        count = prod(map(len, cells))
        require(count <= MAX_ENUM, "exhaustive negative replay limit")
        # A common positive denominator preserves every strict comparison.
        # Use the already bounded LCM so the inner loop does integer sums.
        # Replay every original assignment independently of proposal pruning.
        def scaled(row):
            return tuple(q.numerator * (scale // q.denominator) for q in row)

        thresholds = scaled(thresholds)
        cells = [[scaled(row) for row in cell] for cell in cells]
        for selected in product(*cells):
            require(any(sum(column) < bound for column, bound in zip(zip(*selected), thresholds)),
                    "a simultaneous lift exists")
        return dict(status="no_common_lift", assignments=count)
    require(type(choices) is list and len(choices) == len(cells)
            and all(type(i) is int and 0 <= i < len(c) for i, c in zip(choices, cells)),
            "one fixed lift index per cell required")
    selected = [c[i] for i, c in zip(choices, cells)]
    margins = [sum(col) - t for col, t in zip(zip(*selected), thresholds)]
    require(min(margins) >= 0, "uncovered scenario")
    return dict(status="common_lift", choices=choices, margins=list(map(str, margins)),
                coverage="closed_band" if goal["format"] == BAND else "finite_scenarios")
