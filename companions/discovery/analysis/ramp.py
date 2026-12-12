"""Validated finite first and second literal-ramp moments on integer windows."""

from fractions import Fraction as Q
from functools import lru_cache
from math import ceil, isqrt


PIN = "f6471f0e2027e2aaaca1315e0768826ee01e5840"
SOURCE = "Zeta23/OPICARound6/PrimeDeficit/Source.lean#literalG"
LIMIT = 125
GRID = 1 << 136
TERMS = 40


def _point(value):
    return Q(value), Q(value)


def _plus(x, y):
    return x[0] + y[0], x[1] + y[1]


def _minus(x, y):
    return x[0] - y[1], x[1] - y[0]


def _times(x, y):
    products = [a * b for a in x for b in y]
    return min(products), max(products)


def _scale(x, positive):
    return x[0] * positive, x[1] * positive


def _outward(x):
    return Q((x[0] * GRID) // 1, GRID), Q(ceil(x[1] * GRID), GRID)


def _encode(x):
    return [str(x[0]), str(x[1])]


def _unit_log(value):
    """Log on [1,2] via the positive atanh series and a geometric remainder."""
    t = (value - 1) / (value + 1)
    power = t
    partial = Q(0)
    for j in range(TERMS):
        partial += 2 * power / (2 * j + 1)
        power *= t * t
    remainder = 2 * power / ((2 * TERMS + 1) * (1 - t * t))
    return partial, partial + remainder


@lru_cache(maxsize=1)
def _log_two():
    return _unit_log(Q(2))


@lru_cache(maxsize=LIMIT)
def _log(n):
    shift = n.bit_length() - 1
    unit = _unit_log(Q(n, 1 << shift))
    return _outward(_plus(unit, _scale(_log_two(), shift)))


@lru_cache(maxsize=1)
def _gamma():
    # H_N = psi(N) + 1/N + gamma. For positive real N the omitted
    # digamma remainder is bounded by its first term, with that term's sign.
    n = 64
    harmonic = sum(Q(1, k) for k in range(1, n + 1))
    bernoulli = (Q(1, 6), Q(-1, 30), Q(1, 42), Q(-1, 30),
                 Q(5, 66), Q(-691, 2730), Q(7, 6), Q(-3617, 510))
    approx = harmonic - Q(1, 2 * n)
    for k, coefficient in enumerate(bernoulli, 1):
        approx += coefficient / (2 * k * n ** (2 * k))
    error = Q(43867, 798 * 18 * n ** 18)
    return _outward(_minus((approx, approx + error), _log(n)))


def _enumerate(limit):
    """Generate supported integer events prime by prime."""
    result = []
    for p in range(2, limit + 1):
        if any(p % d == 0 for d in range(2, isqrt(p) + 1)):
            continue
        power = p
        while power <= limit:
            result.append([power, p])
            power *= p
    return sorted(result)


def _scan(limit):
    """Independent replay by stripping the smallest divisor of every n."""
    result = []
    for n in range(2, limit + 1):
        factor = next(p for p in range(2, n + 1) if n % p == 0)
        rest = n
        while rest % factor == 0:
            rest //= factor
        if rest == 1:
            result.append([n, factor])
    return result


def _primitive(x, a, b):
    # D = A - log(x). A primitive of (D - B/x)^2 is
    # x*(D^2 + 2*D + 2) + B*D^2 - B^2/x.
    d = _minus(a, _log(x))
    square = _times(d, d)
    linear = _plus(_scale(d, 2), _point(2))
    main = _plus(_scale(_plus(square, linear), x), _times(b, square))
    return _minus(main, _scale(_times(b, b), Q(1, x)))


def _moment_primitive(x, a, b):
    # On a positive cell the moment density is (A-log x)/x - B/xÂ².
    d = _minus(a, _log(x))
    return _minus(_scale(b, Q(1, x)), _scale(_times(d, d), Q(1, 2)))


def _cell(left, right, a, b, primitive):
    # G(x)=x(Aâˆ’log x)âˆ’B is strictly concave on this complete cell.
    signs = [_minus(_scale(_minus(a, _log(x)), x), b) for x in (left, right)]
    if min(s[0] for s in signs) <= 0:
        raise ValueError("unresolved positive-part cell")
    mass = _minus(primitive(right, a, b), primitive(left, a, b))
    if mass[1] < 0:
        raise ValueError("inconsistent ramp integral enclosure")
    mass = _outward((max(mass[0], Q(0)), mass[1]))
    return {"left": left, "right": right, "endpointG": [_encode(s) for s in signs],
            "mass": _encode(mass)}, mass


def _validate(goal):
    if type(goal) is not dict or goal.keys() != {"kind", "lower", "upper"}:
        raise ValueError("literal ramp goal fields")
    left, right = goal["lower"], goal["upper"]
    if (goal["kind"] not in ("literal-ramp-energy", "literal-ramp-moment") or
            type(left) is not int or
            type(right) is not int or not 1 <= left < right <= LIMIT):
        raise ValueError(f"integer window within [1,{LIMIT}] required")
    primitive = _primitive if goal["kind"] == "literal-ramp-energy" else _moment_primitive
    return left, right, primitive


def _header(left, right, events, cells):
    return {"pin": PIN, "source": SOURCE, "window": [left, right],
            "events": events, "gamma": _encode(_gamma()), "cells": cells}


def _breakpoints(left, right, events):
    return [left] + [n for n, _ in events if left < n < right] + [right]


def propose(goal):
    left, right, primitive = _validate(goal)
    events = _enumerate(right)
    knots = _breakpoints(left, right, events)
    a, b = _plus(_point(1), _gamma()), _point(0)
    cursor = 0
    cells = []
    for start, end in zip(knots, knots[1:]):
        while cursor < len(events) and events[cursor][0] <= start:
            n, p = events[cursor]
            a = _plus(a, _scale(_log(p), Q(1, n)))
            b = _plus(b, _log(p))
            cursor += 1
        cells.append(_cell(start, end, a, b, primitive)[0])
    return _header(left, right, events, cells)


def _match(actual, expected):
    if type(actual) is not type(expected):
        return False
    if type(expected) is dict:
        return actual.keys() == expected.keys() and all(
            _match(actual[key], item) for key, item in expected.items())
    if type(expected) is list:
        return len(actual) == len(expected) and all(
            _match(a, b) for a, b in zip(actual, expected))
    return actual == expected


def verify(goal, cert):
    left, right, primitive = _validate(goal)
    events = _scan(right)
    knots = _breakpoints(left, right, events)
    cells = []
    total = _point(0)
    a = [1 + value for value in _gamma()]
    b = [Q(0), Q(0)]
    for n, p in events:
        for i, endpoint in enumerate(_log(p)):
            a[i] += endpoint / n
            b[i] += endpoint
    active_count = len(events)
    for k in range(len(knots) - 2, -1, -1):
        start, end = knots[k:k + 2]
        while active_count and events[active_count - 1][0] > start:
            n, p = events[active_count - 1]
            # Remove the exact contribution from each matching endpoint.
            for i, endpoint in enumerate(_log(p)):
                a[i] -= endpoint / n
                b[i] -= endpoint
            active_count -= 1
        packet, mass = _cell(start, end, a, b, primitive)
        cells.append(packet)
        total = _plus(total, mass)
    cells.reverse()
    if not _match(cert, _header(left, right, events, cells)):
        raise ValueError("literal ramp certificate mismatch")
    result = {"kind": goal["kind"], "status": "established",
            "interval": _encode(total), "window": [left, right], "cells": len(cells),
            "primePowers": len(events), "source": SOURCE,
            "canonicalPowerWindow": right ** 2 == left ** 3}
    if goal["kind"] == "literal-ramp-moment":
        result["density"] = "dx/x^2"
    return result


def samples():
    return [{"kind": "literal-ramp-energy", "lower": left, "upper": right}
            for left, right in ((4, 8), (9, 27), (16, 64))]
