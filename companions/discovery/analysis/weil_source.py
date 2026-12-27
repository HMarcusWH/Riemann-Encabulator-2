"""Checked source enclosures for the finite centered Weil matrix at L=49/4.

The source formula, aperture, index order and coefficient metric are fixed by
this profile. All endpoints are outward-rounded integers on a common dyadic
grid. Replay reconstructs the source with no caller-supplied intervals.
"""
from array import array
from dataclasses import dataclass
from fractions import Fraction as Q
from functools import lru_cache
from hashlib import sha256
from math import factorial, isqrt

PIN = "f6471f0e2027e2aaaca1315e0768826ee01e5840"
FORMULA = "Zeta23.CCM.canonicalSourceMatrix/direct-4.4"
K = 4
APERTURE = Q(49, 4)
SCALE = 1 << 180
_SCALE_BITS = SCALE.bit_length() - 1
INDICES = tuple(range(-K, K + 1))

BERNOULLI = (
    Q(1, 6), Q(-1, 30), Q(1, 42), Q(-1, 30), Q(5, 66),
    Q(-691, 2730), Q(7, 6), Q(-3617, 510), Q(43867, 798), Q(-174611, 330),
)


def _require(condition, reason):
    if not condition:
        raise ValueError(reason)


@dataclass(frozen=True, slots=True)
class Interval:
    """Closed interval with endpoints in units of 2^-180."""

    lo: int
    hi: int

    def __neg__(self):
        return Interval(-self.hi, -self.lo)

    def __add__(self, value):
        other = _interval(value)
        return Interval(self.lo + other.lo, self.hi + other.hi)

    __radd__ = __add__

    def __sub__(self, value):
        return self + (-_interval(value))

    def __rsub__(self, value):
        return _interval(value) + (-self)

    def __mul__(self, value):
        other = _interval(value)
        a, b, c, d = self.lo, self.hi, other.lo, other.hi
        # Only when both operands straddle zero are all four products needed.
        if a >= 0:
            lo = a*c if c >= 0 else b*c
            hi = b*d if d >= 0 else a*d
        elif b <= 0:
            lo = a*d if d >= 0 else b*d
            hi = b*c if c >= 0 else a*c
        elif c >= 0:
            lo, hi = a*d, b*d
        elif d <= 0:
            lo, hi = b*c, a*c
        else:
            lo, hi = min(a*d, b*c), max(a*c, b*d)
        return Interval(lo >> _SCALE_BITS, -((-hi) >> _SCALE_BITS))

    __rmul__ = __mul__

    def __truediv__(self, value):
        other = _interval(value)
        _require(other.lo > 0, "source division requires positive lower bound")
        return self * Interval(SCALE * SCALE // other.hi,
                               -(-SCALE * SCALE // other.lo))

    def __rtruediv__(self, value):
        return _interval(value) / self

    def endpoints(self):
        return Q(self.lo, SCALE), Q(self.hi, SCALE)

    def expand(self, radius):
        _require(radius >= 0, "negative source remainder")
        padding = -((-radius * SCALE) // 1)
        return Interval(self.lo - padding, self.hi + padding)


def _interval(value):
    if isinstance(value, Interval):
        return value
    _require(type(value) in (int, Q), "expected exact source scalar")
    return Interval((value * SCALE) // 1, -((-value * SCALE) // 1))


def _atan(x, terms):
    _require(0 <= x <= 1, "arctangent argument outside series domain")
    partial = sum((-1)**k * x**(2*k+1) / (2*k+1) for k in range(terms))
    return _interval(partial).expand(x**(2*terms+1) / (2*terms+1))


PI = 16 * _atan(Q(1, 5), 44) - 4 * _atan(Q(1, 239), 14)


def _exp_half():
    x = APERTURE / 2
    terms = 112
    tail = x**terms / factorial(terms) / (1 - x / (terms + 1))
    return _interval(sum(x**k / factorial(k) for k in range(terms))).expand(tail)


EXP_HALF = _exp_half()
EXP_APERTURE = EXP_HALF * EXP_HALF


_LOG_COEFFICIENTS = tuple((SCALE // d, -(-SCALE // d)) for d in range(119, 0, -2))
_LOG_TAIL = Q(2, 121 * 3**121) * Q(9, 8)


def _log_small(x):
    """Enclose 2 atanh(x) using 60 terms and a geometric tail."""
    _require(0 <= x <= Q(1, 3), "logarithm argument outside series domain")
    z = _interval(x)
    square = z * z
    lo = hi = 0
    for lower, upper in _LOG_COEFFICIENTS:
        lo = lower + ((lo * square.lo) >> _SCALE_BITS)
        hi = upper - ((-hi * square.hi) >> _SCALE_BITS)
    return (2 * z * Interval(lo, hi)).expand(_LOG_TAIL)


LOG_TWO = _log_small(Q(1, 3))


def _log_q(value):
    if type(value) is int and value > 0:
        exponent = value.bit_length() - 1
        power = 1 << exponent
        return exponent * LOG_TWO + _log_small(Q(value - power, value + power))
    x = Q(value)
    _require(x > 0, "nonpositive logarithm argument")
    exponent = x.numerator.bit_length() - x.denominator.bit_length()
    unit = x / Q(2)**exponent
    if unit < 1:
        unit *= 2
        exponent -= 1
    return exponent * LOG_TWO + _log_small((unit - 1) / (unit + 1))


def _log_i(value):
    lo, hi = value.endpoints()
    return Interval(_log_q(lo).lo, _log_q(hi).hi)


def _sqrt(n):
    radicand = n * SCALE * SCALE
    lower = isqrt(radicand)
    return Interval(lower, lower + (lower * lower != radicand))


COS_TAIL = Q(7**90, factorial(90))
SIN_TAIL = Q(7**91, factorial(91))
TRIG_DIVISORS = tuple(
    (2*j*(2*j-1), 2*j*(2*j+1)) for j in range(44, 0, -1)
)


def _trig_horner_step(lo, hi, square, divisor):
    # The square interval is nonnegative. Select the extreme products before
    # rounding. Successive floors (or ceilings) by positive integers equal
    # a single floor (or ceiling) by their product.
    bottom = lo * (square.hi if lo < 0 else square.lo)
    top = hi * (square.lo if hi < 0 else square.hi)
    # Strip the dyadic scale before division. Python right shifts round
    # toward minus infinity even for negative endpoints.
    return (SCALE + (-top >> _SCALE_BITS) // divisor,
            SCALE - (bottom >> _SCALE_BITS) // divisor)


def _trig(theta):
    # Taylor polynomials through degrees 88 and 89, with bounded derivatives.
    _require(0 <= theta.lo <= theta.hi <= 7*SCALE, "angle outside Taylor domain")
    square = theta * theta
    cos_lo = cos_hi = sin_lo = sin_hi = SCALE
    for dc, ds in TRIG_DIVISORS:
        cos_lo, cos_hi = _trig_horner_step(cos_lo, cos_hi, square, dc)
        sin_lo, sin_hi = _trig_horner_step(sin_lo, sin_hi, square, ds)
    cosine = Interval(cos_lo, cos_hi)
    sine = Interval(sin_lo, sin_hi)
    return cosine.expand(COS_TAIL), (sine * theta).expand(SIN_TAIL)


def _prime_events(limit):
    """Generate powers of sieved primes and check coverage by least factors."""
    least_factor = array("I")
    _require(0 <= limit < (1 << (8 * least_factor.itemsize)), "least-factor index width")
    primes = bytearray(b"\1") * (limit + 1)
    for p in range(2, isqrt(limit)+1):
        if primes[p]:
            primes[p*p::p] = bytes(1 + (limit - p*p)//p)
    events = []
    for p in range(2, limit+1):
        if primes[p]:
            n, exponent = p, 1
            while n <= limit:
                events.append((n, p, exponent))
                n *= p
                exponent += 1
    events.sort()

    least_factor.extend(range(limit + 1))
    for p in range(2, isqrt(limit)+1):
        if least_factor[p] == p:
            for n in range(p*p, limit+1, p):
                if least_factor[n] == n:
                    least_factor[n] = p
    position = 0
    for n in range(2, limit+1):
        p, rest, exponent = least_factor[n], n, 0
        while rest % p == 0:
            rest //= p
            exponent += 1
        if rest == 1:
            _require(position < len(events) and events[position] == (n, p, exponent),
                     "prime-power event coverage mismatch")
            position += 1
    _require(position == len(events), "prime-power event coverage mismatch")
    return events


def _prime():
    cutoff = EXP_APERTURE.lo // SCALE
    _require(cutoff == EXP_APERTURE.hi // SCALE == 208981, "unresolved source cutoff")
    events = _prime_events(cutoff)
    transcript = sha256()
    primes = 0
    diagonal, modes = [_interval(0)] * (K+1), [_interval(0)] * K
    logs = {}
    twice_pi = 2 * PI
    inverse_aperture = _interval(1) / APERTURE
    for value, prime, exponent in events:
        transcript.update(f"{value} {prime} {exponent}\n".encode("ascii"))
        primes += exponent == 1
        if prime not in logs:
            log_prime = _log_q(prime)
            if prime * prime <= cutoff:
                logs[prime] = log_prime
        else:
            log_prime = logs[prime]
        position = (exponent * log_prime) * inverse_aperture
        _require(0 < position.lo <= position.hi < SCALE, "event outside aperture")
        weight = log_prime / _sqrt(value)
        cosine, sine = _trig(twice_pi * position)
        diag_weight = 2 * (1 - position) * weight
        diagonal[0] += diag_weight
        c, s = cosine, sine
        for index in range(K):
            diagonal[index+1] += diag_weight * c
            modes[index] += weight * s
            if index + 1 < K:
                c, s = c*cosine - s*sine, c*sine + s*cosine
    ledger = {"cutoff": cutoff, "events": len(events), "primes": primes,
              "events_sha256": transcript.hexdigest()}
    return diagonal, [x/PI for x in modes], ledger


def _gamma():
    # Euler-Maclaurin for the harmonic sum followed by its defining limit.
    n = 256
    harmonic = sum(Q(1, j) for j in range(1, n+1))
    corrections = [b / (2*j*n**(2*j)) for j, b in enumerate(BERNOULLI, 1)]
    center = _interval(harmonic - Q(1, 2*n) + sum(corrections)) - _log_q(n)
    return center.expand(abs(corrections[-1]))


def _power_sum(start, exponent):
    # Euler-Maclaurin sums the half-line series. The integral of the
    # last derivative majorizes the omitted periodic Bernoulli term.
    value = start**(1-exponent) / (2*(exponent-1)) + start**(-exponent) / 2
    for j, coefficient in enumerate(BERNOULLI, 1):
        m = 2*j - 1
        term = (coefficient * 2**m * factorial(exponent+m-1)
                / (factorial(m+1)*factorial(exponent-1)*start**(exponent+m)))
        value += term
    return _interval(value).expand(abs(term))


def _arch_correction():
    # Substitute u=exp(-x/2) in the corrected regularized integral.
    u = 1 / EXP_HALF
    lo, hi = u.endpoints()
    angle = Interval(_atan(lo, 14).lo, _atan(hi, 14).hi)
    return LOG_TWO/2 + PI/4 - _log_i(1+u) + _log_i(1+u*u)/2 - angle


def _arch(head_terms=160):
    _require(head_terms in (160, 224), "unsupported Archimedean tail start")
    start = Q(1, 2) + 2*head_terms
    tail_terms = 12
    tails = {k: _power_sum(start, k) for k in range(2, 2*tail_terms+2)}
    scalar = (2 * _arch_correction() + _gamma() + _log_i(4*PI)
              - _log_i((EXP_APERTURE+1)/(EXP_APERTURE-1)))
    diagonal, modes = [], []
    for mode in range(K+1):
        frequency = 2 * mode * PI / APERTURE
        _require(0 <= frequency.lo <= frequency.hi < 3*SCALE, "frequency outside tail domain")
        square = frequency * frequency
        sine_integral = weighted_cosine = regularized_cosine = _interval(0)
        exponential = 1 / EXP_HALF
        ratio = 1 / (EXP_APERTURE*EXP_APERTURE)
        for j in range(head_terms):
            rate = Q(1, 2)+2*j
            den = rate*rate + square
            sine_integral += frequency * (1-exponential) / den
            weighted_cosine += ((1-exponential) * (rate*rate-square) / (den*den)
                                - APERTURE*rate*exponential/den)
            regularized_cosine -= square * (1-exponential) / (rate*den)
            exponential *= ratio
        power = _interval(1)
        for j in range(tail_terms):
            sine_integral += frequency * power * tails[2*j+2]
            weighted_cosine += (2*j+1) * power * tails[2*j+2]
            regularized_cosine -= square * power * tails[2*j+3]
            power *= -square
        rho = 9/start**2
        remainder = (10 * (2*tail_terms+1) * rho**tail_terms / (1-rho)**2
                     * (1/start**2 + 1/(2*start)) + Q(1, 2**990))
        sine_integral = sine_integral.expand(remainder)
        weighted_cosine = weighted_cosine.expand(remainder)
        regularized_cosine = regularized_cosine.expand(remainder)
        diagonal.append(2 * (regularized_cosine - weighted_cosine/APERTURE))
        if mode:
            modes.append(sine_integral/PI)
    return diagonal, modes, scalar


def _overlap(x, y):
    _require(max(x.lo, y.lo) <= min(x.hi, y.hi), "inconsistent Archimedean derivations")
    # Keep the original N=160 proof width after checking a second split at 224.
    return x


def _compute_source():
    prime_diagonal, prime_modes, ledger = _prime()
    diagonal, modes, scalar = _arch(160)
    alternative_diagonal, alternative_modes, alternative_scalar = _arch(224)
    channels = {
        "primeDiagonal": tuple(prime_diagonal),
        "primeModes": tuple(prime_modes),
        "archDiagonal": tuple(_overlap(a, b) for a, b in
                              zip(diagonal, alternative_diagonal, strict=True)),
        "archModes": tuple(_overlap(a, b) for a, b in zip(modes, alternative_modes, strict=True)),
        "archScalar": (_overlap(scalar, alternative_scalar),),
    }
    return channels, ledger


_rebuild = lru_cache(maxsize=1)(_compute_source)


def _matrix(channels):
    kappa = 16 * PI * PI
    constant = 8 * APERTURE * (EXP_HALF + 1/EXP_HALF - 2)

    def mode(i):
        if i == 0:
            return _interval(0)
        index = abs(i) - 1
        return (channels["archModes"][index] + channels["primeModes"][index]) * (1 if i > 0 else -1)

    def entry(i, j):
        diagonal_i = APERTURE**2 + kappa * i*i
        diagonal_j = APERTURE**2 + kappa * j*j
        pole = constant * (APERTURE**2 - kappa*i*j) / (diagonal_i*diagonal_j)
        if i == j:
            return (pole - channels["archScalar"][0] - channels["primeDiagonal"][abs(i)]
                    - channels["archDiagonal"][abs(i)])
        return pole - (mode(i) - mode(j)) * Q(1, j-i)

    matrix = [[entry(i, j) for j in INDICES] for i in INDICES]
    n = len(INDICES)
    for i in range(n):
        for j in range(n):
            _require(matrix[i][j] == matrix[j][i] == matrix[n-1-i][n-1-j], "matrix symmetry")
    return matrix


def _wire(x):
    return [str(endpoint) for endpoint in x.endpoints()]


def _validate_goal(goal):
    _require(type(goal) is dict and goal.keys() == {"kind", "aperture"}
             and goal["kind"] == "canonical-weil-source" and goal["aperture"] == "49/4",
             "expected fixed canonical-Weil source at aperture 49/4")


def _certificate(channels, ledger):
    return {
        "pin": PIN,
        "formula": FORMULA,
        "aperture": "49/4",
        "indices": list(INDICES),
        "exp_aperture": _wire(EXP_APERTURE),
        "ledger": dict(ledger),
        "channels": {key: [_wire(x) for x in values] for key, values in channels.items()},
    }


def _same_tree(actual, expected):
    if type(actual) is not type(expected):
        return False
    if isinstance(expected, dict):
        return actual.keys() == expected.keys() and all(
            _same_tree(actual[key], value) for key, value in expected.items()
        )
    if isinstance(expected, list):
        return len(actual) == len(expected) and all(
            _same_tree(x, y) for x, y in zip(actual, expected, strict=True)
        )
    return actual == expected


def propose(goal):
    """Export a compact transcript of the supported deterministic enclosure."""
    _validate_goal(goal)
    return _certificate(*_rebuild())


def _source_result(expected, channels):
    return {
        **expected,
        "kind": "canonical-weil-source",
        "status": "established",
        "scope": "finite source enclosure",
        "metric": "centered Euclidean",
        "matrix": [[_wire(x) for x in row] for row in _matrix(channels)],
    }


def verify(goal, cert):
    """Replay the finite source bounds and derive a full interval matrix."""
    _validate_goal(goal)
    channels, ledger = _rebuild()
    expected = _certificate(channels, ledger)
    _require(_same_tree(cert, expected), "canonical source transcript mismatch")
    return _source_result(expected, channels)


def samples():
    return [{"kind": "canonical-weil-source", "aperture": "49/4"}]
