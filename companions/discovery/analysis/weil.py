"""Bounded power-source energy and conditional canonical Weil directions.

The public verifier takes the caller's independent goal. Rational values use
reduced strings. Three-tuples encode coefficients in ascending powers of b.
"""

import hashlib
import json
import re
from fractions import Fraction as Q
from math import ceil, comb


PIN = "f6471f0e2027e2aaaca1315e0768826ee01e5840"
MAX_CUTOFF = 12
MAX_BITS = 192
MAX_ROOT_DEGREE = 64
MAX_EXPONENT_NUMERATOR = 96
ZERO = (Q(0), Q(0), Q(0))


def _require(condition, reason):
    if not condition:
        raise ValueError(reason)


def _fields(packet, names):
    _require(type(packet) is dict and packet.keys() == set(names), "wrong object fields")


def _rational(raw):
    _require(type(raw) is str and len(raw) <= 32 and
             re.fullmatch(r"-?[0-9]+(?:/[1-9][0-9]*)?", raw), "rational string required")
    value = Q(raw)
    _require(str(value) == raw, "noncanonical rational")
    _require(max(abs(value.numerator).bit_length(), value.denominator.bit_length()) <= 48,
             "48-bit rational cap")
    return value


def _list(raw, count):
    _require(type(raw) is list and len(raw) == count, "wrong vector shape")
    return raw


def _interval(raw):
    lo, hi = map(_rational, _list(raw, 2))
    _require(lo <= hi, "reversed interval")
    return lo, hi


def _strings(row):
    return [str(value) for value in row]


def _digest(goal):
    encoded = json.dumps(goal, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(encoded).hexdigest()


def _same(actual, expected):
    # Also distinguish boolean, integer and float fields in untrusted JSON.
    if type(actual) is not type(expected):
        return False
    if type(expected) is dict:
        return actual.keys() == expected.keys() and all(
            _same(actual[key], value) for key, value in expected.items())
    if type(expected) is list:
        return len(actual) == len(expected) and all(
            _same(item, value) for item, value in zip(actual, expected))
    return actual == expected


def _power_inputs(goal):
    _fields(goal, ("kind", "p", "L", "a", "Y", "bits"))
    p, length, growth, base = (_rational(goal[key]) for key in ("p", "L", "a", "Y"))
    bits = goal["bits"]
    _require(type(bits) is int and 8 <= bits <= MAX_BITS, "invalid dyadic precision")
    _require(p > 0 and growth > 0 and length >= 1 and base >= 1, "power-source domain")
    _require(base.numerator.bit_length() <= 32, "power base too large")
    powers = (p * growth, p * growth * length)
    for exponent in powers:
        _require(exponent.numerator <= MAX_EXPONENT_NUMERATOR and
                 exponent.denominator <= MAX_ROOT_DEGREE, "power outside arithmetic profile")
    return base, powers, bits


def _floor_root(base, exponent, bits):
    """Floor 2^bits * base^exponent by integer bisection."""
    m, n = exponent.numerator, exponent.denominator
    integer = ((base.numerator ** m) << (bits * n)) // base.denominator ** m
    lo = 0
    hi = 1 << ((integer.bit_length() + n - 1) // n)
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if mid ** n <= integer:
            lo = mid
        else:
            hi = mid
    return str(lo)


def _check_power(goal, certificate):
    base, powers, bits = _power_inputs(goal)
    _fields(certificate, ("pin", "goalHash", "floors"))
    _require(certificate["pin"] == PIN and certificate["goalHash"] == _digest(goal),
             "power-source binding mismatch")
    boxes = []
    scale = 1 << bits
    for raw, exponent in zip(_list(certificate["floors"], 2), powers):
        _require(type(raw) is str and len(raw) <= 1024 and re.fullmatch(r"[1-9][0-9]*", raw),
                 "invalid root floor")
        k = int(raw)
        n = exponent.denominator
        radicand = base ** exponent.numerator
        left, right = Q(k, scale), Q(k + 1, scale)
        lower_power = left ** n
        _require(lower_power <= radicand < right ** n, "incorrect dyadic power witness")
        boxes.append((left, left if lower_power == radicand else right))
    first, last = boxes
    if powers[0] == powers[1]:
        bounds = (Q(0), Q(0))
    else:
        bounds = (max(Q(0), last[0] - first[1]) / powers[0],
                  (last[1] - first[0]) / powers[0])
    return {"kind": "power-energy", "status": "established", "interval": _strings(bounds),
            "exact": bounds[0] == bounds[1], "source": "x^(1/2+a)"}


def _atan_inverse_bounds(q, pairs):
    """Alternating-series lower and upper bounds at 1/q."""
    lower = sum(Q((-1) ** i, (2 * i + 1) * q ** (2 * i + 1)) for i in range(2 * pairs))
    return lower, lower + Q(1, (4 * pairs + 1) * q ** (4 * pairs + 1))


def _physical_parameter(aperture):
    # Machin: π = 16 atan(1/5) − 4 atan(1/239). Round out once.
    left, right = _atan_inverse_bounds(5, 16), _atan_inverse_bounds(239, 5)
    pi_lo, pi_hi = 16 * left[0] - 4 * right[1], 16 * left[1] - 4 * right[0]
    lo, hi = (aperture / (4 * pi_hi)) ** 2, (aperture / (4 * pi_lo)) ** 2
    scale = 1 << 128
    return Q((lo * scale) // 1, scale), Q(ceil(hi * scale), scale)


def _weil_inputs(goal):
    _fields(goal, ("kind", "aperture", "parity", "seed", "shift", "archScalar",
                   "archDiagonal", "primeDiagonal", "archModes", "primeModes"))
    aperture = _rational(goal["aperture"])
    cutoff = ceil(aperture / 4)
    parity = goal["parity"]
    _require(parity in ("even", "odd") and 0 < cutoff <= MAX_CUTOFF,
             "unsupported parity or aperture")
    seed = list(map(_rational, _list(goal["seed"], cutoff + 1)))
    sign = 1 if parity == "even" else -1
    _require(any(seed) and (sign == 1 or seed[0] == 0), "invalid seed or parity origin")
    y = {i: seed[abs(i)] * (sign if i < 0 else 1) for i in range(-cutoff, cutoff + 1)}
    # The four specified moments and the four forced by parity are checked.
    for order in range(8):
        _require(sum(i ** order * value for i, value in y.items()) == 0,
                 "seed moment obstruction")
    boxes = {"archScalar": _interval(goal["archScalar"])}
    for name in ("archDiagonal", "primeDiagonal", "archModes", "primeModes"):
        count = cutoff + 1 if name.endswith("Diagonal") else cutoff
        boxes[name] = [_interval(item) for item in _list(goal[name], count)]
    return aperture, y, boxes, _rational(goal["shift"])


def _plus(a, b):
    return tuple(x + y for x, y in zip(a, b))


def _times(c, a):
    return tuple(c * x for x in a)


def _product(a, b):
    """Product of two affine seed-coordinate expressions."""
    return a[0] * b[0], a[0] * b[1] + a[1] * b[0], a[1] * b[1]


def _toeplitz_weights(y):
    # The full matrix is pole minus Archimedean minus prime. The two
    # subtracted mode channels therefore have direction weights 2 u_i (Tu)_i.
    u = {i: (value * i * i, value) for i, value in y.items()}
    cutoff = max(y)
    modes, diagonal = [], []
    for i in range(cutoff + 1):
        diagonal.append(_times(-1 if i == 0 else -2, _product(u[i], u[i])))
        if i:
            action = tuple(sum(row[j] / (i - k) for k, row in u.items() if k != i)
                           for j in range(2))
            # T flips parity. Mode primitive is odd, hence ±i give equal terms.
            modes.append(_times(4, _product(u[i], action)))
    return diagonal, modes


def _pair_weights(y):
    """Independent expansion of the dense form on the full centered axis."""
    cutoff = max(y)
    diagonal = [ZERO] * (cutoff + 1)
    modes = [ZERO] * (cutoff + 1)
    entries = [(i, yi) for i, yi in y.items() if yi]
    for row, (i, yi) in enumerate(entries):
        diagonal[abs(i)] = _plus(diagonal[abs(i)], _times(-yi * yi, (i**4, 2*i*i, 1)))
        for j, yj in entries[:row]:
            # The mode difference and index difference both reverse sign
            # when interchanging i and j, so both off-diagonal terms agree.
            product = _times(2 * yi * yj, (i * i * j * j, i * i + j * j, 1))
            for index, factor in ((i, 1), (j, -1)):
                if index:
                    fraction = Q(factor if index > 0 else -factor, i - j)
                    modes[abs(index)] = _plus(modes[abs(index)], _times(fraction, product))
    return diagonal, modes[1:]


def _weil_certificate(goal, weights):
    diagonal, modes = weights
    return {"pin": PIN, "goalHash": _digest(goal),
            "diagonalWeights": [_strings(row) for row in diagonal],
            "modeWeights": [_strings(row) for row in modes]}


def _add(a, b):
    return a[0] + b[0], a[1] + b[1]


def _multiply(a, b):
    products = [x * y for x in a for y in b]
    return min(products), max(products)


def _evaluate(coefficients, b):
    bound = (Q(0), Q(0))
    for term in reversed(coefficients):
        bound = _add(_multiply(b, bound), (term, term))
    return bound


def _check_weil(goal, certificate):
    aperture, y, channels, shift = _weil_inputs(goal)
    diagonal, modes = _pair_weights(y)
    _require(_same(certificate, _weil_certificate(goal, (diagonal, modes))),
             "direction certificate mismatch")
    b = _physical_parameter(aperture)
    # Pole amplitudes are proportional to M0(y), M1(y). Both are exactly zero.
    norm = tuple(-sum(row[j] for row in diagonal) for j in range(3))
    physical = _evaluate(norm, b)
    _require(physical[0] > 0, "positive norm required")
    total = _multiply(physical, _add(_times(-1, channels["archScalar"][::-1]),
                                     (-shift, -shift)))
    for rows, names in ((diagonal, ("archDiagonal", "primeDiagonal")),
                        (modes, ("archModes", "primeModes"))):
        for i, row in enumerate(rows):
            weight = _evaluate(row, b)
            for name in names:
                total = _add(total, _multiply(weight, channels[name][i]))
    sign = "negative" if total[1] < 0 else "positive" if total[0] > 0 else "unresolved"
    return {"kind": "weil-direction", "status": "conditional", "interval": _strings(total),
            "sign": sign, "physicalNormSquared": _strings(physical),
            "premises": ["supplied reduced archimedean diagonal, scalar and mode enclosures",
                         "supplied complete prime diagonal and mode enclosures"],
            "claim": "u^T (H - shift I) u", "cutoff": max(y)}


def propose(goal):
    _require(type(goal) is dict, "goal must be an object")
    if goal.get("kind") == "power-energy":
        base, exponents, bits = _power_inputs(goal)
        return {"pin": PIN, "goalHash": _digest(goal),
                "floors": [_floor_root(base, exp, bits) for exp in exponents]}
    if goal.get("kind") == "weil-direction":
        _, y, _, _ = _weil_inputs(goal)
        return _weil_certificate(goal, _toeplitz_weights(y))
    raise ValueError("unsupported Weil or energy goal")


def verify(goal, cert):
    _require(type(goal) is dict, "goal must be an object")
    if goal.get("kind") == "power-energy":
        return _check_power(goal, cert)
    if goal.get("kind") == "weil-direction":
        return _check_weil(goal, cert)
    raise ValueError("unsupported Weil or energy goal")


def _example_direction(cutoff, parity):
    seed = [(-1) ** (i + cutoff) * comb(2 * cutoff, i + cutoff) *
            (1 if parity == "even" else i) for i in range(cutoff + 1)]
    # Synthetic intervals exercise the arithmetic. They are not source data.
    return {"kind": "weil-direction", "aperture": str(4 * cutoff - 3),
            "parity": parity, "seed": _strings(seed), "shift": "0",
            "archScalar": ["-1/10", "1/10"],
            "archDiagonal": [["1", "2"] for _ in seed],
            "primeDiagonal": [["0", "1/10"] for _ in seed],
            "archModes": [["0", "1/100"] for _ in range(cutoff)],
            "primeModes": [["-1/100", "0"] for _ in range(cutoff)]}


def samples():
    return [{"kind": "power-energy", "p": p, "L": "3/2", "a": "1/2",
             "Y": "16", "bits": 80} for p in ("1", "2", "3/2")] + [
        _example_direction(4, "even"), _example_direction(5, "odd")]
