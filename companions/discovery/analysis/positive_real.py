"""Independent finite positive-real hinge oracle over the rationals.

For a polynomial with nonnegative real part on the circle, Fejér–Riesz
factorization gives a trace-one PSD Gram X with a[j] = 2 sum_i X[i,i+j]
for j > 0. Pairing it against the Toeplitz moments of any admissible box
gives a lower bound for that sign. Equality with one feasible hinge sum
and coverage of every allowed sign certify the minimum over signs.
"""
from fractions import Fraction as Q
import hashlib
import json
import re


MAX_BITS = 12288
MAX_WORK = 1_000_000
MAX_CACHED_RATIONALS = 16_384
MAX_DEPTH = 18
RATIONAL = re.compile(r"(?:0|-?[1-9][0-9]{0,255})(?:/[1-9][0-9]{0,255})?\Z")


class Capacity(ArithmeticError):
    """Undecided by this arithmetic or interval budget."""


def need(ok, message):
    if not ok:
        raise ValueError(message)


def fields(obj, *names):
    need(type(obj) is dict and obj.keys() == set(names), "unexpected filter fields")


class Meter:
    def __init__(self, work, bits, track=None):
        need(type(work) is int and 0 <= work <= MAX_WORK, "invalid filter work cap")
        need(type(bits) is int and 1 <= bits <= MAX_BITS, "invalid filter width cap")
        self.work = self.peak = 0
        self._parsed = {}
        self.limit, self.bits = work, bits
        if track is not None:
            track(lambda: (self.work, self.peak))

    def observe(self, x):
        if self.work >= self.limit:
            raise Capacity("filter work exhausted")
        self.work += 1
        self.peak = max(self.peak, x.numerator.bit_length(), x.denominator.bit_length())
        if self.peak > self.bits:
            raise Capacity("filter width exhausted")
        return x

    def parse(self, s):
        # Repeated coefficients and unit weights are common. Cache only canonical
        # inputs for this verification, charging every occurrence as before.
        need(type(s) is str, "invalid rational input")
        x = self._parsed.get(s)
        if x is None:
            need(RATIONAL.fullmatch(s), "invalid rational input")
            x = Q(s)
            need(str(x) == s, "unreduced rational input")
            if len(self._parsed) < MAX_CACHED_RATIONALS:
                self._parsed[s] = x
        return self.observe(x)


def validate(problem, meter):
    fields(problem, "kind", "signs", "columns", "rows", "rowMajor")
    h, d = problem["rows"], problem["columns"]
    need(problem["kind"] == "positiveRealHingeV1", "unknown filter problem")
    need(type(h) is int and 1 <= h <= 4096 and type(d) is int and 1 <= d <= 24,
         "filter dimensions")
    need(problem["signs"] in (["-1"], ["1"], ["-1", "1"]), "filter sign set")
    flat = problem["rowMajor"]
    need(type(flat) is list and len(flat) == h*d, "filter matrix size")
    return [[meter.parse(x) for x in flat[i:i+d]] for i in range(0, len(flat), d)]


def problem_sha256(problem):
    encoded = json.dumps(problem, sort_keys=True, indent=2, allow_nan=False) + "\n"
    return hashlib.sha256(encoded.encode("ascii")).hexdigest()


def boundary(a, mode, meter):
    need(a[0] == 1, "wrong normalization")
    op = meter.observe
    if mode == "l1":
        bound = 0
        for x in a[1:]:
            bound = op(bound + abs(x))
        need(bound <= 1, "l1 bound failed")
        return
    need(mode == "chebyshev", "unknown boundary proof")
    # The derivative of T_j has magnitude <= j^2 on [-1,1].
    slope = Q(0)
    for j, x in enumerate(a[1:], 1):
        slope = op(slope + op(j*j*abs(x)))
    stack = [(Q(0), Q(1), 0)]
    while stack:
        center, radius, depth = stack.pop()
        x, y, total = Q(1), center, Q(1)
        for t in a[1:]:
            total = op(total + op(t*y))
            x, y = y, op(op(op(2*center)*y) - x)
        need(total >= 0, "negative boundary value")
        if total < op(radius*slope):
            if depth >= MAX_DEPTH:
                raise Capacity("unresolved boundary interval")
            r = op(radius/2)
            stack.extend([(op(center+r), r, depth+1), (op(center-r), r, depth+1)])


def check_psd(moments, value, meter):
    """Exact Schur complements. A zero diagonal of a PSD matrix forces a zero row."""
    op = meter.observe
    d = len(moments)
    diag = op(moments[0] - value)
    m = [[diag if i == j else moments[abs(i-j)] for j in range(d)] for i in range(d)]
    for k in range(d):
        pivot = m[k][k]
        need(pivot >= 0, "negative shifted pivot")
        if pivot == 0:
            need(not any(m[k][k+1:]), "zero pivot with nonzero cross term")
            continue
        for i in range(k+1, d):
            ratio = op(m[k][i] / pivot)
            for j in range(i, d):
                m[i][j] = op(m[i][j] - op(ratio*m[k][j]))


def upper(matrix, signs, sign, coeff, mode, meter):
    need(sign in signs, "disallowed winning sign")
    need(type(coeff) is list and len(coeff) == len(matrix[0]), "filter coefficients")
    a = [meter.parse(x) for x in coeff]
    boundary(a, mode, meter)
    return hinge(matrix, sign, a, meter)


def hinge(matrix, sign, a, meter):
    total = Q(0)
    op = meter.observe
    for row in matrix:
        y = Q(0)
        for b, x in zip(row, a, strict=True):
            y = op(y + op(b*x))
        if int(sign)*y > 0:
            total = op(total + int(sign)*y)
    return total


def _moments(matrix, item, sign, meter):
    pairs = item["box"]
    need(item["sign"] == sign, "wrong lower sign")
    need(type(pairs) is list and len(pairs) <= len(matrix), "sparse box size")
    moments = [Q(0)]*len(matrix[0])
    last = -1
    orientation = int(sign)
    for pair in pairs:
        need(type(pair) is list and len(pair) == 2, "box entry")
        i, raw = pair
        need(type(i) is int and last < i < len(matrix), "box index order or range")
        last = i
        u = meter.parse(raw)
        need(0 < u <= 1, "box weight")
        # Saturated coordinates contribute the original row up to sign.
        # Still meter both the product and sum for every entry.
        weight = orientation if u == 1 else orientation*u
        for j, b in enumerate(matrix[i]):
            term = b if weight == 1 else -b if weight == -1 else weight*b
            moments[j] = meter.observe(moments[j] + meter.observe(term))
    return moments


def check_box(matrix, item, sign, value, meter):
    fields(item, "sign", "box")
    check_psd(_moments(matrix, item, sign, meter), value, meter)


def check_contacts(matrix, item, sign, meter):
    """Check m_j = q delta_{j,0} + sum t_k T_j(x_k).

    Pairing with any normalized feasible coefficients gives q + sum t_k P(x_k) >= q.
    As each row's multiplier is in [0,1], the hinge objective dominates that pairing.
    """
    fields(item, "sign", "box", "contacts", "value")
    d = len(matrix[0])
    contacts = item["contacts"]
    need(type(contacts) is list and len(contacts) <= d, "contact count")
    q = meter.parse(item["value"])
    predicted = [q] + [Q(0)]*(d-1)
    op = meter.observe
    last = -2
    for pair in contacts:
        need(type(pair) is list and len(pair) == 2, "contact pair")
        x, t = map(meter.parse, pair)
        need(-1 <= x <= 1 and x > last and t > 0, "contact order, domain or mass")
        last = x
        predicted[0] = op(predicted[0] + t)
        prev, cur = Q(1), x
        for j in range(1, d):
            predicted[j] = op(predicted[j] + op(t*cur))
            if j+1 < d:
                prev, cur = cur, op(op(op(2*x)*cur)-prev)
    need(_moments(matrix, item, sign, meter) == predicted, "wrong contact moments")
    return q


def unwrap(goal):
    if type(goal) is dict and goal.get("kind") == "positive-real-filter":
        fields(goal, "kind", "problem")
        return goal["problem"]
    return goal


def bounds(goal, witness, *, track=None, max_work=MAX_WORK, max_bits=MAX_BITS):
    """Local only. A missing sign retains just the unconditional zero lower bound."""
    meter = Meter(max_work, max_bits, track)
    problem = unwrap(goal)
    matrix = validate(problem, meter)
    fields(witness, "sign", "a", "boundary", "value", "lower")
    signs = problem["signs"]
    cost = upper(matrix, signs, witness["sign"], witness["a"], witness["boundary"], meter)
    q = meter.parse(witness["value"])
    need(0 <= q <= cost, "invalid bound")
    lower = witness["lower"]
    need(type(lower) is list and len(lower) <= len(signs), "lower witnesses")
    seen = []
    for item in lower:
        fields(item, "sign", "box")
        s = item["sign"]
        need(s in signs and (not seen or seen[-1] < s), "duplicate or unordered sign")
        check_box(matrix, item, s, q, meter)
        seen.append(s)
    return {"upper": str(cost), "lower": str(q) if seen == signs else "0",
            "covered": seen, "complete": seen == signs and q == cost}


def verify(goal, witness, **limits):
    info = bounds(goal, witness, **limits)
    need(info["complete"], "missing sign or optimality gap")
    return {"type": "positiveRealFilterOptimum", "problemSha256": problem_sha256(unwrap(goal)),
            "value": info["upper"]}


BOUNDS = "positiveRealFilterBoundsV1"


def verify_bounds(goal, witness, *, track=None, max_work=MAX_WORK, max_bits=MAX_BITS):
    """Opt-in bounds, with both endpoints bound to the original row order and sign set."""
    if __package__:
        from . import positive_real_bernstein as bernstein
    else:
        import positive_real_bernstein as bernstein
    meter = Meter(max_work, max_bits, track)
    problem = unwrap(goal)
    matrix = validate(problem, meter)
    fields(witness, "sign", "a", "boundary", "value", "upper", "lower")
    signs, sign, lower, coeff = problem["signs"], witness["sign"], witness["lower"], witness["a"]
    need(sign in signs, "disallowed winning sign")
    need(type(lower) is list and len(lower) == len(signs), "missing sign")
    need(type(coeff) is list and len(coeff) == problem["columns"], "filter coefficients")
    a = [meter.parse(x) for x in coeff]
    bernstein.verify(a, witness["boundary"], meter)
    q, cost = meter.parse(witness["value"]), meter.parse(witness["upper"])
    need(0 <= q <= cost and hinge(matrix, sign, a, meter) == cost, "incorrect hinge interval")
    values = [check_contacts(matrix, box, s, meter) for box, s in zip(lower, signs, strict=True)]
    need(min(values) == q, "incorrect joint lower bound")
    return dict(type=BOUNDS, problemSha256=problem_sha256(problem), lower=str(q), upper=str(cost))


def encode_optimum(problem, witness, statement):
    """Serialize a previously admitted optimum. Consumers still supply their own goal."""
    need(statement == dict(type="positiveRealFilterOptimum", problemSha256=problem_sha256(problem),
                           value=witness["value"]), "filter export statement mismatch")
    return _encode(problem, witness, statement)


def encode_filter(problem, witness, statement):
    """Serialize a previously admitted exact optimum or a versioned bounds claim."""
    if statement.get("type") != BOUNDS:
        return encode_optimum(problem, witness, statement)
    need(statement == dict(type=BOUNDS, problemSha256=problem_sha256(problem),
                           lower=witness["value"], upper=witness["upper"]), "bounds export mismatch")
    return _encode(problem, witness, statement)


def _encode(problem, witness, statement):
    packet = dict(format="riemann-encabulator/proof-v1", conclusion="Q", statement=statement,
                  steps=[dict(id="P", rule="positiveRealFilterProblem", premises=[], witness=problem),
                         dict(id="Q", rule=statement["type"], premises=["P"], witness=witness)])
    encoded = (json.dumps(packet, sort_keys=True, indent=2, allow_nan=False) + "\n").encode("ascii")
    if len(encoded) > 1_048_576:
        raise Capacity("portable proof exceeds wire limit")
    return encoded


def samples():
    return [{"kind": "positive-real-filter",
             "problem": {"kind": "positiveRealHingeV1", "signs": ["-1", "1"],
                         "rows": 2, "columns": 2, "rowMajor": ["2", "1", "-2", "1"]}}]


def propose(goal):
    """Small deterministic endpoint proposer for the analysis profile.

    Wider search belongs to the strategy companion. This proposer can leave
    a valid instance unresolved even within its two-column envelope.
    """
    problem = unwrap(goal)
    meter = Meter(MAX_WORK, MAX_BITS)
    matrix = validate(problem, meter)
    d = problem["columns"]
    if d > 2:
        raise Capacity("use strategy discovery or supply a filter witness")
    lower, candidates = [], []
    for s in problem["signs"]:
        best = None
        for a in ([1],) if d == 1 else ([1, -1], [1, 0], [1, 1]):
            cost = Q(0)
            box = []
            for i, row in enumerate(matrix):
                y = row[0] if d == 1 else meter.observe(row[0] + a[1]*row[1])
                y *= int(s)
                if y > 0:
                    cost = meter.observe(cost+y)
                    box.append([i, "1"])
            item = cost, list(map(str, a)), box
            if best is None or item[0] < best[0]:
                best = item
        q, coeff, box = best
        candidates.append((q, -int(s), coeff))
        lower.append({"sign": s, "box": box})
    q, neg, a = min(candidates)
    witness = {"a": a, "sign": str(-neg), "value": str(q), "boundary": "l1", "lower": lower}
    verify(problem, witness)
    return witness
