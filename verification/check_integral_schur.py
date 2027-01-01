"""Independent exact replay for filtered integer cochains. No elimination or search.

Matrices use target rows. The number of columns is carried separately even
when there are no rows. Every calculation is over Z, including both inverses.
"""

import json


def need(test, why):
    if not test:
        raise ValueError(why)


def fields(obj, keys):
    need(type(obj) is dict and obj.keys() == set(keys.split()), "unexpected integral fields")


def size(v, n):
    need(type(v) is list and len(v) == n, "wrong integral extent")
    return v


def same(x, y):
    return json.dumps(x, sort_keys=True) == json.dumps(y, sort_keys=True)


class Arithmetic:
    def __init__(self, bits, work):
        self.bits = min(bits, 4096)
        self.work = work

    def spend(self, n):
        self.work -= n
        if self.work < 0:
            raise OverflowError("insufficient independent integral replay work")

    def scalar(self, v):
        need(type(v) is str and 0 < len(v) <= 1235, "invalid integer encoding")
        x = int(v)
        need(str(x) == v and x.bit_length() <= self.bits, "noncanonical or excessive integer")
        return x

    def vector(self, v, n):
        self.spend(n)
        return [self.scalar(x) for x in size(v, n)]

    def matrix(self, a, m, n):
        return Matrix(self, [self.vector(row, n) for row in size(a, m)], n)

    def zeros(self, m, n):
        return Matrix(self, [[0] * n for _ in range(m)], n)

    def eye(self, n):
        a = self.zeros(n, n)
        for i in range(n):
            a.rows[i][i] = 1
        return a


class Matrix:
    def __init__(self, arith, rows, width):
        self.arith, self.rows, self.n, self.m = arith, rows, width, len(rows)
        need(all(len(v) == width for v in rows), "matrix width")

    def __eq__(self, other):
        return isinstance(other, Matrix) and self.n == other.n and self.rows == other.rows

    def bounded(self):
        need(
            all(x.bit_length() <= self.arith.bits for row in self.rows for x in row),
            "integral matrix result exceeds bit limit",
        )
        return self

    def __matmul__(self, b):
        return self.product(b).bounded()

    def product(self, b):
        need(self.n == b.m, "product shape")
        # Charge the dense bound even for sparse differentials and chain maps.
        self.arith.spend(self.m * b.n * max(1, self.n))
        out = self.arith.zeros(self.m, b.n)
        right = [[(j, y) for j, y in enumerate(row) if y] for row in b.rows]
        for row, target in zip(self.rows, out.rows):
            for x, entries in zip(row, right):
                if x:
                    for j, y in entries:
                        target[j] += x * y
        return out

    def __sub__(self, b):
        need((self.m, self.n) == (b.m, b.n), "difference shape")
        self.arith.spend(self.m * self.n)
        rows = [[x - y for x, y in zip(a, r)] for a, r in zip(self.rows, b.rows)]
        return Matrix(self.arith, rows, self.n).bounded()

    def take(self, rows, cols):
        return Matrix(self.arith, [[self.rows[i][j] for j in cols] for i in rows], len(cols))

    def embed(self, indices, block):
        for i, row in zip(indices, block.rows, strict=True):
            for j, x in zip(indices, row, strict=True):
                self.rows[i][j] = x

    def wire(self):
        return [list(map(str, row)) for row in self.rows]

    def filtered(self, src, dst):
        need(self.m == len(dst) and self.n == len(src), "graded dimensions")
        # At zero and on both infinite rays the output weight dominates
        # the input iff base, positive slope, and negative slope do.
        for i, (a, c, b, *out) in enumerate(dst):
            for j, (d, f, e, *inp) in enumerate(src):
                if self.rows[i][j]:
                    need(a >= d and c - f >= abs(b - e) and all(t>=s for s,t in zip(inp,out,strict=True)), "unfiltered map at an integer level")


def levels(s):
    w, idx = s["weights"], s["index"]
    need(
        type(w) is list
        and 2 <= len(w) <= 16
        and all(type(r) is list and len(r) <= 128 for r in w)
        and sum(map(len, w)) <= 384,
        "unsupported cochain size",
    )
    keys = [w]
    if type(idx) is dict and "head" in idx:
        fields(idx, "assembly head positive negative")
        need(idx["assembly"] in ("completion","direct_sum","product"),"unsupported assembly")
        keys += [[[0]*len(row) for row in w]]*2
        for key in ("head","positive","negative"):
            xs=idx[key]
            need(type(xs) is list and (len(xs) in range(0,9,2) if key=="head" else 1<=len(xs)<=4),
                 "piecewise extent")
            keys.extend(xs)
    elif idx is not None:
        fields(idx, "assembly linear absolute")
        need(idx["assembly"] in ("completion", "direct_sum", "product"), "unsupported assembly")
        keys += [idx["absolute"], idx["linear"]]
    else:
        keys += [[[0] * len(row) for row in w]] * 2
    for v in keys:
        for i, row in enumerate(size(v, len(w))):
            need(all(type(k) is int and abs(k) <= 10**9 for k in size(row, len(w[i]))), "weight bounds")
    return [list(zip(*rows)) for rows in zip(*keys)]


def complex_check(d, w, a):
    for j, f in enumerate(d):
        f.filtered(w[j], w[j + 1])
        if j:
            need(f @ d[j - 1] == a.zeros(f.m, d[j - 1].n), "not a cochain complex")


def validate(s, bits=4096, meter=None):
    fields(s, "kind ring weights differentials degree pivot rhs index")
    w = levels(s)
    r = list(map(len, w))
    j = s["degree"]
    need(
        s["kind"] == "integral_schur" and s["ring"] == "Z" and type(j) is int and 0 <= j < len(r) - 1,
        "wrong integral domain",
    )
    a = meter or Arithmetic(bits, 10**9)
    d = [a.matrix(x, r[i + 1], r[i]) for i, x in enumerate(size(s["differentials"], len(r) - 1))]
    complex_check(d, w, a)
    rhs = None if s["rhs"] is None else a.vector(s["rhs"], r[j + 1])
    pools = [list(range(r[j + 1])), list(range(r[j]))]
    p = s["pivot"]
    if p is not None:
        fields(p, "rows columns")
        for name, all_indices in zip(("rows", "columns"), pools):
            v = p[name]
            need(
                type(v) is list
                and 0 < len(v) <= len(all_indices)
                and all(type(i) is int and i in all_indices for i in v)
                and len(v) == len(set(v)),
                "invalid pivot pool",
            )
        pools = [p["rows"], p["columns"]]
        need(len(pools[0]) == len(pools[1]), "expected square pivot pool")
    return w, r, d, j, pools, rhs


def inverse(x, y):
    e = x.arith.eye(x.n)
    need(x @ y == e and y @ x == e, "missing two-sided integral inverse")


def smith(d, obj):
    fields(obj, "rank diagonal u v u_inverse v_inverse")
    rank = obj["rank"]
    need(type(rank) is int and 0 <= rank <= min(d.m, d.n), "invalid rank")
    a = d.arith
    diag = a.vector(obj["diagonal"], rank)
    target = a.zeros(d.m, d.n)
    for k, z in enumerate(diag):
        need(z > 0 and (not k or z % diag[k - 1] == 0), "Smith invariant chain")
        target.rows[k][k] = z
    u, v, ui, vi = [
        a.matrix(obj[key], n, n)
        for key, n in (("u", d.m), ("v", d.n), ("u_inverse", d.m), ("v_inverse", d.n))
    ]
    inverse(u, ui)
    inverse(v, vi)
    # The Smith identity is checked by arbitrary-precision arithmetic.
    # Its internal U D can exceed the widths of both factors and U D V.
    # Constructed cochain maps below bound every matrix operation instead.
    need(u.product(d) @ v == target, "incorrect Smith decomposition")
    return diag, u, v, ui, vi


def response(d, rhs, ev):
    if rhs is None:
        need(ev is None, "unexpected response")
        return None
    b = Matrix(d.arith, [[x] for x in rhs], 1)
    if "solution" in ev:
        fields(ev, "solution")
        x = d.arith.vector(ev["solution"], d.n)
        need(d @ Matrix(d.arith, [[z] for z in x], 1) == b, "invalid response")
        return True
    fields(ev, "obstruction modulus")
    mod = d.arith.scalar(ev["modulus"])
    need(mod == 0 or mod > 1, "invalid obstruction modulus")
    row = d.arith.matrix([ev["obstruction"]], 1, d.m)

    def zero(x):
        return x % mod == 0 if mod else x == 0

    need(
        all(zero(x) for x in (row @ d).rows[0]) and not zero((row @ b).rows[0][0]),
        "row does not separate the input from the image",
    )
    return False


def pivot(d, keys, src, dst, pools, c):
    a = d.arith
    r, k = pools
    u, ui, v, vi = [a.eye(n) for n in (d.m, d.m, d.n, d.n)]
    rows, cols = [], []
    common = sorted({dst[i] for i in r} & {src[i] for i in k})
    for key, block in zip(common, size(c["blocks"], len(common))):
        fields(block, "weight smith")
        need(type(block["weight"]) is int and block["weight"] == keys.index(key), "wrong weight block")
        rr = [i for i in r if dst[i] == key]
        cc = [i for i in k if src[i] == key]
        diag, left, right, li, ri = smith(d.take(rr, cc), block["smith"])
        for mat, ind, b in [(u, rr, left), (v, cc, right), (ui, rr, li), (vi, cc, ri)]:
            mat.embed(ind, b)
        units = diag.count(1)
        rows.extend(rr[:units])
        cols.extend(cc[:units])
    n = len(rows)
    need(same([rows, cols, n], [c["rows"], c["columns"], c["cancelled"]]), "wrong Smith unit selection")
    block = (u @ d @ v).take(rows, cols)
    if n:
        inv = a.matrix(c["inverse"], n, n)
        inverse(block, inv)
        h = v.take(range(d.n), cols) @ inv @ u.take(rows, range(d.m))
    else:
        need(c["inverse"] is None, "unexpected pivot inverse")
        h = a.zeros(d.n, d.m)
    keep_s = [i for i in range(d.n) if i not in cols]
    keep_t = [i for i in range(d.m) if i not in rows]
    return (
        h,
        keep_s,
        keep_t,
        vi.take(keep_s, range(d.n)),
        ui.take(range(d.m), keep_t),
        (a.eye(d.n) - h @ d) @ v.take(range(d.n), keep_s),
        u.take(keep_t, range(d.m)) @ (a.eye(d.m) - d @ h),
    )


def check(s, proofs, bits, work, *, arithmetic=None):
    a = arithmetic or Arithmetic(bits, work)
    w, r, d, j, pools, rhs = validate(s, bits, a)
    resp, c = proofs["response"], proofs["contraction"]
    fields(resp, "smith response")
    fields(c, "rows columns blocks inverse reduced projection inclusion homotopy cancelled")
    fields(c["reduced"], "weights differentials")
    diag = smith(d[j], resp["smith"])[0]
    member = response(d[j], rhs, resp["response"])
    keys = sorted(set(x for row in w for x in row))
    h, ks, kt, ps, it, isrc, pt = pivot(d[j], keys, w[j], w[j + 1], pools, c)
    reduced = w.copy()
    reduced[j] = [w[j][i] for i in ks]
    reduced[j + 1] = [w[j + 1][i] for i in kt]
    rr = list(map(len, reduced))
    need(same(c["reduced"]["weights"], [[keys.index(x) for x in row] for row in reduced]), "retained basis")
    p = [a.eye(n) for n in r]
    i = [a.eye(n) for n in r]
    p[j], p[j + 1], i[j], i[j + 1] = ps, pt, isrc, it
    hom = [a.zeros(x, y) for x, y in zip(r, r[1:])]
    hom[j] = h
    dr = [p[k + 1] @ f @ i[k] for k, f in enumerate(d)]
    for name, obj, matrices in [
        ("projection", c, p),
        ("inclusion", c, i),
        ("homotopy", c, hom),
        ("differentials", c["reduced"], dr),
    ]:
        need(same(obj[name], [x.wire() for x in matrices]), "incorrect " + name)
    complex_check(dr, reduced, a)
    for k, n in enumerate(r):
        p[k].filtered(w[k], reduced[k])
        i[k].filtered(reduced[k], w[k])
        need(p[k] @ i[k] == a.eye(rr[k]), "retraction")
        diff = a.eye(n)
        if k:
            diff = diff - d[k - 1] @ hom[k - 1]
        if k < len(d):
            hom[k].filtered(w[k + 1], w[k])
            need(p[k + 1] @ d[k] == dr[k] @ p[k] and d[k] @ i[k] == i[k + 1] @ dr[k], "chain maps")
            diff = diff - hom[k] @ d[k]
            need(
                hom[k] @ i[k + 1] == a.zeros(n, rr[k + 1])
                and p[k] @ hom[k] == a.zeros(rr[k], r[k + 1])
                and (not k or hom[k - 1] @ hom[k] == a.zeros(r[k - 1], r[k + 1])),
                "homotopy side conditions",
            )
        need(i[k] @ p[k] == diff, "homotopy")

    def weights(z):
        return [[key[z] for key in row] for row in reduced]

    idx=s["index"]
    if idx is not None and "head" in idx:
        src=idx
        idx=dict(assembly=src["assembly"])
        t=3
        for key in ("head","positive","negative"):
            idx[key]=[weights(i) for i in range(t,t+len(src[key]))]
            t+=len(src[key])
    elif idx is not None:
        idx=dict(assembly=idx["assembly"],linear=weights(2),absolute=weights(1))
    result = dict(
        type="filtered_integral_equivalence",
        cancelled=c["cancelled"],
        image_member=member,
        smith_diagonal=list(map(str, diag)),
        reduced=dict(weights=weights(0), index=idx, differentials=[x.wire() for x in dr]),
        transport=["exact_couple", "pages", "RE_infinity", "W"],
        direction="isomorphism",
    )
    need(same(proofs["root"], result), "changed transport or reduced family")
    return result, c["cancelled"] > 0
