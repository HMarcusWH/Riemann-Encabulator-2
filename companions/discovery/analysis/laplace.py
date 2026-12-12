"""Source-bound delayed Laplace jets and a causal Volterra certificate.

Use exact Gaussian rationals throughout.  The proposer uses factorial integrals
and a dense solve. Replay derives the Gram by a displacement recurrence and, for
the Volterra profile, derives observations directly from the residual equation.
"""

from dataclasses import dataclass
from fractions import Fraction as Q
from hashlib import sha256
import json
from math import comb, factorial, isqrt
import re


def _require(ok, reason):
    if not ok:
        raise ValueError(reason)


def _fields(obj, keys):
    _require(type(obj) is dict and set(obj) == set(keys), "unexpected wire fields")


def _integer(value, maximum):
    _require(type(value) is int and 0 <= value <= maximum, "integer outside profile")
    return value


def _number(value, digits=10):
    _require(type(value) is str and len(value) <= 2 * digits + 2
             and re.fullmatch(r"-?[0-9]+(?:/[0-9]+)?", value), "rational string required")
    top, _, bottom = value.partition("/")
    _require(len(top.lstrip("-")) <= digits and len(bottom) <= digits
             and bottom != "0" and (not bottom or bottom[0] != "0"), "invalid rational")
    q = Q(value)
    _require(str(q) == value, "rational must be in canonical lowest terms")
    return q


def _format(q):
    _require(max(abs(q.numerator).bit_length(), q.denominator.bit_length()) <= 10_000,
             "rational output exceeds profile capacity")
    return str(q)


@dataclass(frozen=True)
class _C:
    re: Q
    im: Q = Q(0)

    def __add__(self, other):
        return _C(self.re + other.re, self.im + other.im)

    def __sub__(self, other):
        return _C(self.re - other.re, self.im - other.im)

    def __mul__(self, other):
        return _C(self.re * other.re - self.im * other.im,
                  self.re * other.im + self.im * other.re)

    def scale(self, factor):
        return _C(self.re * factor, self.im * factor)

    def bar(self):
        return _C(self.re, -self.im)

    def norm_sq(self):
        return self.re ** 2 + self.im ** 2

    def __truediv__(self, other):
        _require(other != ZERO, "division by zero")
        return (self * other.bar()).scale(Q(1) / other.norm_sq())

    def power(self, n):
        result = ONE
        for _ in range(n):
            result = result * self
        return result

    def wire(self):
        return [_format(self.re), _format(self.im)]


ZERO, ONE = _C(Q(0)), _C(Q(1))


def _complex(value, digits=10):
    _require(type(value) is list and len(value) == 2, "expected [real,imaginary]")
    return _C(_number(value[0], digits), _number(value[1], digits))


def _right(value):
    z = _complex(value)
    _require(z.re > 0, "node and source rates require positive real part")
    return z


def _input(goal):
    _require(type(goal) is dict, "expected goal")
    kind = goal.get("kind")
    profiles = {"delayed-jets": ["modes"],
                "causal-neumann": ["gain", "decay", "amplitude", "q", "order"],
                "uncertain-jets": ["scaled_center", "scaled_columns", "radius"]}
    _require(type(kind) is str and kind in profiles, "unknown problem")
    extra = profiles[kind]
    _fields(goal, ["kind", "delay", "nodes", *extra])
    delay = _number(goal["delay"])
    _require(delay >= 0, "negative delay")
    groups = goal["nodes"]
    _require(type(groups) is list and 1 <= len(groups) <= 8, "invalid node count")
    seen = set()
    jets = []
    for node in groups:
        _fields(node, ["z", "multiplicity"])
        z = _right(node["z"])
        m = _integer(node["multiplicity"], 6)
        _require(m and z not in seen, "group each node exactly once with positive multiplicity")
        jets.extend((z, p) for p in range(m))
        seen.add(z)
    _require(len(jets) <= 8, "jet count exceeds profile")
    if kind == "uncertain-jets":
        columns = goal["scaled_columns"]
        _require(type(columns) is list and 1 <= len(columns) <= 8, "invalid uncertainty rank")
        radius = _number(goal["radius"])
        _require(radius >= 0, "negative observation radius")

        def recenter(raw):
            _require(type(raw) is list and len(raw) == len(jets), "invalid observation length")
            return _translate([_complex(v) for v in raw], jets, -delay)

        center = recenter(goal["scaled_center"])
        uncertainty = (center, [recenter(col) for col in columns], radius)
        return delay, jets, None, uncertainty
    if kind == "delayed-jets":
        modes = goal["modes"]
        _require(type(modes) is list and 1 <= len(modes) <= 8, "invalid mode count")
        terms = []
        for mode in modes:
            _fields(mode, ["coefficient", "rate", "degree"])
            terms.append((_complex(mode["coefficient"]), _right(mode["rate"]),
                          _integer(mode["degree"], 8)))
        return delay, jets, terms, None
    gain = _complex(goal["gain"])
    decay = _number(goal["decay"])
    amplitude = _complex(goal["amplitude"])
    q = _number(goal["q"])
    order = _integer(goal["order"], 12)
    _require(decay > 0 and 0 <= q < 1 and gain.norm_sq() <= (decay * q) ** 2,
             "missing strict contraction bound for this kernel")
    return delay, jets, None, (gain, decay, amplitude, q, order)


def _hash(goal):
    return sha256(json.dumps(goal, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def _integral(rate, degree):
    """Integral of s^degree exp(-rate*s) on the positive half-line."""
    return _C(Q(factorial(degree))) / rate.power(degree + 1)


def _observe(terms, jets):
    return [sum((a * _integral(rate + z, degree + p)
                 for a, rate, degree in terms), ZERO) for z, p in jets]


def _energy(terms):
    # Real integrals on each diagonal and conjugate pairs off it follow
    # directly from the amplitudes, decay rates and orders of the terms.
    moments = {}
    result = Q(0)
    for i, (a, u, p) in enumerate(terms):
        for j in range(i + 1):
            b, v, q = terms[j]
            weight = a.bar() * b
            if weight == ZERO:
                continue
            key = u.bar() + v, p + q
            if key not in moments:
                moments[key] = _integral(*key)
            contribution = (weight * moments[key]).re
            result += contribution if i == j else 2 * contribution
    _require(result >= 0, "invalid source energy")
    return result


def _translate(moments, jets, delay):
    # e^(z*T) * g_p, where g_p uses t^p exp(-zt) on [T,infinity).
    return [sum((moments[i - p + k].scale(comb(p, k) * delay ** (p - k))
                 for k in range(p + 1)), ZERO) for i, (_, p) in enumerate(jets)]


def _gram_replay(jets):
    # Integration by parts. A lower order always precedes its successor.
    matrix = []
    for i, (z, p) in enumerate(jets):
        row = []
        for j, (w, q) in enumerate(jets):
            numerator = ONE if p == q == 0 else ZERO
            if p:
                numerator += matrix[i - 1][j].scale(p)
            if q:
                numerator += row[j - 1].scale(q)
            row.append(numerator / (z + w.bar()))
        matrix.append(row)
    return matrix


def _solve(matrix, rhs):
    return _solve_many(matrix, [rhs])[0]


def _solve_many(matrix, right_sides):
    rows = [row + [rhs[i] for rhs in right_sides] for i, row in enumerate(matrix)]
    for k, row in enumerate(rows):
        pivot = row[k]
        _require(pivot != ZERO, "unsupported singular Gram")
        row[k:] = [a / pivot for a in row[k:]]
        for i, other in enumerate(rows):
            if i != k:
                multiplier = other[k]
                other[k:] = [a - multiplier * b for a, b in zip(other[k:], row[k:])]
    return [[row[len(matrix) + j] for row in rows] for j in range(len(right_sides))]


def _inner(left, right):
    return sum((a.bar() * b for a, b in zip(left, right)), ZERO)


def _penalty_sq(columns, radius, c):
    return radius ** 2 * sum(_inner(col, c).norm_sq() for col in columns)


def _upper_sqrt(value):
    """Dyadic upper bound, exact for dyadics representable on this grid."""
    scale = 2 ** 64
    units = isqrt(value.numerator * scale * scale // value.denominator)
    candidate = Q(units, scale)
    return candidate if candidate ** 2 == value else Q(units + 1, scale)


def _norm_sq(vector):
    return sum((entry.norm_sq() for entry in vector), Q(0))


def _apply(matrix, vector):
    return [sum((a * b for a, b in zip(row, vector, strict=True)), ZERO)
            for row in matrix]


def _least_norm_offset(matrix, linear):
    # Solve A v = -b in range(A), where A = L* G^-1 L and b = L* G^-1 h.
    # A has the same kernel as L, so b must lie in its range.
    basis = []
    for column in zip(*matrix):
        direction = list(column)
        for vector in basis:
            scale = _inner(vector, direction).scale(1 / _norm_sq(vector))
            direction = [value - v * scale for value, v in zip(direction, vector)]
        if _norm_sq(direction):
            basis.append(direction)
    if not basis:
        return [ZERO] * len(linear)
    images = [_apply(matrix, vector) for vector in basis]
    restricted = [[_inner(vector, image) for image in images] for vector in basis]
    weights = _solve(restricted, [ZERO - _inner(vector, linear) for vector in basis])
    return _apply(zip(*basis), weights)


def _active_offset(matrix, linear, radius):
    """Find a feasible offset by solving the shifted positive definite systems."""
    sq = _norm_sq(linear)
    norm = Q(isqrt(sq.numerator), isqrt(sq.denominator))
    if norm and norm * norm == sq:
        eigenvalue = _inner(linear, _apply(matrix, linear)).re / sq
        shift = norm / radius - eigenvalue
        offset = [entry.scale(-radius / norm) for entry in linear]
        if shift > 0 and all(m + v.scale(shift) + b == ZERO
                             for m, v, b in zip(_apply(matrix, offset), offset, linear)):
            return offset, shift

    def shifted(shift):
        rows = [list(row) for row in matrix]
        for i, row in enumerate(rows):
            row[i] += _C(shift)
        return rows, _solve(rows, [ZERO - entry for entry in linear])

    # ||(A + lambda I)^-1 b|| <= ||b||/lambda. Start with a power of two
    # that makes this bound no larger than radius.
    ratio = sq / radius**2
    exponent = ratio.numerator.bit_length() - ratio.denominator.bit_length()
    lo, hi = Q(0), Q(2)**((exponent + 2) // 2)
    _, offset = shifted(hi)
    grid = hi / 2**112
    mid = hi / 2
    for attempt in range(120):
        # At a feasible (offset, hi), the primal-dual gap before clipping
        # the lower bound is 2 hi (radius^2 - ||offset||^2).
        if 2 * hi * (radius**2 - _norm_sq(offset)) <= Q(1, 2**88):
            break
        rows, trial = shifted(mid)
        error = _norm_sq(trial) - radius**2
        if error <= 0:
            offset, hi = trial, mid
        else:
            lo = mid
        mid = (lo + hi) / 2
        if error > 0 and 8 <= attempt < 32:
            # The derivative is negative. Propose a grid point just above
            # the Newton iterate, retaining the bracket if it falls outside.
            slope = 2 * _inner(trial, _solve(rows, trial)).re
            if slope > 0:
                estimate = lo + error / slope
                rounded = (estimate // grid + 2) * grid
                if lo < rounded < hi:
                    mid = rounded
    return offset, hi


_DYADIC_GRID = 1 << 96
_PROJECTION_STEPS = 24


def _dyadic(value):
    """Round a complex candidate to the nearest grid point."""
    return _C(Q(round(value.re * _DYADIC_GRID), _DYADIC_GRID),
              Q(round(value.im * _DYADIC_GRID), _DYADIC_GRID))


def _dyadic_offset(matrix, linear, radius):
    """Bounded projected-gradient search. No convergence assumption enters replay."""
    trace = sum(row[i].re for i, row in enumerate(matrix))
    if not trace or not radius:
        return [ZERO] * len(linear)
    # For A = L* G^-1 L, the trace bounds the largest eigenvalue.
    # Quantize the affine map once to keep large exact inverses out of the loop.
    grid = _DYADIC_GRID

    def units(z):
        return round(z.re * grid / trace), round(z.im * grid / trace)

    rows = [[units(a) for a in row] for row in matrix]
    bias = [units(b) for b in linear]
    offset = [(0, 0)] * len(linear)
    for _ in range(_PROJECTION_STEPS):
        # Trial = grid^2 * (v - (A v + b) / trace), up to quantization.
        trial = []
        for row, (s, t), (x, y) in zip(rows, bias, offset):
            real, imag = (x - s) * grid, (y - t) * grid
            for (p, q), (u, v) in zip(row, offset):
                real -= p * u - q * v
                imag -= p * v + q * u
            trial.append((real, imag))
        # Project inward while returning to units of 1/grid. int truncates
        # each signed coordinate towards zero, so it cannot increase the norm.
        sq = sum(x * x + y * y for x, y in trial)
        ceiling = isqrt(sq)
        if ceiling**2 < sq:
            ceiling += 1
        scale = Q(1, grid)
        if ceiling:
            scale = min(scale, radius * grid / ceiling)
        updated = [(int(x * scale), int(y * scale)) for x, y in trial]
        if updated == offset:
            break
        offset = updated
    return [_C(Q(x, grid), Q(y, grid)) for x, y in offset]


def _robust_proposal(goal, params, gram, *, robust_search="exact"):
    center, columns, radius = params

    def score(direction, energy):
        cost = _upper_sqrt(_penalty_sq(columns, radius, direction))
        gain = _inner(direction, center).re - cost
        if gain <= 0 or energy <= 0:
            return Q(0), Q(0), [ZERO] * len(center)
        scale = gain / energy
        return gain * scale, cost * scale, [a.scale(scale) for a in direction]

    def receipt(candidate):
        bound, penalty, witness = candidate
        return {"source_sha256": _hash(goal), "witness": [v.wire() for v in witness],
                "penalty": _format(penalty), "lower_sq": _format(bound)}

    # Retain the old nominal ray so a new candidate cannot weaken the result.
    nominal = _solve(gram, center)
    nominal_energy = _inner(nominal, center).re
    best = score(nominal, nominal_energy)
    answer = receipt(best)

    def consider(candidate):
        nonlocal best, answer
        if candidate[0] <= best[0]:
            return
        try:
            wire = receipt(candidate)
        except ValueError:
            # An optional improvement may exceed the rational output cap.
            return
        best, answer = candidate, wire

    if radius > 0 and best[0] < nominal_energy:
        # Keep each coordinate phase aligned with the corresponding observation.
        for i, observation in enumerate(center):
            if observation != ZERO:
                coordinate = [ZERO] * len(center)
                coordinate[i] = observation
                consider(score(coordinate, observation.norm_sq() * gram[i][i].re))

        images = _solve_many(gram, columns)
        normal = [[_inner(col, image) for image in images] for col in columns]
        linear = [_inner(col, nominal) for col in columns]
        if robust_search == "dyadic":
            offset = _dyadic_offset(normal, linear, radius)
            _require(_norm_sq(offset) <= radius**2, "dyadic offset outside ball")
        else:
            offset = _least_norm_offset(normal, linear)
            shift = Q(0)
            if _norm_sq(offset) > radius**2:
                offset, shift = _active_offset(normal, linear, radius)
        witness = [a + b for a, b in zip(nominal, _apply(zip(*images), offset))]
        observed = [a + b for a, b in zip(center, _apply(zip(*columns), offset))]
        upper = _inner(witness, observed).re
        if robust_search == "dyadic":
            # A rounded trial need not be stationary. Keep its exact primal
            # coefficients and price the rounded dual independently.
            dual = [_dyadic(c) for c in witness]
            penalty = _upper_sqrt(_penalty_sq(columns, radius, dual))
            energy = _inner(dual, _apply(gram, dual)).re
            bound = max(Q(0), 2 * _inner(dual, center).re - 2 * penalty - energy)
            consider((bound, penalty, dual))
            if upper > nominal_energy:
                offset = [ZERO] * len(columns)
                witness, upper = nominal, nominal_energy
        else:
            # Stationarity implies L^* c = -shift*offset, so shift*rho^2
            # bounds the support penalty at any feasible offset.
            penalty = shift * radius**2
            if penalty**2 >= _penalty_sq(columns, radius, witness):
                bound = max(Q(0), 2 * _inner(witness, center).re - 2 * penalty - upper)
                consider((bound, penalty, witness))
    else:
        offset = [ZERO] * len(columns)
        witness, upper = nominal, nominal_energy
    try:
        primal = {"offset": [v.wire() for v in offset],
                  "coefficients": [v.wire() for v in witness], "upper_sq": _format(upper)}
    except ValueError:
        # Keep the independently checkable lower bound if the offset is too large to encode.
        return answer
    return dict(answer, primal=primal)


def _robust_check(goal, cert, params, jets):
    keys = ["source_sha256", "witness", "penalty", "lower_sq"]
    if type(cert) is dict and "primal" in cert:
        keys.append("primal")
    _fields(cert, keys)
    _require(cert["source_sha256"] == _hash(goal), "wrong source")
    center, columns, radius = params
    c = _vector(cert["witness"], len(jets))
    penalty = _number(cert["penalty"], 3072)
    _require(penalty >= 0 and penalty ** 2 >= _penalty_sq(columns, radius, c),
             "insufficient support function bound")
    gram = _gram_replay(jets)
    action = [sum((a * b for a, b in zip(row, c)), ZERO) for row in gram]
    energy = _inner(c, action)
    _require(energy.im == 0 and energy.re >= 0, "invalid witness energy")
    bound = max(Q(0), 2 * _inner(c, center).re - 2 * penalty - energy.re)
    _require(_number(cert["lower_sq"], 3072) == bound, "incorrect robust lower bound")
    result = {"kind": goal["kind"], "jets": len(jets), "lower_sq": _format(bound),
              "witness_energy_sq": _format(energy.re), "penalty": _format(penalty)}
    if "primal" in cert:
        trial = cert["primal"]
        _fields(trial, ["offset", "coefficients", "upper_sq"])
        offset = _vector(trial["offset"], len(columns))
        _require(sum((v.norm_sq() for v in offset), Q(0)) <= radius**2,
                 "trial outside uncertainty ellipsoid")
        observed = [h + sum((col[i] * v for col, v in zip(columns, offset)), ZERO)
                    for i, h in enumerate(center)]
        direction = _vector(trial["coefficients"], len(jets))
        _require([sum((a * b for a, b in zip(row, direction)), ZERO) for row in gram] == observed,
                 "trial has incorrect moments")
        upper = _inner(direction, observed)
        _require(upper.im == 0 and upper.re >= bound
                 and upper.re == _number(trial["upper_sq"], 3072), "invalid trial energy")
        result.update(upper_sq=_format(upper.re), optimality_gap_sq=_format(upper.re - bound))
    return result


def _vector(data, size):
    _require(type(data) is list and len(data) == size, "wrong vector length")
    return [_complex(v, 3072) for v in data]


def _solution_error(params, coefficients):
    gain, decay, amplitude, _, _ = params
    rate = _C(decay)
    return [(amplitude, rate - gain, 0)] + [
        (ZERO - a, rate, n) for n, a in enumerate(coefficients)]


def _residual_check(params, jets, coefficients):
    gain, decay, amplitude, q, order = params
    b = _C(decay)
    # Reconstruct the polynomial coefficients of f - (I-K)u_n from scratch.
    residual = [amplitude] + [ZERO] * (order + 1)
    for p, c in enumerate(coefficients):
        residual[p] -= c
        residual[p + 1] += (gain * c).scale(Q(1, p + 1))
    _require(all(v == ZERO for v in residual[:-1]), "trial is not the declared Neumann sum")
    tail = residual[-1]
    r_sq = tail.norm_sq() * factorial(2 * order + 2) / (2 * decay) ** (2 * order + 3)
    upper = r_sq / (1 - q) ** 2
    geometric = amplitude.norm_sq() / (2 * decay) * q ** (2 * order + 2) / (1 - q) ** 2
    _require(upper <= geometric, "residual exceeds geometric control")
    # (z+b-a) E(z) = (z+b) R(z). Unnormalized moments use (-d/dz)^p.
    errors = []
    last_r = ZERO
    for z, p in jets:
        value = tail * _integral(z + b, order + 1 + p)
        rhs = (z + b) * value
        if p:
            rhs += (errors[-1] - last_r).scale(p)
        errors.append(rhs / (z + b - gain))
        last_r = value
    return errors, r_sq, upper, geometric


def _resolvent_bound_valid(gain, decay, value):
    # Extend the causal equation e - K e = r by zero to the real line. The
    # exponentially decaying sources are in LÂ², and K has the LÂ¹ kernel
    # a exp(-b t) on t >= 0. With Fourier convention exp(-i Î¾ t), Plancherel
    # reduces the squared bound to the following quadratic being nonnegative:
    # value * ((b-Re(a))Â² + (Î¾-Im(a))Â²) - (bÂ² + Î¾Â²).
    # Strict contraction gives b-Re(a) > 0. Check the discriminant exactly.
    c = decay - gain.re
    if value == 1:
        return gain.im == 0 and c >= decay
    return value > 1 and (value - 1) * (value * c ** 2 - decay ** 2) >= value * gain.im ** 2


def _resolvent_bound(gain, decay, baseline):
    if gain.im == 0:
        return max(Q(1), (decay / (decay - gain.re)) ** 2)
    # The contraction bound already holds by the reverse triangle inequality.
    # Keep the upper endpoint feasible and leave verification to the quadratic.
    lower, upper = Q(1), baseline
    for _ in range(64):
        midpoint = (lower + upper) / 2
        if _resolvent_bound_valid(gain, decay, midpoint):
            upper = midpoint
        else:
            lower = midpoint
    return upper


def propose(goal, *, robust_search="exact"):
    """Construct evidence. The optional dyadic search applies only to uncertain jets."""
    delay, jets, terms, params = _input(goal)
    _require(type(robust_search) is str and (robust_search == "exact" or
             (goal["kind"] == "uncertain-jets" and robust_search == "dyadic")),
             "unsupported robust search policy")
    gram = [[_integral(z + w.bar(), p + q) for w, q in jets] for z, p in jets]
    if goal["kind"] == "uncertain-jets":
        return _robust_proposal(goal, params, gram, robust_search=robust_search)
    cert = {"source_sha256": _hash(goal)}
    if params is not None:
        gain, decay, amplitude, q, order = params
        trial = [(amplitude * gain.power(n)).scale(Q(1, factorial(n)))
                 for n in range(order + 1)]
        cert["trial"] = [a.wire() for a in trial]
        baseline = 1 / (1 - q) ** 2
        value = _resolvent_bound(gain, decay, baseline)
        if value < baseline:
            cert["resolvent_norm_sq"] = _format(value)
        terms = _solution_error(params, trial)
    h = _observe(terms, jets)
    coefficients = _solve(gram, h)
    cert["scaled_moments"] = [v.wire() for v in _translate(h, jets, delay)]
    cert["witness"] = [v.wire() for v in coefficients]
    cert["lower_sq"] = _format(_inner(coefficients, h).re)
    return cert


def verify(goal, cert):
    """Replay against the caller's source. No inversion or search during replay."""
    delay, jets, terms, params = _input(goal)
    if goal["kind"] == "uncertain-jets":
        return _robust_check(goal, cert, params, jets)
    keys = ["source_sha256", "scaled_moments", "witness", "lower_sq"]
    if params is not None:
        keys.append("trial")
        if type(cert) is dict and "resolvent_norm_sq" in cert:
            keys.append("resolvent_norm_sq")
    _fields(cert, keys)
    _require(cert["source_sha256"] == _hash(goal), "wrong source")
    count = len(jets)
    scaled = _vector(cert["scaled_moments"], count)
    c = _vector(cert["witness"], count)
    lower = _number(cert["lower_sq"], 3072)
    result = {"kind": goal["kind"], "jets": count}
    if params is None:
        expected = _observe(terms, jets)
    else:
        trial = _vector(cert["trial"], params[-1] + 1)
        expected, residual, upper, geometric = _residual_check(params, jets, trial)
        terms = _solution_error(params, trial)
        result.update(residual_sq=_format(residual), upper_sq=_format(upper),
                      geometric_upper_sq=_format(geometric))
    h = _translate(scaled, jets, -delay)
    _require(h == expected, "observations do not match the supported source")
    gram = _gram_replay(jets)
    action = [sum((a * b for a, b in zip(row, c)), ZERO) for row in gram]
    _require(action == h, "Gram projection equation failed")
    bound = _inner(c, h)
    _require(bound == _C(lower) and lower >= 0, "invalid lower bound")
    target = _energy(terms)
    if params is not None:
        _require(target <= upper, "source error exceeds residual bound")
        if "resolvent_norm_sq" in cert:
            gain, decay, _, q, _ = params
            value = _number(cert["resolvent_norm_sq"], 3072)
            _require(value < 1 / (1 - q) ** 2 and _resolvent_bound_valid(gain, decay, value),
                     "invalid resolvent bound")
            resolvent_upper = value * residual
            _require(target <= resolvent_upper, "source error exceeds resolvent bound")
            result.update(resolvent_norm_sq=_format(value), resolvent_upper_sq=_format(resolvent_upper))
    _require(lower <= target, "projection exceeds exact source energy")
    result.update(lower_sq=_format(lower), exact_target_sq=_format(target),
                  unexplained_sq=_format(target - lower))
    return result


def samples():
    """Fresh JSON inputs including an attainable optimum and complex confluent jets."""
    return [
        {"kind": "delayed-jets", "delay": "3/2",
         "nodes": [{"z": ["1", "1/2"], "multiplicity": 2}],
         "modes": [{"coefficient": ["2", "-1"], "rate": ["1", "-1/2"], "degree": 1}]},
        {"kind": "delayed-jets", "delay": "7/3",
         "nodes": [{"z": ["1", "0"], "multiplicity": 3},
                   {"z": ["3/2", "-1"], "multiplicity": 2}],
         "modes": [{"coefficient": ["1", "2/3"], "rate": ["2", "-1/3"], "degree": 0},
                   {"coefficient": ["-2", "0"], "rate": ["3", "1"], "degree": 2}]},
        {"kind": "causal-neumann", "delay": "5/4", "gain": ["1/2", "-1/3"],
         "decay": "1", "amplitude": ["1", "2"], "q": "2/3", "order": 3,
         "nodes": [{"z": ["1", "0"], "multiplicity": 2},
                   {"z": ["4/3", "-2/5"], "multiplicity": 2}]},
        {"kind": "uncertain-jets", "delay": "2",
         "nodes": [{"z": ["1", "0"], "multiplicity": 1}],
         "scaled_center": [["1/2", "0"]], "scaled_columns": [[["1", "0"]]],
         "radius": "1/4"},
    ]
