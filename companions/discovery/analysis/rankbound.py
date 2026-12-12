"""Finite trace-rank certificates with a freely chosen relative trace weight.

An input row v contributes vv^T to the indicated component. The proof uses
only traces, squared Frobenius norm and an upper bound on the positive index.
See RANKBOUND.md for the general theorem and the quantifiers on hidden data.
"""

import hashlib
import json
import math
from fractions import Fraction


MAX_DIMENSION = 24
MAX_TOTAL_ROWS = 64
MAX_COMPONENT_BITS = 32
MAX_DENOMINATOR_BITS = 64
MAX_CACHED_TOKENS = 256
FACTOR_KEYS = ("signal", "plus", "minus")
RULE = "trace-rank-relative-v1"


def _parse(goal):
    if type(goal) is not dict or set(goal) != {"kind", "dimension", *FACTOR_KEYS}:
        raise ValueError("expected kind, dimension, signal, plus and minus")
    n = goal["dimension"]
    if goal["kind"] != "trace-rank" or type(n) is not int or not 1 <= n <= MAX_DIMENSION:
        raise ValueError("invalid trace-rank kind or dimension")
    if any(type(goal[key]) is not list for key in FACTOR_KEYS):
        raise ValueError("expected factor rows")
    if sum(len(goal[key]) for key in FACTOR_KEYS) > MAX_TOTAL_ROWS:
        raise ValueError("factor row limit")

    denominator = 1
    rows = []
    # Keep memory bounded even for a dense request with all distinct values.
    known = {}
    for key in FACTOR_KEYS:
        for row in goal[key]:
            if type(row) is not list or len(row) != n:
                raise ValueError("matrix row length")
            vector = []
            for raw in row:
                if type(raw) is not str or len(raw) > 22:
                    raise ValueError("expected a short canonical rational string")
                if raw in known:
                    vector.append(known[raw])
                    continue
                # Limit syntax before constructing Fraction, including exponents.
                if not raw or any(c not in "-0123456789/" for c in raw):
                    raise ValueError("invalid rational syntax")
                try:
                    x = Fraction(raw)
                except (ValueError, ZeroDivisionError) as exc:
                    raise ValueError("invalid rational") from exc
                if str(x) != raw:
                    raise ValueError("noncanonical rational")
                if max(x.numerator.bit_length(), x.denominator.bit_length()) > MAX_COMPONENT_BITS:
                    raise ValueError("rational bit limit")
                denominator = math.lcm(denominator, x.denominator)
                if denominator.bit_length() > MAX_DENOMINATOR_BITS:
                    raise ValueError("common denominator bit limit")
                if len(known) < MAX_CACHED_TOKENS:
                    known[raw] = x
                vector.append(x)
            rows.append((key, vector))
    scaled = [(key, [x.numerator * (denominator // x.denominator) for x in vector])
              for key, vector in rows]
    return n, scaled, denominator


def _by_entries(goal):
    """Construct source matrices directly, with common scaling removed last."""
    n, rows, scale = _parse(goal)
    total = [[0] * n for _ in range(n)]
    signal_trace = 0
    for key, vector in rows:
        sign = -1 if key == "minus" else 1
        for i, x in enumerate(vector):
            if not x:
                continue
            if key == "signal":
                signal_trace += x * x
            for j in range(i + 1):
                total[i][j] += sign * x * vector[j]
    trace = sum(total[i][i] for i in range(n))
    norm_sq = sum(total[i][i] ** 2 + 2 * sum(x*x for x in total[i][:i])
                  for i in range(n))
    return (Fraction(signal_trace, scale**2), Fraction(trace - signal_trace, scale**2),
            Fraction(norm_sq, scale**4), min(n, len(goal["plus"])))


def _by_pairings(goal):
    """Independent moment reconstruction from inner products of source rows."""
    n, rows, scale = _parse(goal)
    traces = dict.fromkeys(FACTOR_KEYS, 0)
    energy = 0
    for i, (key, left) in enumerate(rows):
        diagonal = sum(x * x for x in left)
        traces[key] += diagonal
        energy += diagonal * diagonal
        for other_key, right in rows[:i]:
            dot = sum(x * y for x, y in zip(left, right))
            sign = 1 if (key == "minus") == (other_key == "minus") else -1
            energy += 2 * sign * dot * dot
    return (Fraction(traces["signal"], scale**2),
            Fraction(traces["plus"] - traces["minus"], scale**2),
            Fraction(energy, scale**4), min(n, len(goal["plus"])))


def _optimal_weight(a, b, energy, p):
    # For b > 0 the score is a concave quadratic in the relative
    # weight. Its interior stationary point is rational.
    slack = p * energy - b * b
    if b > 0 and slack > 0:
        return max(Fraction(1), a * b / slack)
    return Fraction(1)


def _bound(a, b, energy, p, weight):
    if energy == 0:
        return Fraction(0)
    return max(Fraction(0), a + weight * b) ** 2 / energy - p * weight**2


def _receipt(goal, moments, weight):
    a, b, energy, p = moments
    source = json.dumps(goal, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return {
        "rule": RULE,
        "source_sha256": hashlib.sha256(source.encode("ascii")).hexdigest(),
        "trace_signal": str(a),
        "trace_signed": str(b),
        "frobenius_squared": str(energy),
        "positive_index_cap": p,
        "relative_weight": str(weight),
        "rank_lower": max(0, math.ceil(_bound(*moments, weight))),
    }


def propose(goal):
    moments = _by_entries(goal)
    return _receipt(goal, moments, _optimal_weight(*moments))


def verify(goal, cert):
    """Replay grouped moments and the optimal weight without diagonalization."""
    moments = _by_pairings(goal)
    a, b, energy, p = moments
    if energy < 0 or (b > 0 and b * b > p * energy):
        raise ValueError("inconsistent source moments")
    # Compare the derivative at one to zero. This form is independent
    # of the maximizer search in the proposal path.
    weight = Fraction(1)
    if b > 0 and b * (a + b) > p * energy:
        if p * energy == b * b:
            raise ValueError("degenerate equality requires vanishing signal")
        weight = a / (p * energy / b - b)
    expected = _receipt(goal, moments, weight)
    if type(cert) is not dict or set(cert) != set(expected):
        raise ValueError("trace-rank certificate shape")
    for key, value in expected.items():
        if type(cert[key]) is not type(value) or cert[key] != value:
            raise ValueError("trace-rank certificate mismatch: " + key)
    if not 0 <= expected["rank_lower"] <= goal["dimension"]:
        raise ValueError("rank outside ambient dimension")
    return {
        "status": "established",
        "rank_lower": expected["rank_lower"],
        "relative_weight": str(weight),
        "fixed_lemma_lower": max(0, math.ceil(2 * a + 4 * b - 4 * p - energy)),
        "optimized_scale_lower": max(0, math.ceil(_bound(*moments, Fraction(2)))),
        "equal_weight_lower": max(0, math.ceil(_bound(*moments, Fraction(1)))),
    }


def samples():
    return [
        {"kind": "trace-rank", "dimension": 4,
         "signal": [["1", "0", "0", "0"], ["0", "1", "0", "0"], ["0", "0", "1", "0"]],
         "plus": [["0", "0", "0", "3"]], "minus": []},
        {"kind": "trace-rank", "dimension": 3,
         "signal": [["1", "1/2", "0"], ["0", "2", "1"]],
         "plus": [["1", "0", "1/3"]], "minus": [["0", "1", "2/3"]]},
        {"kind": "trace-rank", "dimension": 2, "signal": [["1", "1"]],
         "plus": [], "minus": [["1", "1"]]},
    ]
