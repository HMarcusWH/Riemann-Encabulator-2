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
    result = sum((a.bar() * b * _integral(u.bar() + v, p + q)
                  for a, u, p in terms for b, v, q in terms), ZERO)
    _require(result.im == 0 and result.re >= 0, "invalid source energy")
    return result.re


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
    rows = [row + [v] for row, v in zip(matrix, rhs)]
    for k, row in enumerate(rows):
        pivot = row[k]
        _require(pivot != ZERO, "unsupported singular Gram")
        row[k:] = [a / pivot for a in row[k:]]
        for i, other in enumerate(rows):
            if i != k:
                multiplier = other[k]
                other[k:] = [a - multiplier * b for a, b in zip(other[k:], row[k:])]
    return [r[-1] for r in rows]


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


def _robust_proposal(goal, params, gram):
    center, columns, radius = params
    optimal_nominal = _solve(gram, center)
    energy = _inner(optimal_nominal, center).re
    cost = _upper_sqrt(_penalty_sq(columns, radius, optimal_nominal))
    # Optimize a certified lower bound along the nominal witness ray.
    scale = (energy - cost) / energy if energy > cost else Q(0)
    witness = [a.scale(scale) for a in optimal_nominal]
    return {"source_sha256": _hash(goal), "witness": [v.wire() for v in witness],
            "penalty": _format(scale * cost), "lower_sq": _format(scale ** 2 * energy)}


def _robust_check(goal, cert, params, jets):
    _fields(cert, ["source_sha256", "witness", "penalty", "lower_sq"])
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
    return {"kind": goal["kind"], "jets": len(jets), "lower_sq": _format(bound),
            "witness_energy_sq": _format(energy.re), "penalty": _format(penalty)}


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


def propose(goal):
    """Construct an exact solution to the finite projection subproblem."""
    delay, jets, terms, params = _input(goal)
    gram = [[_integral(z + w.bar(), p + q) for w, q in jets] for z, p in jets]
    if goal["kind"] == "uncertain-jets":
        return _robust_proposal(goal, params, gram)
    cert = {"source_sha256": _hash(goal)}
    if params is not None:
        gain, _, amplitude, _, order = params
        trial = [(amplitude * gain.power(n)).scale(Q(1, factorial(n)))
                 for n in range(order + 1)]
        cert["trial"] = [a.wire() for a in trial]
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
    _fields(cert, keys + (["trial"] if params is not None else []))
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
