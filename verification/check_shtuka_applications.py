"""Independent exact replay for the finite weighted-jet, division and trace tools.

Coordinates are column lists. A submitted basis may differ from the reviewer's
basis, but it must be independent and span precisely the requested subspace.
No native construction or external algebra package is used by this reviewer.
"""
from fractions import Fraction as Q
from math import comb


def _list(c, items, cap, length=None):
    c.need(type(items) is list and len(items) <= cap and
           (length is None or len(items) == length), "array size")
    return items


def _vector(c, raw, n, bits=4096):
    return [c.scalar(x, bits) for x in _list(c, raw, n, n)]


def _cols(c, raw, n, cap, count=None, bits=96):
    a = c.columns(raw, cap, n, bits)
    c.need(all(len(v) == n for v in a) and (count is None or len(a) == count),
           "matrix dimensions")
    return a


def _eye(n):
    return [[Q(int(i == j)) for i in range(n)] for j in range(n)]


def _dot(x, y):
    return sum((a * b for a, b in zip(x, y, strict=True)), Q(0))


def _lin(columns, weights, rows):
    return [sum((v[i] * w for v, w in zip(columns, weights, strict=True) if w), Q(0))
            for i in range(rows)]


def _product(a, b):
    return [_lin(a, v, len(a)) for v in b]


def _eliminate(rows, width):
    """Gauss-Jordan on rows, retaining any augmented coordinates."""
    a = [v[:] for v in rows]
    pivots = []
    for j in range(width):
        i = len(pivots)
        candidate = next((h for h in range(i, len(a)) if a[h][j]), None)
        if candidate is None:
            continue
        a[i], a[candidate] = a[candidate], a[i]
        a[i] = [x / a[i][j] for x in a[i]]
        for k, row in enumerate(a):
            if k != i and row[j]:
                a[k] = [x - row[j] * y for x, y in zip(row, a[i], strict=True)]
        pivots.append(j)
    return a[:len(pivots)], pivots


def _null(rows, n):
    reduced, pivots = _eliminate(rows, n)
    basis = []
    for j in range(n):
        if j in pivots:
            continue
        col = [Q(0)] * n
        col[j] = Q(1)
        for row, i in zip(reduced, pivots, strict=True):
            col[i] = -row[j]
        basis.append(col)
    return basis


def _inverse(c, a):
    n = len(a)
    out, pivots = _eliminate([x + v for x, v in zip(a, _eye(n), strict=True)], n)
    c.need(len(pivots) == n, "singular basis")
    return [row[n:] for row in out]


def _basis(c, raw, expected, n):
    basis = _cols(c, raw, n, n, bits=4096)
    c.need(c.rank(basis) == len(basis) and c.span_equal(basis, expected), "wrong subspace")
    return basis


def _frame(c, f, n):
    c.fields(f, "levels basis")
    levels = [c.integer(i, 0, 16) for i in _list(c, f["levels"], n, n)]
    basis = _cols(c, f["basis"], n, n, n)
    c.need(c.rank(basis) == n, "singular frame")
    return levels, basis


def _jet_rows(c, source, bands, cutoff):
    c.fields(source, "dimension order sites")
    n = c.integer(source["dimension"], 1, 12)
    order = c.integer(source["order"], 1, 12 // n)
    width = n * order
    sites = _list(c, source["sites"], 12)
    c.need(bool(sites), "empty sites")
    c.fields(bands, "n cuts states")
    c.same(bands["n"], width)
    c.same(bands["cuts"], [str(k + 1) for k in range(len(sites) + 1)])
    states = _list(c, bands["states"], 12, len(sites))
    measurements = []
    for site, state in zip(sites, states, strict=True):
        c.fields(site, "at frame")
        t = None if site["at"] is None else c.scalar(site["at"])
        grades, basis = _frame(c, site["frame"], n)
        levels, lifted = _frame(c, state, width)
        # Compare each ordered component to the closed-form Taylor expansion.
        for h, (a, v) in enumerate(zip(levels, lifted, strict=True)):
            j, k = divmod(h, n)
            c.need(a == grades[k] + j, "wrong lifted grade")
            for r in range(order):
                if t is None:
                    coefficient = Q(int(r == order - 1 - j))
                else:
                    coefficient = comb(j, r) * (-t) ** (j-r) if r <= j else Q(0)
                c.need(v[r*n:(r+1)*n] == [coefficient * x for x in basis[k]], "wrong lifted basis")
        if cutoff is not None:
            inverse = _inverse(c, lifted)
            measurements.extend([[u[i] for u in inverse] for i, g in enumerate(levels) if g < cutoff])
    return width, measurements


def _batch(retained, targets):
    def sparse(v):
        return [[f"r{i}", str(x)] for i, x in enumerate(v) if x]

    return dict(format="encabulator/solver-goal-v1", kind="relation.batch",
                method="shared_reduction", ring="Q",
                variables=[f"m{j}" for j in range(len(retained))],
                blocks=[dict(id="jet", columns=list(map(sparse, retained)),
                             targets=list(map(sparse, targets)))])


def _jets(c, op, d, r):
    erasure = op == "jets_erasure"
    one = erasure and "export_lost" in d
    c.fields(d, "source level export_lost" if one else "source level" if erasure else "source")
    c.fields(r, "source bands measurements common common_dimension panels" if erasure else "source bands")
    c.same(r["source"], d["source"])
    level = c.integer(d["level"], 0, 17) if erasure else None
    n, rows = _jet_rows(c, d["source"], r["bands"], level)
    if not erasure:
        return
    c.same(r["measurements"], c.text(rows))
    export = c.integer(d["export_lost"], 0, len(rows) - 1) if one else None
    rank = c.rank(rows)
    separators = []
    for lost, panel in enumerate(_list(c, r["panels"], 144, len(rows))):
        c.fields(panel, "lost rank decoder separator goals")
        c.same(panel["lost"], lost)
        kept = rows[:lost] + rows[lost+1:]
        if panel["separator"] is None:
            decoder = _vector(c, panel["decoder"], len(kept))
            c.need(_lin(kept, decoder, n) == rows[lost], "invalid erasure decoder")
            c.same(panel["rank"], rank)
        else:
            c.need(panel["decoder"] is None, "two erasure witnesses")
            y = _vector(c, panel["separator"], n)
            c.need(_dot(y, rows[lost]) == 1 and not any(_dot(y, x) for x in kept),
                   "invalid erasure separator")
            separators.append(y)
            c.same(panel["rank"], rank - 1)
        batches = []
        if kept and (export is None or lost == export):
            batches = [_batch(kept, rows[j:j+64]) for j in range(0, len(rows), 64)]
        c.same(panel["goals"], batches)
    # Each separator restricts to a different unit functional on the measured
    # rows. Their common kernel inside that span has rank minus their count.
    dimension = rank - len(separators)
    c.same(r["common_dimension"], dimension)
    common = _cols(c, r["common"], n, n, dimension, bits=4096)
    c.need(c.rank(common) == dimension and c.rank(rows + common) == rank and
           not any(_dot(y, x) for y in separators for x in common), "wrong common recovery")


def _sites(c, values):
    out = {}
    for pair in _list(c, values, 16):
        t, k = _list(c, pair, 2, 2)
        t = c.scalar(t)
        c.need(not out or t > max(out), "unordered sites")
        out[t] = c.integer(k, 1, 16)
    c.need(sum(out.values()) <= 16, "total multiplicity")
    return out


def _table(p):
    return [[str(t), k] for t, k in sorted(p.items())]


def _poly(c, raw, bits=4096):
    out = {}
    for term in _list(c, raw, 561):
        i, j, x = _list(c, term, 3, 3)
        i = c.integer(i, 0, 32)
        j = c.integer(j, 0, 32 - i)
        v = c.scalar(x, bits)
        c.need(v != 0 and (not out or (i, j) > next(reversed(out))), "invalid monomial")
        out[i, j] = v
    return out


def _sum(*polys):
    t = {}
    for p in polys:
        for i, x in p.items():
            t[i] = t.get(i, 0) + x
    return {i: x for i, x in t.items() if x}


def _mul(a, b):
    t = {}
    for (i, j), x in a.items():
        for (k, l), y in b.items():
            m = (i+k, j+l)
            t[m] = t.get(m, 0) + x*y
    return {i: x for i, x in t.items() if x}


def _omega(coeff, sites):
    out = {(0, 0): Q(1)}
    for t, k in sites.items():
        for _ in range(k):
            out = _mul(out, {(1, 0): coeff[0], (0, 1): coeff[1], (0, 0): -t})
    return out


def _degree(p):
    return max((i+j for i, j in p), default=-1)


def _form(c, f):
    c.fields(f, "coefficients axis sites")
    c.need(f["axis"] in ("x", "y"), "division axis")
    axis = 0 if f["axis"] == "x" else 1
    coeff = _vector(c, f["coefficients"], 2, 96)
    c.need(coeff[axis] != 0, "zero pivot")
    return axis, coeff, _sites(c, f["sites"])


def _inclusion(c, d, r):
    c.fields(d, "a b c d cap")
    c.fields(r, "status first second remainder required upstream_sufficient")
    a, b, aux, diagonal = [_sites(c, d[k]) for k in ("a", "b", "c", "d")]
    cap = c.integer(d["cap"], 0, 33)
    required = {}
    for u, i in a.items():
        for v, j in b.items():
            required[u+v] = max(required.get(u+v, 0), i+j-1)
    c.same(r["required"], _table(required))
    c.same(r["upstream_sufficient"], all(diagonal.get(t, 0) > k for t, k in required.items()))
    degree = sum(aux.values()) + sum(diagonal.values())
    first, second, rem = (_poly(c, r[k]) for k in ("first", "second", "remainder"))
    if degree >= cap:
        c.need(r["status"] == "vacuous" and not first and not second and not rem,
               "bad vacuity claim")
        return
    exact = all(diagonal.get(t, 0) >= k for t, k in required.items())
    c.same(r["status"], "included" if exact else "obstructed")
    c.need(bool(rem) != exact, "incorrect obstruction")
    x = _omega([1, 0], a)
    y = _omega([0, 1], aux)
    bc = _mul(y, _omega([0, 1], b))
    g = _mul(y, _omega([1, 1], diagonal))
    c.need(all(i < _degree(x) for i, _ in second) and
           all(i < _degree(x) and j < _degree(bc) for i, j in rem), "unreduced normal form")
    lhs = _mul(x, first), _mul(bc, second), rem
    c.need(max(map(_degree, lhs)) <= degree and _sum(*lhs) == g, "wrong inclusion identity")


def _division(c, op, d, r):
    if op == "division_inclusion":
        return _inclusion(c, d, r)
    if op == "division_split":
        c.fields(d, "divisor input independent cap")
        c.fields(r, "quotient remainder quotient_cofactor remainder_cofactor")
        axis, coeff, sites = _form(c, d["divisor"])
        original = _poly(c, d["input"], 96)
        c.need(_degree(original) < c.integer(d["cap"], 0, 33), "degree cap")
        factor = _omega([axis, 1-axis], _sites(c, d["independent"]))
        quotient, rem, qc, rc = (_poly(c, r[k]) for k in
                                 ("quotient", "remainder", "quotient_cofactor", "remainder_cofactor"))
        unit = coeff[axis] ** sum(sites.values())
        monic = {ij: x / unit for ij, x in _omega(coeff, sites).items()}
        product = _mul(monic, quotient)
        c.need(max(_degree(product), _degree(rem)) <= _degree(original) and
               all(ij[axis] < _degree(monic) for ij in rem) and _sum(product, rem) == original,
               "wrong quotient or remainder")
        c.need(_mul(factor, qc) == quotient and _mul(factor, rc) == rem, "lost independent factor")
    elif op == "division_intersection":
        c.fields(d, "form other")
        c.fields(r, "sites generator")
        _, coeff, sites = _form(c, d["form"])
        for t, k in _sites(c, d["other"]).items():
            sites[t] = max(sites.get(t, 0), k)
        c.same(r["sites"], _table(sites))
        c.need(_poly(c, r["generator"]) == _omega(coeff, sites), "wrong intersection")
    else:
        c.need(op == "division_normalize", "unsupported division operation")
        c.fields(d, "form")
        axis, coeff, sites = _form(c, d["form"])
        c.fields(r, "coefficients sites multiplier monic")
        pivot = coeff[axis]
        c.same(r["coefficients"], [str(x / pivot) for x in coeff])
        c.same(r["sites"], _table({t / pivot: k for t, k in sites.items()}))
        unit = pivot ** sum(sites.values())
        c.same(r["multiplier"], str(unit))
        monic = _poly(c, r["monic"])
        c.need({ij: unit*x for ij, x in monic.items()} == _omega(coeff, sites), "wrong normalization")


def _relation(c, raw):
    c.fields(raw, "source target generators")
    a = c.integer(raw["source"], 0, 16)
    b = c.integer(raw["target"], 0, 16)
    return a, b, _cols(c, raw["generators"], a + b, 32)


def _relations(c, op, d, r):
    keys = {"relation_compose": "relation next", "relation_converse": "relation",
            "relation_image": "relation subspace", "relation_inverse_image": "relation subspace"}
    c.need(op in keys, "unknown relation operation")
    c.fields(d, keys[op])
    a, b, generators = _relation(c, d["relation"])
    if op in ("relation_converse", "relation_inverse_image"):
        generators = [v[a:] + v[:a] for v in generators]
        a, b = b, a
    if op == "relation_converse":
        c.same(r, dict(source=a, target=b, generators=c.text(generators)))
        return
    # Compute defining equations in the ambient space rather than solving for
    # coefficients in the submitted generating sets.
    equations = _null(generators, a+b)
    if op == "relation_compose":
        middle, z, following = _relation(c, d["next"])
        c.need(middle == b, "different middle spaces")
        laws = [v + [Q(0)]*z for v in equations]
        laws.extend([[Q(0)]*a + w for w in _null(following, b+z)])
        projected = [v[:a] + v[a+b:] for v in _null(laws, a+b+z)]
        c.fields(r, "source target generators")
        c.same(r["source"], a)
        c.same(r["target"], z)
        _basis(c, r["generators"], projected, a+z)
        return
    c.fields(r, "image vertical domain_intersection kernel_intersection")
    subspace = _cols(c, d["subspace"], a, 32)
    equations.extend([v + [Q(0)]*b for v in _null(subspace, a)])
    pairs = _null(equations, a+b)
    image = _basis(c, r["image"], [v[a:] for v in pairs], b)
    dom = _basis(c, r["domain_intersection"], [v[:a] for v in pairs], a)
    ker = _basis(c, r["kernel_intersection"], _null([v[:a] for v in equations], a), a)
    vert = _basis(c, r["vertical"], _null([v[a:] for v in equations], b), b)
    c.need(len(image) + len(ker) == len(dom) + len(vert), "relation dimension")


def _matrices(c, raw, n, limit):
    return [_cols(c, v, n, n, n) for v in _list(c, raw, limit)]


def _action(c, d, r):
    c.fields(d, "frame operators flags")
    c.fields(r, "noncommuting unstable")
    n = len(_list(c, d["frame"], 12))
    frame = _cols(c, d["frame"], n, n, n)
    c.need(n > 0 and c.rank(frame) == n, "singular frame")
    operators = _matrices(c, d["operators"], n, 16)
    flags = [_frame(c, f, n) for f in _list(c, d["flags"], 12)]
    c.same(r["noncommuting"], [i for i, a in enumerate(operators)
                               if _product(a, frame) != _product(frame, a)])
    reports = _list(c, r["unstable"], len(operators) * len(flags) * 16)
    index = 0
    for i, a in enumerate(operators):
        for j, (levels, basis) in enumerate(flags):
            for grade in range(1, max(levels) + 1):
                space = [v for level, v in zip(levels, basis, strict=True) if level >= grade]
                moved = [[_dot(x, v) for x in a] for v in space]
                if c.rank(space + moved) == len(space):
                    continue
                c.need(index < len(reports), "missing instability")
                w = reports[index]
                index += 1
                c.fields(w, "operator flag grade moved separator")
                c.same([w["operator"], w["flag"], w["grade"]], [i, j, grade])
                x = _vector(c, w["moved"], n)
                y = _vector(c, w["separator"], n)
                c.need(x in moved and _dot(x, y) == 1 and not any(_dot(y, u) for u in space),
                       "invalid instability witness")
    c.need(index == len(reports), "unexpected instability")



def _flatten(matrix):
    return [x for v in matrix for x in v]


def _trace(matrix):
    return sum((v[i] for i, v in enumerate(matrix)), Q(0))


def _readings(x, panel):
    return [_trace(_product(x, z)) for z in panel]


def _transfer(c, evidence, src, dst, p, inverse):
    """Test transport on a basis of unknown matrices, or verify a counterexample."""
    n = len(p)
    if type(evidence) is dict and "map" in evidence:
        c.fields(evidence, "map")
        decoder = _cols(c, evidence["map"], len(dst), 32, len(src), bits=4096)
        for unit in _eye(n*n):
            x = [unit[i:i+n] for i in range(0, n*n, n)]
            moved = _product(_product(p, x), inverse)
            actual = _lin(decoder, _readings(x, src), len(dst))
            c.need(actual == _readings(moved, dst), "invalid observation decoder")
        return decoder
    c.fields(evidence, "probe delta")
    index = c.integer(evidence["probe"], 0, len(dst) - 1)
    delta = _cols(c, evidence["delta"], n, n, n, bits=4096)
    moved = _product(_product(p, delta), inverse)
    c.need(not any(_readings(delta, src)) and _trace(_product(moved, dst[index])) == 1,
           "invalid invisible perturbation")
    return None


def _transport(c, d, r):
    c.fields(d, "conjugator source target")
    c.fields(r, "equivalent forward reverse")
    n = len(_list(c, d["conjugator"], 4))
    c.need(n > 0, "empty conjugator")
    p = _cols(c, d["conjugator"], n, n, n)
    inverse = _inverse(c, p)
    src, dst = (_matrices(c, d[k], n, 32) for k in ("source", "target"))
    u = _transfer(c, r["forward"], src, dst, p, inverse)
    v = _transfer(c, r["reverse"], dst, src, inverse, p)
    both = u is not None and v is not None
    c.same(r["equivalent"], both)
    if both:
        # Redundant panels require identities only on attainable readings.
        for panel, f, g in ((src, u, v), (dst, v, u)):
            for readings in zip(*map(_flatten, panel), strict=True):
                moved = _lin(f, readings, len(g))
                c.need(_lin(g, moved, len(f)) == list(readings), "failed round trip")


def _trace_check(c, op, d, r):
    if op == "trace_transport":
        return _transport(c, d, r)
    algebra = op == "trace_form"
    c.need(algebra or op == "trace_scaled_decoder", "unknown trace operation")
    c.fields(d, "algebra" if algebra else "panel scale decoder")
    raw = _list(c, d["algebra" if algebra else "panel"], 32)
    c.need(bool(raw), "empty panel")
    n = len(_list(c, raw[0], 4))
    c.need(n > 0, "empty matrix")
    probes = _matrices(c, raw, n, 32)
    if algebra:
        c.fields(r, "gram radical")
        basis = list(map(_flatten, probes))
        c.need(c.rank(basis) == len(probes), "dependent algebra")
        closure = [_flatten(_eye(n))]
        gram = []
        for x in probes:
            products = [_product(x, y) for y in probes]
            closure.extend(map(_flatten, products))
            gram.append(list(map(_trace, products)))
        c.need(c.rank(basis + closure) == len(basis), "missing unit or closure")
        c.same(r["gram"], c.text(gram))
        _basis(c, r["radical"], _null(gram, len(gram)), len(gram))
        return
    scale = c.scalar(d["scale"])
    decoder = _cols(c, d["decoder"], n*n, 32, len(probes))
    c.need(scale > 0 and scale.denominator == 1 and
           all(x.denominator == 1 for v in decoder for x in v), "nonintegral scaled decoder")
    for unit in _eye(n*n):
        # The requested output is row-ordered, whereas matrices are columns.
        x = [unit[j::n] for j in range(n)]
        recovered = _lin(decoder, _readings(x, probes), n*n)
        c.need(recovered == [a * scale for a in unit], "wrong scaled decoder")
    c.same(r, dict(verified=True, scale=str(scale), entries=n*n))


def check(op, data, result, common):
    if op in ("jets_lift", "jets_erasure"):
        return _jets(common, op, data, result)
    if op.startswith("division_"):
        return _division(common, op, data, result)
    if op.startswith("relation_"):
        return _relations(common, op, data, result)
    if op == "action_inspect":
        return _action(common, data, result)
    return _trace_check(common, op, data, result)
