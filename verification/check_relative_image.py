"""Independent check of relative image coverage on a complete finite window (issue #52, B9).

Standard library only; every check is explicit, so -O changes nothing. Run from the
repository root:

    python3 -IB verification/check_relative_image.py case CASE.json
    python3 -IB verification/check_relative_image.py window N [--certificates DIR]
    python3 -IB verification/check_relative_image.py traces

**Generic rule.** Let I be the inside coordinates, A the move columns on I and every other
coordinate O they touch, and E the next map defined on the whole union. W is E on I and
A_out the rows of A on O. The checker derives O from the columns, requires E A = 0
exactly (naming the first nonzero product row otherwise) and computes three exact ranks.
Then wanted = |I| - rank W and covered = rank A - rank A_out. Containment gives
0 <= covered <= wanted, and missing = wanted - covered. Equality certifies coverage in
this finite coordinate model only.

A CASE.json is {"format": "encabulator/relative-image-case-v1", "inside": [...],
"columns": [{label: value}], "next": {label: {row: value}}} with labels as JSON strings;
"next" must name every label of the union.

**Beilinson-Soule window `all_sums_interval_v1`.** For n, I is every triple of distinct
two-point reflection orbits {x, s - x} of a common sum s inside [-n, n]. E expands a
block into the wedge of its three first-minus-second orbit differences over sorted
triples of points. The columns are the four-times block totals of dL(X, Y, n) for the
pencils of verification/check_pencils.py at radius n - 1, with every auxiliary orbit.
`window` prints the table row; with --certificates DIR it also replays the native rank
certificates W.json, A.json and A_out.json there with verification/check_linear.py, on
matrices it rebuilds itself.

**Joint cancellation (B10).** `joint_cancellation(H, G, x, D)` separates a failed cycle
(GHx != 0), a fixed-pencil case (Hx = 0), cancellation only after identification
(Hx != 0, GHx = 0, with the shared rows), and, given allowed changes D with GHD = 0,
a replayed separately cancelling representative x - Dy or a persisting residual.
`traces` checks triangle_projection and singleton_common_mark on free labels and lists
the geometric obligations that stay open.

Scope: a finite coordinate statement for one n. Nothing is claimed for n = 9 or for an
infinite family.
"""
from collections import Counter
from fractions import Fraction
from itertools import combinations
from math import gcd, lcm
import importlib.util
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent


class Rejected(ValueError):
    pass


def require(ok, why):
    if not ok:
        raise Rejected(why)


def _exact(value):
    return value if type(value) in (int, Fraction) else Fraction(value)


def _primitive(v):
    """Divide out a common integer factor without changing the column span over Q."""
    content = gcd(*v.values())
    return {i: x // content for i, x in v.items()} if content > 1 else v


def _ranks(columns, inside):
    """Compute full and exterior ranks together by exact sparse column elimination.

    All exterior coordinates precede every inside coordinate. A basis column
    with an inside pivot therefore restricts to zero on the exterior. The
    remaining columns retain distinct leading pivots after restriction and
    span the projected image, since we used only column operations.
    """
    columns = sorted(columns, key=len)
    frequency = Counter(label for col in columns for label in col)
    # Within each part, try rare rows first to limit fill. Replace a pivot
    # with a shorter column at the same row whenever possible.
    order = sorted(frequency, key=lambda r: (r in inside, frequency[r]))
    index = {r: i for i, r in enumerate(order)}
    exterior = sum(r not in inside for r in order)
    basis = {}
    for column in columns:
        q = {index[r]: _exact(x) for r, x in column.items()}
        scale = lcm(*(x.denominator for x in q.values()))
        v = _primitive({i: x.numerator * (scale // x.denominator) for i, x in q.items() if x})
        while v:
            p = min(v)
            u = basis.get(p)
            if u is None:
                basis[p] = v
                break
            if len(v) < len(u):
                u, v = v, u
                basis[p] = u
            # Eliminate p with a primitive multiple of u[p] v - v[p] u.
            # The leading row strictly increases unless v becomes zero.
            a, b = u[p], v[p]
            g = gcd(a, b)
            a, b = a // g, b // g
            if a < 0:
                a, b = -a, -b
            if a != 1:
                v = {i: a * x for i, x in v.items()}
            for i, x in u.items():
                y = v.get(i, 0) - b * x
                if y:
                    v[i] = y
                else:
                    v.pop(i, None)
            v = _primitive(v)
    return len(basis), sum(p < exterior for p in basis)


def rank(columns):
    """Exact rank over Q of sparse columns {row: value}."""
    return _ranks(columns, frozenset())[0]


def coverage(inside, columns, next_map):
    """The generic rule. Labels must be hashable and mutually comparable."""
    inside = list(inside)
    require(len(set(inside)) == len(inside), "inside coordinates repeat")
    inner = set(inside)
    union = set(inside).union(*columns)
    outside = sorted(union - inner)
    missing_map = [label for label in sorted(union) if label not in next_map]
    require(not missing_map, f"the next map is undefined at {missing_map[:1]}")
    for j, column in enumerate(columns):
        product = {}
        for label, value in column.items():
            value = _exact(value)
            for row, e in next_map[label].items():
                product[row] = product.get(row, 0) + _exact(e) * value
        bad = sorted(r for r, v in product.items() if v)
        require(not bad, f"column {j} is outside the kernel of the next map: first nonzero row {bad[:1]}")
    rank_w = rank([next_map[label] for label in inside])
    rank_a, rank_out = _ranks(columns, inner)
    wanted = len(inside) - rank_w
    covered = rank_a - rank_out
    require(0 <= covered <= wanted, f"covered {covered} contradicts wanted {wanted}: containment fails")
    return {"inside": len(inside), "outside": len(outside), "columns": len(columns), "rank_W": rank_w,
            "rank_A": rank_a, "rank_out": rank_out, "wanted": wanted, "covered": covered,
            "missing": wanted - covered}


# --- the Beilinson-Soule window ---------------------------------------------------------

def _pencils():
    spec = importlib.util.spec_from_file_location("_relative_check_pencils", HERE / "check_pencils.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def sort_sign(seq):
    inversions = sum(1 for i in range(len(seq)) for j in range(i + 1, len(seq)) if seq[i] > seq[j])
    return -1 if inversions % 2 else 1


def inside_blocks(n):
    out = []
    for s in range(-2 * n, 2 * n + 1):
        orbits = [(x, s - x) for x in range(-n, n + 1) if x < s - x <= n]
        out.extend((s, triple) for triple in combinations(orbits, 3))
    return sorted(out)


def wedge(block):
    """The wedge of the three first-minus-second orbit differences, over sorted triples."""
    _, orbits = block
    require(len({p for o in orbits for p in o}) == 6, "the orbits of a block must be disjoint")
    column = {}
    for bits in range(8):
        points = tuple(o[(bits >> k) & 1] for k, o in enumerate(orbits))
        key = tuple(sorted(points))
        column[key] = column.get(key, 0) + (-1) ** bin(bits).count("1") * sort_sign(points)
    return {k: v for k, v in column.items() if v}


def window_inputs(n):
    require(n >= 2, "the window needs n >= 2")
    cp = _pencils()
    params = list(cp.pencil_pairs(n - 1))
    columns = [cp.block_totals(cp.differential(cp.lift(X, Y, n))) for X, Y in params]
    inside = inside_blocks(n)
    union = set(inside).union(*columns)
    return inside, columns, {label: wedge(label) for label in union}, params


def window_matrices(inside, columns):
    """W, A and A_out as sparse-matrix-v1 documents on sorted labels."""
    inner = set(inside)
    union = sorted(set(inside).union(*columns))
    triples = sorted({t for b in inside for t in wedge(b)})
    t_index = {t: i for i, t in enumerate(triples)}
    W = {"format": "encabulator/sparse-matrix-v1", "rows": len(triples), "columns": len(inside),
         "entries": sorted([t_index[t], j, str(v)] for j, b in enumerate(inside) for t, v in wedge(b).items())}
    u_index = {u: i for i, u in enumerate(union)}
    A = {"format": "encabulator/sparse-matrix-v1", "rows": len(union), "columns": len(columns),
         "entries": sorted([u_index[r], j, str(v)] for j, c in enumerate(columns) for r, v in c.items())}
    outside = [u for u in union if u not in inner]
    o_index = {u: i for i, u in enumerate(outside)}
    A_out = {"format": "encabulator/sparse-matrix-v1", "rows": len(outside), "columns": len(columns),
             "entries": sorted([o_index[r], j, str(v)] for j, c in enumerate(columns) for r, v in c.items()
                               if r not in inner)}
    return {"W": W, "A": A, "A_out": A_out}


def check_window(n, certificates=None):
    inside, columns, next_map, params = window_inputs(n)
    result = dict(coverage(inside, columns, next_map), n=n, pencils=len(params))
    if certificates is not None:
        spec = importlib.util.spec_from_file_location("_relative_check_linear", HERE / "check_linear.py")
        linear = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(linear)
        replayed = {}
        for name, matrix in window_matrices(inside, columns).items():
            cert = json.loads((Path(certificates) / f"{name}.json").read_bytes())
            try:
                replay = linear.check(cert, matrix=matrix)
            except (linear.Rejected, KeyError, TypeError) as error:
                raise Rejected(f"the rank certificate {name} does not replay: {error}") from None
            replayed[name] = replay["rank"]
        require((replayed["W"], replayed["A"], replayed["A_out"]) ==
                (result["rank_W"], result["rank_A"], result["rank_out"]),
                "a native rank certificate disagrees with the exact ranks")
        result["certificates"] = replayed
    return result


# --- B10: joint cancellation across pencils ---------------------------------------------

def _apply(matrix, vector):
    """matrix as {column: {row: value}} applied to {column: value}."""
    out = {}
    for j, x in vector.items():
        for r, v in matrix.get(j, {}).items():
            out[r] = out.get(r, 0) + Fraction(v) * Fraction(x)
    return {r: v for r, v in out.items() if v}


def _compose(G, H):
    return {j: _apply(G, col) for j, col in H.items()}


def _solve(columns, target):
    """Exact y with sum y_k columns[k] = target, or None. Columns are {row: value} dicts."""
    basis, combos = {}, {}
    for k, col in enumerate(columns):
        v, combo = {r: Fraction(x) for r, x in col.items() if x}, {k: Fraction(1)}
        for p in sorted(basis):
            f = v.get(p)
            if f:
                for r, x in basis[p].items():
                    v[r] = v.get(r, 0) - f * x
                for c, x in combos[p].items():
                    combo[c] = combo.get(c, 0) - f * x
                v = {r: x for r, x in v.items() if x}
        if v:
            p = min(v)
            inv = 1 / v[p]
            basis[p] = {r: x * inv for r, x in v.items()}
            combos[p] = {c: x * inv for c, x in combo.items()}
    t, y = {r: Fraction(x) for r, x in target.items() if x}, {}
    for p in sorted(basis):
        f = t.get(p)
        if f:
            for r, x in basis[p].items():
                t[r] = t.get(r, 0) - f * x
            for c, x in combos[p].items():
                y[c] = y.get(c, 0) + f * x
            t = {r: x for r, x in t.items() if x}
    return None if t else {c: x for c, x in y.items() if x}


def joint_cancellation(H, G, x, D=None):
    """H: relative cells -> local rows with pencil identity; G: local rows -> canonical faces.

    H and G are {column: {row: value}}; G must name every local row it identifies, and
    rows it does not name stay separate canonical faces of their own. D, when given, is
    a list of allowed five-boundary changes as relative-cell vectors. Returns the
    strongest replayed proposition with the residuals and the rank difference.
    """
    rows = sorted({r for col in H.values() for r in col}, key=repr)
    Gfull = {r: G.get(r, {("unidentified", r): 1}) for r in rows}
    Hx = _apply(H, x)
    GHx = _apply(Gfull, Hx)
    GH = _compose(Gfull, H)
    extra = rank(list(H.values())) - rank(list(GH.values()))
    result = {"Hx": Hx, "GHx": GHx, "extra_directions": extra,
              "extra_meaning": "rank H - rank GH, a difference of kernel dimensions before quotienting by boundaries"}
    if GHx:
        return dict(result, status="failed_cycle", first_nonzero=sorted(GHx, key=repr)[0])
    if not Hx:
        return dict(result, status="fixed_pencil_eligible")
    result = dict(result, status="joint_cancellation_only",
                  shared_rows={str(f): [[str(r), str(Hx[r])] for r in sorted(Hx, key=repr)
                                        if f in Gfull[r]] for f in sorted({f for r in Hx for f in Gfull[r]}, key=repr)})
    if D is None:
        return result
    for k, change in enumerate(D):
        require(not _apply(GH, change), f"allowed change {k} is not a boundary in canonical faces")
    y = _solve([_apply(H, change) for change in D], Hx)
    if y is None:
        return dict(result, status="local_residual_persists")
    reduced = dict(x)
    for k, coefficient in y.items():
        for cell, v in D[k].items():
            reduced[cell] = reduced.get(cell, 0) - coefficient * Fraction(v)
    reduced = {c: v for c, v in reduced.items() if v}
    require(not _apply(H, reduced), "the reduced representative does not cancel locally")
    return dict(result, status="separately_cancelling_representative", y={k: str(v) for k, v in y.items()},
                representative={str(c): str(v) for c, v in reduced.items()})


# --- B10: formal trace checks with free labels -----------------------------------------

class Label(tuple):
    """Integer coefficients over independent point labels, ordered lexicographically."""

    def __add__(self, other):
        require(len(self) == len(other), "labels of different rank")
        return Label(a + b for a, b in zip(self, other))

    def __radd__(self, other):
        require(other == 0, "only 0 + label is defined")
        return self

    def __neg__(self):
        return Label(-a for a in self)

    def __sub__(self, other):
        return self + (-other)


def _free_pencils():
    """A private copy of check_pencils.py that accepts free labels as marks."""
    spec = importlib.util.spec_from_file_location("_relative_free_pencils", HERE / "check_pencils.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.integer = lambda x: type(x) is int or isinstance(x, Label)
    return module


def _block(out, s, a, b, c, value):
    """Four-times block coordinate of the oriented quadruple orbits of a, b, c at sum s."""
    pairs = [(a, s - a), (b, s - b), (c, s - c)]
    if len({p for pair in pairs for p in pair}) < 6:
        return
    for k, (p, q) in enumerate(pairs):
        if q < p:
            pairs[k], value = (q, p), -value
    key = (s, tuple(sorted(pairs)))
    out[key] = out.get(key, 0) + sort_sign(pairs) * value
    if not out[key]:
        del out[key]


def triangle_formula(F, G):
    """The nine cyclic rotation pairs with the three signed wedge terms of the projected cell."""
    h = sum(F)
    require(h == sum(G), "the triples have different sums")
    out = {}
    for i in range(3):
        a, b, c = F[i:] + F[:i]
        for j in range(3):
            d, e, f = G[j:] + G[:j]
            _block(out, a + b, a, d, e, 1)
            _block(out, d + e, d, a, b, 1)
            _block(out, a + d, a, h - b - e, h - c - e, -1)
    return out


def _restriction(blocks):
    out = {}
    for (s, pairs), v in blocks.items():
        _block(out, s - s, *(x - y for x, y in pairs), v)
    return out


def _determinants(F, G):
    from itertools import permutations
    out = {}
    for i in permutations(range(3)):
        for j in permutations(range(3)):
            a, b, c = (F[k] for k in i)
            d, e, f = (G[k] for k in j)
            r, ell, m = a - d, b - c, e - f
            sign = sort_sign(i) * sort_sign(j)
            zero = r - r
            _block(out, zero, r, ell + m, ell - m, sign)
            _block(out, zero, ell, r + m, r - m, sign)
            _block(out, zero, m, ell + r, ell - r, sign)
    return out


def check_triangle():
    """triangle_projection on six independent labels a, b, c, d, e, w."""
    from itertools import permutations
    a, b, c, d, e, w = (Label(int(i == j) for i in range(6)) for j in range(6))
    F, G = (a, b, c), (d, e, a + b + c - d - e)
    blocks = triangle_formula(F, G)
    require(blocks, "the formula vanishes")
    require(triangle_formula(G, F) == blocks, "the formula is not symmetric under interchange")
    require(not triangle_formula(F, (a, d, b + c - d)), "an overlapping pair does not give zero")
    orderings = 0
    for i in permutations(range(3)):
        for j in permutations(range(3)):
            U, V = tuple(F[k] for k in i), tuple(G[k] for k in j)
            sign = sort_sign(i) * sort_sign(j)
            require(triangle_formula(U, V) == {k: sign * v for k, v in blocks.items()},
                    f"ordering {i}, {j} breaks alternation")
            orderings += 1
    require(_determinants(F, G) == {k: 4 * v for k, v in _restriction(blocks).items()},
            "the determinant restriction identity fails")
    cp = _free_pencils()
    X, Y = tuple(sorted(F)), tuple(sorted(G))
    projected = cp.block_totals(cp.differential(cp.lift(X, Y, w)))
    require(projected == {k: 4 * v for k, v in triangle_formula(X, Y).items()},
            "the projected differential is not four times the formula")
    return {"blocks": len(blocks), "orderings": orderings, "projection_factor": 4}


def _deletions(seq):
    for i, x in enumerate(seq):
        yield x, seq[:i] + seq[i + 1:], -1 if i % 2 else 1


def singleton(S, lam):
    """SINGLETON (1) reduced by simplex boundaries must equal the reflected-mask sum (2)."""
    def triple(out, a, b, marks, value):
        require(len(set(marks)) == 3, "a triple needs distinct marks")
        inside = [u for u in {a, b} if u in marks]
        if len(inside) == 2:
            data = ()
        elif inside:
            t = inside[0]
            other = a + b - t
            data = (t, min(other, sum(marks) - t - other))
        else:
            data = tuple(sorted((a, b)))
        key = (len(inside), data, tuple(sorted(marks)))
        out[key] = out.get(key, 0) + sort_sign(marks) * value
        if not out[key]:
            del out[key]

    def simplex(out, a, b, marks, value):
        for _, rest, sign in _deletions(marks):
            triple(out, a, b, rest, value * sign)

    mu = sum(S) - lam
    actual, expected = {}, {}
    for i, (x, U, sx) in enumerate(_deletions(S)):
        v, w = lam - x, mu - x
        triple(actual, U[0], U[1], U, sx)
        triple(actual, v, w, U, sx)
        simplex(actual, v, w, (v,) + U, -sx)
        for j, (y, V, sy) in enumerate(_deletions(U)):
            if j >= i:
                simplex(actual, v, lam - y, (v, lam - y) + V, sx * sy)
        for mask in ((0, 0, 0), (0, 1, 1), (1, 0, 1), (1, 1, 0)):
            marks = tuple(lam - u if flip else u for u, flip in zip(U, mask))
            triple(expected, marks[0], marks[1], marks, sx)
    require(actual == expected, "the reduction of (1) differs from (2)")
    return expected


def check_singleton():
    a, b, c, d, e, w = (Label(int(i == j) for i in range(6)) for j in range(6))
    total = {}
    for _, S, sign in _deletions((a, b, c, d, e)):
        for key, value in singleton(S, w).items():
            total[key] = total.get(key, 0) + sign * value
    require(not any(total.values()), "the five deletions do not cancel")
    double = singleton((1, 2, 3, 10), 8)
    fixed = singleton((1, 2, 3, 4), 2)
    return {"five_deletions": "cancel", "double_residual_root": len(double), "fixed_mark": len(fixed)}


OPEN_OBLIGATIONS = [
    {"rule": "defect4_prepend", "source": "BS DESCENT.md section 1", "status": "open",
     "finite_replay": "verification/check_descent.py",
     "needs": "the geometric premises: the saturated degree-two line, the zero of M -> A and nonsplitting"},
    {"rule": "defect3_local", "source": "BS DESCENT.md section 2", "status": "open",
     "finite_replay": "verification/check_descent.py",
     "needs": "the geometric premises: the evaluation and fibre lifts, the pencil fibres and the 2+2 removal"},
    {"rule": "reflection_acts_by_minus_one", "source": "BS SINGLETON.md assumption 1", "status": "open"},
    {"rule": "defect_two_image_vanishes", "source": "BS SINGLETON.md assumption 2", "status": "open"},
    {"rule": "general_cross_pencil_cancellation", "source": "BS PR 11", "status": "open"},
]


def read_case(doc):
    require(isinstance(doc, dict) and doc.get("format") == "encabulator/relative-image-case-v1"
            and set(doc) == {"format", "inside", "columns", "next"}, "unknown case layout")

    def values(mapping):
        require(isinstance(mapping, dict), "a sparse map is an object")
        out = {}
        for k, v in mapping.items():
            require(isinstance(v, (int, str)) and not isinstance(v, bool), "values are integers or rational strings")
            q = Fraction(v)
            require(q != 0, "zero entries are not stored")
            out[k] = q
        return out
    inside = doc["inside"]
    require(isinstance(inside, list) and all(isinstance(i, str) for i in inside), "inside labels are strings")
    columns = [values(c) for c in doc["columns"]]
    next_map = {k: values(v) for k, v in doc["next"].items()}
    return inside, columns, next_map


def main(argv):
    if argv[:1] == ["traces"]:
        try:
            result = {"triangle_projection": check_triangle(), "singleton_common_mark": check_singleton(),
                      "open_obligations": OPEN_OBLIGATIONS}
        except Rejected as error:
            print(json.dumps({"error": f"rejected: {error}", "kind": "certificate_rejected"}))
            return 1
        print(json.dumps(dict(result, checked=True), separators=(",", ":"), sort_keys=True))
        return 0
    if len(argv) < 2 or argv[0] not in ("case", "window"):
        print(__doc__, file=sys.stderr)
        return 2
    try:
        if argv[0] == "case":
            result = coverage(*read_case(json.loads(Path(argv[1]).read_bytes())))
        else:
            certificates = argv[argv.index("--certificates") + 1] if "--certificates" in argv else None
            result = check_window(int(argv[1]), certificates)
    except (Rejected, KeyError, TypeError, ValueError) as error:
        print(json.dumps({"error": f"rejected: {error}", "kind": "certificate_rejected"}))
        return 1
    print(json.dumps(dict(result, checked=True), separators=(",", ":"), sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
