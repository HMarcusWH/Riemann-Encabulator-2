"""Independent finite flag geometry replay on the supplied rational columns.

Compute matched multiplicities from subspace ranks. Intersection, bar and Rees
witnesses are checked in the original coordinates without a preferred basis.
"""
from fractions import Fraction as Q
from itertools import permutations


def _dot(x, y):
    return sum((a * b for a, b in zip(x, y, strict=True)), Q(0))


def _eye(n):
    return [[Q(int(i == j)) for i in range(n)] for j in range(n)]


def _space(frame, grade):
    levels, basis = frame
    return [v for i, v in zip(levels, basis, strict=True) if i >= grade]


def _at(n, cuts, states, x, right=False):
    for lo, hi, state in zip(cuts, cuts[1:], states):
        if (lo <= x < hi) if right else (lo < x <= hi):
            return state
    return [0] * n, _eye(n)


class _Review:
    def __init__(self, common):
        self.c = common
        self.need = common.need
        self.same = common.same
        self.rank = common.rank

    def items(self, raw, maximum, size=None):
        self.need(type(raw) is list and len(raw) <= maximum and
                  (size is None or len(raw) == size), "invalid geometry list size")
        return raw

    def levels(self, raw, maximum, low, high, size=None):
        return [self.c.integer(x, low, high) for x in self.items(raw, maximum, size)]

    def columns(self, raw, n, maximum, size=None, bits=96):
        self.items(raw, maximum, size)
        a = self.c.columns(raw, maximum, n, bits=bits)
        self.need(all(len(col) == n for col in a), "incorrect coordinate height")
        return a

    def vector(self, raw, n):
        return [self.c.scalar(q, bits=4096) for q in self.items(raw, n, n)]

    def point(self, raw):
        x = self.c.scalar(raw, bits=32)
        self.need(x > 0, "positive cut required")
        return x

    def cuts(self, raw, maximum):
        a = [self.point(t) for t in self.items(raw, maximum)]
        self.need(all(x < y for x, y in zip(a, a[1:])), "cuts out of order")
        return a

    def frame(self, raw, n=None, height=16, bits=96):
        self.c.fields(raw, "levels basis")
        p = self.levels(raw["levels"], 12, 0, height, n)
        self.need(len(p) >= 1, "empty frame")
        a = self.columns(raw["basis"], len(p), len(p), len(p), bits)
        self.need(self.rank(a) == len(p), "singular adapted basis")
        return p, a

    def frame_json(self, frame):
        return dict(levels=frame[0], basis=self.c.text(frame[1]))

    def bands(self, raw):
        self.c.fields(raw, "n cuts states")
        n = self.c.integer(raw["n"], 1, 12)
        cuts = self.cuts(raw["cuts"], 13)
        states = [self.frame(w, n) for w in self.items(raw["states"], 12, max(0, len(cuts)-1))]
        return n, cuts, states

    def invert(self, a, b, quadrant):
        x, y = sorted(set(a)), sorted(set(b))
        grid = {(i, j): quadrant(u, v)
                for i, u in enumerate(x) for j, v in enumerate(y)}
        pairs = []
        for (i, j), d in grid.items():
            mult = d - grid.get((i + 1, j), 0) - grid.get((i, j + 1), 0)
            mult += grid.get((i + 1, j + 1), 0)
            self.need(0 <= mult <= d, "inconsistent quadrant ranks")
            pairs.extend([[x[i], y[j]]] * mult)
        return pairs

    def joint(self, left, right):
        def dim(i, j):
            a, z = _space(left, i), _space(right, j)
            return len(a) + len(z) - self.rank(a + z)
        pairs = self.invert(left[0], right[0], dim)
        self.need(sorted(x for x, _ in pairs) == sorted(left[0]) and
                  sorted(y for _, y in pairs) == sorted(right[0]), "flag marginals")
        return pairs

    def maps(self, op, data, result):
        defect = op == "filtered_defect"
        self.c.fields(data, "columns source target shift" if defect else "columns source target")
        x = self.levels(data["source"], 16, -16, 16)
        y = self.levels(data["target"], 16, -16, 16)
        a = self.columns(data["columns"], len(y), len(x), len(x))
        # The projection kernel consists exactly of images in the target flag.
        def projected(i, j):
            return self.rank([[v for v, grade in zip(col, y) if grade < j]
                              for col in _space((x, a), i)])

        if defect:
            shift = self.c.integer(data["shift"], -33, 33)
            bound = min((j - i for col, i in zip(a, x)
                         for v, j in zip(col, y) if v), default=None)
            leaks = [[i, r] for i in range(-48, 17) if (r := projected(i, i + shift))]
            self.same(result, dict(greatest_shift=bound, preserves=not leaks, leaks=leaks,
                                   shear_distance=2 * sum(r for _, r in leaks)))
            return
        pairs = self.invert(x, y, lambda i, j: self.rank(_space((x, a), i)) - projected(i, j))
        self.need(len(pairs) == self.rank(a), "incorrect image dimension")
        self.same(result, dict(rank=len(pairs), pairs=pairs, shifts=sorted(j-i for i, j in pairs)))


    def profile(self, n, cuts, states):
        exterior = ([0] * n, _eye(n))
        before = exterior
        points, essential, legs = [], [], []
        for cut, after in zip(cuts, states + [exterior]):
            pairs = self.joint(before, after)
            shifts = sorted(j - i for i, j in pairs)
            if not any(shifts):
                continue
            if points:
                essential.append(before)
            points.append(cut)
            legs.append(dict(cut=str(cut), pairs=pairs, shifts=shifts,
                             degree=sum(after[0])-sum(before[0]),
                             distance=sum(abs(s) for s in shifts),
                             squared_distance=sum(s*s for s in shifts),
                             pairing=sum(i*j for i, j in pairs)))
            before = after
        self.need(len(points) <= 13, "too many essential cuts")
        def bounded(q):
            self.need(max(q.numerator.bit_length(), q.denominator.bit_length()) <= 4096,
                      "profile bit limit")
            return q

        exp_rank, weight = Q(1), Q(0)
        for x, y, state in zip(cuts, cuts[1:], states):
            exp_rank = bounded(exp_rank * bounded((y/x)**sum(state[0])))
            weight = bounded(weight + (y-x)*sum(state[0]))
        # Leg products can exceed the arithmetic limit even when ratios cancel.
        product, moment = Q(1), Q(0)
        for point, leg in zip(points, legs, strict=True):
            product = bounded(product * bounded(point**(-leg["degree"])))
            moment = bounded(moment - point*leg["degree"])
        self.need((product, moment) == (exp_rank, weight), "inconsistent leg profile")
        epsilon = min((b/a - 1 for a, b in zip(points, points[1:])), default=Q(1))
        simple = len(legs) == 2 and legs[0]["shifts"] == [0] * (n - 1) + [1]
        summary = dict(bands=dict(n=n, cuts=list(map(str, points)),
                                  states=list(map(self.frame_json, essential))),
                       legs=legs, exp_rank=str(exp_rank), weight=str(weight),
                       epsilon=str(epsilon), simple=simple)
        return points, essential, summary

    def band_operation(self, op, data, result):
        names = {"bands_profile": "bands", "bands_evaluate": "bands x right",
                 "dilation_crossing": "bands t mu", "bands_update": "bands lo hi replacement",
                 "move_leg": "bands cut target", "bands_dilate": "bands t",
                 "bands_pullback": "bands gamma"}
        self.need(op in names, "unknown geometry operation")
        self.c.fields(data, names[op])
        n, raw, frames = self.bands(data["bands"])
        cuts, states, old = self.profile(n, raw, frames)
        if op == "bands_profile":
            return self.same(result, old)
        if op == "bands_evaluate":
            self.need(type(data["right"]) is bool, "Boolean side required")
            state = _at(n, cuts, states, self.point(data["x"]), data["right"])
            return self.same(result, dict(frame=self.frame_json(state)))
        if op == "dilation_crossing":
            t, mu = self.c.scalar(data["t"]), self.c.scalar(data["mu"])
            self.need(1 < t < 1 + Q(old["epsilon"]) and mu > 0, "outside dilation range")
            hits = [e for x, e in zip(cuts, old["legs"]) if mu/t <= x < mu]
            self.need(len(hits) <= 1, "multiple crossings")
            pairs = self.joint(_at(n, cuts, states, mu/t), _at(n, cuts, states, mu))
            self.need(pairs == hits[0]["pairs"] if hits else all(i == j for i, j in pairs),
                      "crossing does not reflect flags")
            return self.same(result, dict(leg=hits[0] if hits else None))
        if op == "bands_update":
            lo, hi = self.point(data["lo"]), self.point(data["hi"])
            self.need(lo <= hi, "reversed interval")
            replacement = self.frame(data["replacement"], n)
            # Sample every cell of the common refinement, including cuts
            # strictly inside the replaced interval. Remove redundant cuts last.
            refined = sorted(set(cuts + [lo, hi]))
            states = [replacement if lo < x <= hi else _at(n, cuts, states, x)
                      for x in refined[1:]]
            cuts = refined
        elif op == "move_leg":
            src, dst = self.point(data["cut"]), self.point(data["target"])
            self.need(src in cuts, "source is not an essential cut")
            cuts[cuts.index(src)] = dst
            self.need(all(x < y for x, y in zip(cuts, cuts[1:])), "crossed another leg")
        elif op == "bands_dilate":
            t = self.point(data["t"])
            cuts = [self.point(str(t*x)) for x in cuts]
        elif op == "bands_pullback":
            gamma = self.columns(data["gamma"], n, n, n)
            self.need(self.rank(gamma) == n, "singular pullback")
            states = [(w, [[_dot(g, v) for g in gamma] for v in a]) for w, a in states]
            for state in states:
                self.frame(self.frame_json(state), n)
        self.same(result, self.profile(n, cuts, states)[2])


    def intersection(self, left, right, basis):
        # The previous interval and the next band already have checked bases.
        dim = len(left) + len(right) - self.rank(left + right)
        self.need(len(basis) == dim and self.rank(basis) == dim and
                  self.rank(left + basis) == len(left) and
                  self.rank(right + basis) == len(right), "wrong interval intersection")

    def incidence(self, op, data, result):
        bars = op == "order_one_bars"
        self.c.fields(data, "bands" if bars else "bands grades")
        n, raw, frames = self.bands(data["bands"])
        cuts, states, _ = self.profile(n, raw, frames)
        size = len(states)
        if bars:
            self.c.fields(result, "bars")
            self.need(all(x <= 1 for w, _ in states for x in w), "order-one flags required")
            entries = []
            for item in self.items(result["bars"], n * size):
                self.c.fields(item, "left_open right_closed vector")
                x, y = self.point(item["left_open"]), self.point(item["right_closed"])
                self.need(x < y and x in cuts and y in cuts, "incorrect bar endpoints")
                entries.append((x, y, self.vector(item["vector"], n)))
            for first in range(size):
                space = _eye(n)
                for last in range(first, size):
                    active = [v for x, y, v in entries if x <= cuts[first] and cuts[last+1] <= y]
                    self.intersection(space, _space(states[last], 1), active)
                    space = active
            return
        self.c.fields(result, "intervals")
        grades = self.levels(data["grades"], 16, 1, 16)
        self.need(grades and grades == sorted(set(grades)), "expected increasing grades")
        count = size * (size + 1) // 2
        rows = iter(self.items(result["intervals"], count, count))
        for first in range(size):
            previous = {j: _eye(n) for j in grades}
            for last in range(first, size):
                row = next(rows)
                self.c.fields(row, "first last left_open right_closed levels")
                self.same([row[k] for k in ("first", "last", "left_open", "right_closed")],
                          [first, last, str(cuts[first]), str(cuts[last+1])])
                levels = self.items(row["levels"], 16, len(grades))
                lower = None
                for j, entry in zip(grades, levels, strict=True):
                    self.c.fields(entry, "grade basis inclusion")
                    self.same(entry["grade"], j)
                    basis = self.columns(entry["basis"], n, n, bits=4096)
                    self.intersection(previous[j], _space(states[last], j), basis)
                    previous[j] = basis
                    if lower is None:
                        self.same(entry["inclusion"], None)
                    else:
                        inc = self.columns(entry["inclusion"], len(lower), n, len(basis), 4096)
                        for col, weights in zip(basis, inc, strict=True):
                            self.need(all(_dot(row, weights) == x
                                          for row, x in zip(zip(*lower), col, strict=True)),
                                      "incorrect inclusion map")
                    lower = basis

    def realize(self, data, result):
        self.c.fields(data, "n cuts types")
        n = self.c.integer(data["n"], 1, 4)
        cuts = self.cuts(data["cuts"], 8)
        types = [self.levels(a, n, -2, 2, n) for a in self.items(data["types"], 8, len(cuts))]
        self.need(all(any(a) and a == sorted(a) for a in types), "invalid leg types")
        if result.get("status") == "realized":
            self.c.fields(result, "status bands")
            dim, raw, frames = self.bands(result["bands"])
            points, _, summary = self.profile(dim, raw, frames)
            self.need(dim == n and raw == points == cuts, "wrong realized legs")
            self.same([e["shifts"] for e in summary["legs"]], types)
            return
        # Independently enumerate labeled assignments. Orbit counts are only
        # diagnostics and cannot serve as evidence that zero is unreachable.
        zero = (0,) * n
        states = {zero}
        sizes = [1]
        for shifts in types:
            deltas = set(permutations(shifts))
            following = set()
            for u in states:
                for p in deltas:
                    v = tuple(a + b for a, b in zip(u, p))
                    if min(v) >= 0:
                        following.add(v)
            states = following
            sizes.append(len({tuple(sorted(x)) for x in states}))
        self.need(zero not in states, "a realization exists")
        self.same(result, dict(status="impossible", frontier_sizes=sizes))


    def lattice(self, frame, h, result):
        self.c.fields(result, "truncation layers colength")
        n = len(frame[0])
        layer_data = self.items(result["layers"], 16, h)
        generators = []
        for r, raw in enumerate(layer_data):
            w = _space(frame, r + 1)
            u = self.columns(raw, n, n, n - len(w), 4096)
            self.need(self.rank(u) == len(u) and all(_dot(x, y) == 0 for x in u for y in w),
                      "wrong coefficient layer")
            for x in u:
                generators.append([Q(0)] * (r*n) + x + [Q(0)] * ((h-1-r)*n))
        self.same(result["colength"], sum(frame[0]))
        self.need(n*h - len(generators) == sum(frame[0]), "incorrect colength")
        self.same(result["truncation"], dict(n=n, height=h, tail="full_preimage",
                                             generators=self.c.text(generators)))
        return generators

    def recognize(self, data, result):
        self.c.fields(data, "n height tail generators")
        n = self.c.integer(data["n"], 1, 12)
        h = self.c.integer(data["height"], 0, 16)
        self.need(data["tail"] == "full_preimage", "unknown tail")
        d = n * h
        a = self.columns(data["generators"], d, d)
        if result.get("status") == "stable":
            self.c.fields(result, "status frame lattice")
            frame = self.frame(result["frame"], n, h, 4096)
            expected = self.lattice(frame, h, result["lattice"])
            # Equality with the direct sum of the checked nested layers
            # implies both required closures, including at the full tail.
            self.need(self.c.span_equal(a, expected), "reconstructed lattice changed")
            return
        self.c.fields(result, "status operator generator image separator")
        self.need(result["status"] == "unstable" and a, "missing obstruction")
        x = a[self.c.integer(result["generator"], 0, len(a)-1)]
        if result["operator"] == "multiply_by_u":
            y = [Q(0)] * n + x[:-n]
        else:
            self.need(result["operator"] == "substitute_twice_u", "unknown closure")
            y = [v * (2**(j//n)) for j, v in enumerate(x)]
        self.same(result["image"], list(map(str, y)))
        row = self.vector(result["separator"], d)
        self.need(_dot(y, row) == 1 and all(_dot(v, row) == 0 for v in a),
                  "invalid closure separator")

    def compare(self, data, result):
        self.c.fields(data, "height left right")
        self.c.fields(result, "pairs shifts lengths simultaneous_dual simultaneous_primal")
        h = self.c.integer(data["height"], 0, 16)
        left = self.frame(data["left"], height=h)
        n = len(left[0])
        right = self.frame(data["right"], n, h)
        pairs = self.joint(left, right)
        self.same(result["pairs"], pairs)
        self.same(result["shifts"], sorted(j - i for i, j in pairs))
        dual = self.columns(result["simultaneous_dual"], n, n, n, 4096)
        primal = self.columns(result["simultaneous_primal"], n, n, n, 4096)
        for i, v in enumerate(dual):
            for j, w in enumerate(primal):
                self.need(_dot(v, w) == int(i == j), "incorrect duality")
        for a, frame in enumerate((left, right)):
            for grade in set(frame[0]):
                basis = [x for x, pair in zip(dual, pairs) if pair[a] >= grade]
                self.need(self.c.span_equal(basis, _space(frame, grade)),
                          "incompatible simultaneous basis")
        # Orthogonal complements turn the degree-r quotient dimension into
        # dim(W_A + W_B) - dim(W_B), computed directly from the two input flags.
        lengths = []
        for s in range(-h-1, h+2):
            length = 0
            for r in range(max(0, h + s)):
                a = _space(left, r-s+1)
                z = _space(right, r+1)
                length += self.rank(a + z) - len(z)
            lengths.append([s, length])
        self.same(result["lengths"], lengths)

    def verify(self, op, data, result):
        self.need(type(op) is str and type(data) is dict and type(result) is dict,
                  "geometry objects required")
        if op in ("match_image", "filtered_defect"):
            return self.maps(op, data, result)
        if op in ("interval_intersections", "order_one_bars"):
            return self.incidence(op, data, result)
        if op == "realize_legs":
            return self.realize(data, result)
        if op == "rees_lattice":
            self.c.fields(data, "height frame")
            h = self.c.integer(data["height"], 0, 16)
            self.lattice(self.frame(data["frame"], height=h), h, result)
            return
        if op == "rees_recognize":
            return self.recognize(data, result)
        if op == "rees_compare":
            return self.compare(data, result)
        return self.band_operation(op, data, result)


def check(op, data, result, common):
    """Raise ValueError unless all geometry evidence follows from the named data."""
    try:
        _Review(common).verify(op, data, result)
    except (KeyError, TypeError, IndexError, ArithmeticError, AttributeError) as exc:
        raise ValueError(f"invalid geometry evidence: {exc}") from exc
