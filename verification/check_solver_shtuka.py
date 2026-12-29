"""Independent rational replay for the two finite flag methods.

Columns are ambient-coordinate vectors. We compute intersections by adding
columns to a span, not by using a matching, a change of basis or native lifts.
Quadrants include zeros at every pair of actual source and target jumps.
"""
from collections import Counter
from fractions import Fraction as Q
from hashlib import sha256
import json
import re


def need(ok, message):
    if not ok:
        raise ValueError(message)


def raw(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode()


def keys(obj, names):
    need(type(obj) is dict and obj.keys() == set(names.split()), "expected fields " + names)


def array(items, n):
    need(type(items) is list and len(items) == n, "invalid dimension")
    return items


def integer(x, lo, hi):
    need(type(x) is int and lo <= x <= hi, "integer outside supported range")
    return x


class Meter:
    """One unit per short vector operation and per grid or cell entry.

    An elimination updates at most 16 coordinates. Wider exact coefficients
    incur one extra unit for each further 256-bit limb of the updated vector.
    The outer solver separately charges for serialized inputs and evidence.
    """

    def __init__(self, bits, work, limit_error):
        self.bits = min(4096, integer(bits, 1, 65536))
        self.remaining = self.limit = integer(work, 1, 100_000)
        self.limit_error = limit_error

    def charge(self, amount=1):
        if amount > self.remaining:
            raise self.limit_error("flag replay work limit")
        self.remaining -= amount

    def width(self, x):
        size = max(x.numerator.bit_length(), x.denominator.bit_length())
        if size > self.bits:
            raise self.limit_error("flag replay coefficient limit")
        return size

    def scalar(self, s):
        # Exclude powers, decimal notation and noncanonical rationals before
        # any arithmetic. Even 96-bit numerator and denominator fit in 60 chars.
        need(type(s) is str and 0 < len(s) <= 60 and
             re.fullmatch(r"-?(?:0|[1-9][0-9]*)(?:/[1-9][0-9]*)?", s), "rational required")
        x = Q(s)
        need(str(x) == s and self.width(x) <= 96, "noncanonical or oversized rational")
        return x

    def matrix(self, cols, n):
        self.charge(1 + n * n)
        return [[self.scalar(v) for v in array(col, n)] for col in array(cols, n)]


class Span:
    """Column rank using the last nonzero coordinate in the original order."""

    def __init__(self, height, meter):
        self.height = height
        self.pivots = {}
        self.meter = meter

    def add(self, col):
        self.meter.charge()
        need(len(col) == self.height, "bad projected column")
        for j in reversed(range(self.height)):
            if not col[j]:
                continue
            if j not in self.pivots:
                self.pivots[j] = col
                return
            pivot = self.pivots[j]
            self.meter.charge()
            scale = col[j] / pivot[j]
            size = self.meter.width(scale)
            col = [x - scale * y for x, y in zip(col, pivot, strict=True)]
            size = max(size, max(map(self.meter.width, col)))
            self.meter.charge((size - 1) // 256)

    def rank(self):
        return len(self.pivots)


def jumps(levels):
    return sorted(set(levels))


def invert(left, right, dims, meter):
    """Recover multiplicities by mixed differences on the compressed grid."""
    pairs, grid = [], []
    for a, i in enumerate(left):
        for b, j in enumerate(right):
            meter.charge()
            d = dims[i, j]
            grid.append([i, j, d])
            m = d
            if a + 1 < len(left):
                m -= dims[left[a + 1], j]
            if b + 1 < len(right):
                m -= dims[i, right[b + 1]]
            if a + 1 < len(left) and b + 1 < len(right):
                m += dims[left[a + 1], right[b + 1]]
            need(0 <= m <= d, "invalid mixed difference")
            pairs.extend([[i, j]] * m)
    need(all(sum(x >= i and y >= j for x, y in pairs) == d for i, j, d in grid),
         "quadrant mismatch")
    return pairs, grid


def marginal(levels):
    return [[i, m] for i, m in sorted(Counter(levels).items())]


def joint(g, meter):
    keys(g, "format kind method ring n left right")
    need(g["kind"] == "flag.joint", "wrong flag goal")
    n = integer(g["n"], 0, 16)

    def frame(h):
        keys(h, "basis levels")
        levels = [integer(i, -16, 16) for i in array(h["levels"], n)]
        basis = meter.matrix(h["basis"], n)
        span = Span(n, meter)
        for col in basis:
            span.add(col)
        need(span.rank() == n, "singular adapted basis")
        return levels, basis

    a, left = frame(g["left"])
    b, right = frame(g["right"])
    X, Y = jumps(a), jumps(b)
    dims = {}
    for i in X:
        # dim(P ∩ Q) = dim(P) + dim(Q) - rank([P Q]).
        span = Span(n, meter)
        for u, col in zip(a, left):
            if u >= i:
                span.add(col)
        count = span.rank()
        for j in reversed(Y):
            for v, col in zip(b, right):
                if v == j:
                    span.add(col)
                    count += 1
            dims[i, j] = count - span.rank()
    pairs, grid = invert(X, Y, dims, meter)
    need(sorted(i for i, _ in pairs) == sorted(a) and
         sorted(j for _, j in pairs) == sorted(b), "flag marginal mismatch")
    pos = sorted(j - i for i, j in pairs)
    return (dict(left=marginal(a), right=marginal(b), quadrants=grid),
            dict(joint=pairs, pos=pos, degree=sum(b) - sum(a)))


def normalized(g, meter):
    keys(g, "format kind method ring complex filtration")
    need(g["kind"] == "spectral.page_ranks", "wrong rank goal")
    c = g["complex"]
    keys(c, "grading degrees d")
    need(c["grading"] in ("chain", "cochain") and type(c["degrees"]) is list,
         "grading and degrees required")
    n = integer(len(c["degrees"]), 0, 12)
    sign = -1 if c["grading"] == "chain" else 1
    k = [sign * integer(v, -1024, 1024) for v in c["degrees"]]
    levels = g["filtration"]
    orientation = 1
    if type(levels) is dict:
        keys(levels, "increasing")
        orientation, levels = -1, levels["increasing"]
    p = [orientation * integer(v, -16, 16) for v in array(levels, n)]
    d = meter.matrix(c["d"], n)
    meter.charge(n ** 3)
    for x, col in enumerate(d):
        square = [Q(0)] * n
        for y, v in enumerate(col):
            if v:
                need(k[y] == k[x] + 1 and p[y] >= p[x], "degree or filtration violation")
                square = [a + v * b for a, b in zip(square, d[y])]
                for a in square:
                    meter.width(a)
        need(not any(square), "nonzero square")
    return k, p, d


def image(k, p, d, degree, meter):
    source = [x for x, u in enumerate(k) if u == degree]
    target = [y for y, u in enumerate(k) if u == degree + 1]
    X, Y = jumps(p[x] for x in source), jumps(p[y] for y in target)

    def ranks(rows):
        span, table = Span(len(rows), meter), {}
        for i in reversed(X):
            for x in source:
                if p[x] == i:
                    span.add([d[x][y] for y in rows])
            table[i] = span.rank()
        return table

    full = ranks(target)
    dims = {}
    for j in Y:
        # Kernel of projection of d(F^i) to target rows below j.
        low = ranks([y for y in target if p[y] < j])
        for i in X:
            dims[i, j] = full[i] - low[i]
    pairs, grid = invert(X, Y, dims, meter)
    need(all(i <= j for i, j in pairs) and len(pairs) == full[X[0]], "image rank mismatch")
    return dict(degree=degree, joint=pairs, quadrants=grid)


def page_ranks(g, meter):
    k, p, d = normalized(g, meter)
    images = [image(k, p, d, degree, meter) for degree in jumps(k)]
    atoms = [(h["degree"], i, j) for h in images for i, j in h["joint"]]
    stable = 1 + max((j - i for _, i, j in atoms), default=-1)
    initial = Counter((i, u - i) for u, i in zip(k, p))
    pages, cells = [], []
    for r in range(stable + 1):
        meter.charge(1 + len(atoms) + len(initial))
        dims, out = initial.copy(), Counter()
        for u, i, j in atoms:
            if j - i < r:
                dims[i, u - i] -= 1
                dims[j, u + 1 - j] -= 1
            elif j - i == r:
                out[i, u - i] += 1
        need(all(0 <= out[b] <= dims[b] for b in initial), "impossible cell dimensions")
        cells.extend([r, i, q, dims[i, q], out[i, q]] for i, q in sorted(initial))
        pages.append([r, sum(dims.values()), sum(out.values())])
    need(pages[-1][1] == len(k) - 2 * len(atoms), "stable dimension mismatch")
    # Finite block dimensions only. No target, tower or convergence assertion.
    rows = []
    top = max(p, default=0)
    for s in range(min(p, default=0) + 1, top + 1):
        meter.charge(top - s + 1)
        rows.append([s, [sum(i < s and j >= t for _, i, j in atoms)
                         for t in range(s, top + 1)]])
    return (dict(degrees=k, filtration=p, images=images, cells=cells, block_8_7=rows),
            dict(stable_from=stable, stable_dimension=pages[-1][1], pages=pages))


def check(goal, result, bits=65536, max_work=100_000, limit_error=ValueError):
    """Regenerate the entire statement and proof, including zero cells."""
    meter = Meter(bits, max_work, limit_error)
    keys(result, "scope route proof conclusion")
    need(goal["format"] == "encabulator/solver-goal-v1" and goal["ring"] == "Q",
         "finite flag methods require a rational solver goal")
    method = goal["method"]
    if method == "flag_joint":
        scope, derive = "finite_flags", joint
    else:
        need(method == "filtered_page_ranks", "unknown finite flag method")
        scope, derive = "finite_page_ranks", page_ranks
    need(result["scope"] == scope and result["route"] == method, "method or scope mismatch")
    proof, conclusion = derive(goal, meter)
    proof["source_sha256"] = sha256(raw(goal) + b"\n").hexdigest()
    conclusion["type"] = method
    # Compare canonical encodings, so a Boolean cannot stand in for 0 or 1.
    need(raw(result["proof"]) == raw(proof), "incorrect finite flag proof")
    need(raw(result["conclusion"]) == raw(conclusion), "incorrect finite flag conclusion")
    return meter.limit - meter.remaining
