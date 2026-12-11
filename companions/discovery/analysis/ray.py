"""A finite domination certificate on the whole ray z=i/x, x >= X."""
from collections import defaultdict
from fractions import Fraction as Q
from math import factorial
import re

MAX_CUTOFF = 65536
MAX_ORDER = 128


def rational(raw):
    if type(raw) is not str or not re.fullmatch(r"-?[0-9]{1,12}(/[1-9][0-9]{0,11})?", raw):
        raise ValueError("expected a rational string")
    value = Q(raw)
    if str(value) != raw:
        raise ValueError("rational must be canonical")
    return value


def grouped(goal):
    if (type(goal) is not dict or set(goal) != {"kind", "terms"}
            or goal["kind"] != "reciprocal-ray" or type(goal["terms"]) is not list
            or not 1 <= len(goal["terms"]) <= 32):
        raise ValueError("expected 1 to 32 terms")
    sums = defaultdict(Q)
    for row in goal["terms"]:
        if (type(row) is not list or len(row) != 3 or type(row[1]) is not int
                or not -32 <= row[1] <= 32):
            raise ValueError("each term is [frequency,integer power,coefficient]")
        sums[rational(row[0]), row[1]] += rational(row[2])
    return sorted(((w, p, c) for (w, p), c in sums.items() if c), reverse=True)


def propose(goal):
    entries = grouped(goal)
    if not entries:
        return {"identically_zero": True}
    freq, power, lead = entries[0]

    def at(x):
        orders = []
        total = Q(0)
        for w, p, c in entries[1:]:
            delta = (freq - w) * x
            # Minimize k!/delta^k subject to nonincreasing power on [x,infinity).
            k = min(MAX_ORDER, max(p - power, int(delta), 0))
            orders.append(k)
            total += abs(c) * Q(x) ** (p - power) * factorial(k) / delta ** k
            if total >= abs(lead):
                return None
        return {"cutoff": x, "orders": orders}

    if at(MAX_CUTOFF) is None:
        raise ArithmeticError("no certified cutoff within the allowed ray budget")
    left, right = 1, MAX_CUTOFF
    while left < right:
        mid = (left + right) // 2
        if at(mid) is None:
            left = mid + 1
        else:
            right = mid
    return at(right)


def verify(goal, cert):
    entries = grouped(goal)
    if not entries:
        if (type(cert) is not dict or set(cert) != {"identically_zero"}
                or cert["identically_zero"] is not True):
            raise ValueError("zero certificate required")
        return {"status": "established", "scope": "exact grouped identity for z != 0",
                "identically_zero": True}
    if (type(cert) is not dict or set(cert) != {"cutoff", "orders"}
            or type(cert["cutoff"]) is not int or not 1 <= cert["cutoff"] <= MAX_CUTOFF
            or type(cert["orders"]) is not list or len(cert["orders"]) != len(entries) - 1):
        raise ValueError("malformed domination certificate")
    x0 = Q(cert["cutoff"])
    freq, power, lead = entries[0]
    margin = abs(lead)
    for (w, p, c), k in zip(entries[1:], cert["orders"], strict=True):
        if type(k) is not int or not max(p - power, 0) <= k <= MAX_ORDER:
            raise ValueError("term does not decay relative to the leading bound")
        if freq == w and k:
            raise ValueError("a tied frequency gives no exponential decay")
        # For all y>=0, exp(y) >= y^k / k!.  Compute its reciprocal bound.
        term = abs(c) * x0 ** (p - power - k)
        for i in range(1, k + 1):
            term *= i / (freq - w)
        margin -= term
    if margin <= 0:
        raise ValueError("no strict dominance at this cutoff")
    return {"status": "established", "scope": "z=i/x, x at least cutoff",
            "cutoff": int(x0), "frequency": str(freq), "power": power,
            "lower_bound_after_scaling": str(margin), "sign": 1 if lead > 0 else -1}


def samples():
    return [
        {"kind": "reciprocal-ray", "terms": [
            ["3/2", -2, "5"], ["3/2", -2, "-4"], ["3/2", -3, "-3"],
            ["1", 2, "100"], ["-1", 6, "-1"]]},
        {"kind": "reciprocal-ray", "terms": [["1/2", 4, "1/3"], ["1/2", 4, "-1/3"]]},
    ]
