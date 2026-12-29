"""Independent replay for RE2 finite elliptic and symbol providers.

Use only source objects and returned evidence. Integer ring arithmetic, signed
incidence, the full labelled union and dual substitution are local to this file.
No Rust provider, discovery helper or external research package is imported.
"""
from collections import Counter
from fractions import Fraction as Q
from hashlib import sha256
from itertools import combinations, permutations
from math import gcd, lcm, prod
import json
import re
from contextvars import ContextVar
from typing import NamedTuple

# One local width policy per replay. Worker threads never share this setting.
BITS = ContextVar("bits", default=65536)

def bound(xs):
    n = min(BITS.get(),4096)
    need(all(abs(x).bit_length() <= n for x in xs), "coefficient bit limit")

ZERO = ((), ())
EDGES = tuple(combinations(range(4), 2))
N = tuple(range(6))
P = 2147483647


def need(test, message="elliptic evidence rejected"):
    if not test:
        raise ValueError(message)


def encode(x, sort=False):
    return json.dumps(x, separators=(",", ":"), sort_keys=sort, allow_nan=False).encode()


def digest(x, sort=False):
    return sha256(encode(x, sort)).hexdigest()


def seq(x, cap, length=None):
    need(type(x) is list and len(x) <= cap and (length is None or len(x) == length))
    return x


def integer(x):
    need(type(x) is str and len(x) <= 40 and str(int(x)) == x and int(x).bit_length() <= min(120,BITS.get()))
    return int(x)


def coefficient(x):
    need(type(x) is int and abs(x) <= 1_000_000 and x.bit_length() <= BITS.get())
    return x


def rational(x):
    need(type(x) is str and len(x) <= 2050 and re.fullmatch(r"-?[1-9][0-9]*(?:/[1-9][0-9]*)?",x))
    y = Q(x)
    need(str(y) == x and max(y.numerator.bit_length(),y.denominator.bit_length()) <= BITS.get())
    return y


def primitive(v):
    den = lcm(*(x.denominator for x in v))
    values = tuple(int(den*x) for x in v)
    d = gcd(*values)
    need(d > 0, "zero projective vector")
    if next(x for x in values if x) < 0:
        d = -d
    return tuple(x//d for x in values)


def read(v):
    a, b = [tuple(map(integer, seq(p, 4))) for p in seq(v, 2, 2)]
    need((not a or a[-1]) and (not b or b[-1]) and len(b) <= 3)
    return a, b


def reduce_line(f):
    a, b = f
    flat = primitive(a+b)
    return flat[:len(a)], flat[len(a):]


def trim(x):
    x = list(x)
    while x and x[-1] == 0:
        x.pop()
    return tuple(x)


def plus(a, b, t=1):
    r = list(a) + [0]*max(0, len(b)-len(a))
    for i, v in enumerate(b):
        r[i] += t*v
    return trim(r)


def times(a, b):
    out = [0]*(len(a)+len(b))
    for i, u in enumerate(a):
        for j, v in enumerate(b):
            out[i+j] += u*v
    return trim(out)


def add(a, b, t=1):
    return tuple(plus(p, q, t) for p, q in zip(a, b))


def scale(a, t):
    return add(ZERO, a, t)


def multiply(f, g):
    a, b = f
    c, d = g
    return plus(times(a, c), times((17, 0, 0, 1), times(b, d))), plus(times(a, d), times(b, c))


def degree(f):
    a, b = f
    return max(0, 2*len(a)-2, 2*len(b)+1 if b else 0)


def lead(f, n):
    if n == 1:
        return 0
    p = f[n % 2]
    i = (n-3*(n % 2))//2
    return p[i] if i < len(p) else 0


def division(f, h, exact=True):
    need(degree(h) == 6 and lead(h, 6) == 1, "invalid monic pivot")
    q = ZERO
    while any(len(x) > 3 for x in f):
        n = max(2*(len(p)-1)+3*j for j, p in enumerate(f) if len(p) > 3)
        mon = (0,)*((n-6-3*(n % 2))//2)+(lead(f, n),)
        z = ((), mon) if n % 2 else (mon, ())
        q = add(q, z)
        f = add(f, multiply(z, h), -1)
    if not exact:
        return f
    need(f == ZERO, "nonintegral frame quotient")
    return q


def mod(a):
    return trim(x % P for x in a)


def rem(a, b):
    c = pow(b[-1], -1, P)
    while len(a) >= len(b):
        a = mod(plus(a, (0,)*(len(a)-len(b))+b, -a[-1]*c))
    return a


def coprime(a, b):
    a, b = mod(a), mod(b)
    while b:
        a, b = b, rem(a, b)
    need(len(a) == 1, "good reduction test failed")


def norm(f, pivot=False):
    a, b = f
    if pivot and not b:
        u = mod(a)
        need(len(u) == 4 and abs(a[-1]) == 1)
        coprime(u, (17, 0, 0, 1))
    else:
        u = mod(plus(times(a, a), times((17, 0, 0, 1), times(b, b)), -1))
        need(len(u) == degree(f)+1)
        if b:
            coprime(u, b)
    coprime(u, tuple(i*t for i, t in enumerate(u) if i))
    return u


def sign(t):
    return -1 if sum(a > b for a, b in combinations(t, 2)) % 2 else 1


def rank(rows):
    basis = {}
    for row in rows:
        v = list(map(Q, row))
        for j in sorted(basis):
            if v[j]:
                v = [x-v[j]*a for x, a in zip(v, basis[j])]
        if any(v):
            k = next(i for i, x in enumerate(v) if x)
            basis[k] = [x/v[k] for x in v]
            if len(basis) == 4:
                return 4
    return len(basis)


def divisor_orders(f, x, y):
    # Independent Taylor series in x-a. Lift y coefficient by coefficient.
    from math import comb
    h = degree(f)
    rhs = [y*y,3*x*x,3*x,1]+[0]*h
    jets = [Q(y)]
    for j in range(1,h+1):
        jets.append((rhs[j]-sum(jets[k]*jets[j-k] for k in range(1,j)))/(2*Q(y)))
    def eval_order(p, j):
        return sum(comb(k,j)*p[k]*x**(k-j) for k in range(j,len(p)))
    a,b = f
    for j in range(h+1):
        if eval_order(a,j)+sum(jets[k]*eval_order(b,j-k) for k in range(j+1)):
            return j
    raise ValueError("vanishing beyond pole order")


def project(q):
    height = max(map(degree, q.values()))
    d = gcd(*(degree(x) for x in q.values()))
    need(d == 1 or all(not b for _, b in q.values()), "field evidence absent")
    image, kernel = [], []
    for n in range(height+1):
        a = [[0]*4 for _ in range(4)]
        for (i, j), z in q.items():
            a[i][j] = lead(z, n)
            a[j][i] = -a[i][j]
        kernel.extend(a)
        for i, j, k in combinations(range(4), 3):
            v = [0]*4
            v[i], v[j], v[k] = a[j][k], a[k][i], a[i][j]
            image.append(v)
    im, kn = rank(image), rank(kernel)
    return dict(height=height, index_divisor=str(d), full_field=d == 1,
                row_constants=4-im, kernel_constants=4-kn, retained=d == 1 and height >= 5 and im == kn == 4)


def chart(h, entries):
    # Evaluate by the signed cross product of the first two selected columns.
    def det(x, y, z):
        f = ZERO
        for i in range(3):
            j, k = (i+1) % 3, (i+2) % 3
            f = add(f, multiply(z[i], add(multiply(x[j], y[k]), multiply(x[k], y[j]), -1)))
        return division(division(f, h), h)
    cols = [[h if i == j else ZERO for i in range(3)] for j in range(3)]
    cols.extend(entries[j::3] for j in range(3))
    return {t: det(*(cols[i] for i in t)) for t in combinations(N, 3)}


def general(c):
    bound(t for z in c.values() for p in z for t in p)
    labels = {t: reduce_line(x) for t, x in c.items()}
    need(len(set(labels.values())) == 20 and all(0 < degree(x) <= 6 for x in c.values()))
    polys = {t: norm(labels[t] if not f[1] else f, pivot=True) for t, f in c.items()}
    for i, j in combinations(c, 2):
        if len(set(i) & set(j)) == 2:
            coprime(polys[i], polys[j])


def faces(c):
    general(c)
    for i in N:
        left = [j for j in N if j != i]
        for pos, k in enumerate(left):
            slots = [j for j in left if j != k]
            q = {}
            for a, b in EDGES:
                w = (i, slots[a], slots[b])
                q[a, b] = scale(c[tuple(sorted(w))], sign(w))
            yield (-1)**(i+pos), q


def oriented(w):
    e = dict(zip(EDGES,w,strict=True))
    order = sorted(range(4), key=lambda r: sorted(x for k, x in e.items() if r in k))
    return tuple(e[tuple(sorted((order[i], order[j])))] for i,j in EDGES), sign(order)


def invert(w):
    return tuple(reduce_line((a,tuple(-v for v in b))) for a,b in w)


def closed(col):
    boundary = Counter()
    for w,c in col.items():
        for dual in (False,True):
            for i in range(4):
                t = tuple(u for e,u in zip(EDGES,w) if (i in e)==dual)
                boundary[dual,tuple(sorted(t))] += c*sign(t)*(-1)**i
        for other in (w[::-1],invert(w)):
            k,s = oriented(other)
            need(col.get(k)==-s*c)
    need(not any(boundary.values()))


def columns(c, sigma):
    raw, retained = Counter(), Counter()
    for (a,b),(t,q) in zip(permutations(N,2),faces(c),strict=True):
        keep = sigma and project(q)["retained"]
        w = tuple(map(reduce_line,q.values()))
        slots = [j for j in N if j not in (a,b)]
        dual = tuple(reduce_line(c[tuple(i for i in N if i not in (b,slots[j],slots[k]))])
                     for j,k in EDGES)
        need(w == dual[::-1])
        for edges, coeff in ((w, t), (dual, -t)):
            for keys, k in ((edges,coeff), (invert(edges),-coeff)):
                label, s = oriented(keys)
                raw[label] += k*s
                if keep:
                    retained[label] += k*s
    all_terms = {k:x for k,x in raw.items() if x}
    kept = {k:x for k,x in retained.items() if x}
    closed(all_terms)
    need(all(all_terms.get(k)==v for k,v in kept.items()))
    return all_terms,kept


def column(c):
    return columns(c,False)[0]


def exchange(t, r, c):
    z = tuple(c if k == r else k for k in t)
    return tuple(sorted(z)), sign(z)


def shear(q, pivot, r, c, n):
    j, s = exchange(pivot, r, c)
    a, b = lead(q[pivot], n), s*lead(q[j], n)
    if not b:
        return q
    a, b = a//gcd(a, b), b//gcd(a, b)
    v = q.copy()
    for k in q:
        if c in k:
            v[k] = scale(q[k], a)
            if r not in k:
                z, e = exchange(k, c, r)
                v[k] = add(v[k], q[z], -e*b)
    bound(t for z in v.values() for p in z for t in p)
    need(degree(v[j]) < n)
    return v


def correct(c, s, trace):
    need(len(trace) < 256)
    trace.append((column(c), s))
    high = {i: reduce_line(v) for i, v in c.items() if degree(v) == 6}
    if len(high) <= 1:
        return
    seen = set()
    for pivot, f in high.items():
        pairs = [(r, t) for r in pivot for t in N if t not in pivot and exchange(pivot, r, t)[0] in high]
        for mask in range(64):
            free = {j for j in N if mask & (1 << j)}
            keep = frozenset(y for t, y in high.items() if set(t) ^ set(pivot) <= free)
            if keep in seen or len(keep) == len(high) or min(keep) != f:
                continue
            seen.add(keep)
            u = c
            for r, k in pairs:
                if r not in free or k not in free:
                    u = shear(u, pivot, r, k, 6)
            need(frozenset(reduce_line(v) for v in u.values() if degree(v) == 6) == keep)
            correct(u, -s, trace)


def image(c):
    labels = sorted(c)
    return dict(labels_sha256=digest(labels), coefficients=[c[k] for k in labels])


def diff(g, h):
    return reduce_line(add(scale(h, lead(g, 5)), g, -lead(h, 5)))


def rectangle(g, four):
    need(len(set(four)) == 4)
    bound(t for z in four for p in z for t in p)
    return min(((reduce_line(g),) + tuple(four[2*i+j] for i in rows for j in cols), sign(rows)*sign(cols))
               for rows in permutations(range(2)) for cols in permutations(range(2)))


def comparison(g):
    h = read(g["pivot"])
    t = dict(zip(permutations(N, 2), map(read, seq(g["lifts"], 30, 30))))
    need(all(degree(x) == 5 for x in t.values()))
    mixed, terminal, opposite = Counter(), Counter(), {}
    for rows in combinations(N, 3):
        cols = tuple(j for j in N if j not in rows)
        c = chart(h, [t[i,j] for i in rows for j in cols])
        for a, q in faces(c):
            if max(map(degree, q.values())) != 5:
                continue
            for pivot in q:
                if degree(q[pivot]) != 5:
                    continue
                other = tuple(j for j in range(4) if j not in pivot)
                u = q
                for r in pivot:
                    for k in other:
                        u = shear(u, pivot, r, k, 5)
                four = [reduce_line(u[exchange(pivot, i, j)[0]]) for i in pivot for j in other]
                key, s = rectangle(q[pivot], four)
                den = reduce_line(u[other])
                need(opposite.setdefault(key, den) == den)
                mixed[key] += sign(rows+cols)*a*sign(pivot+other)*s
    for (i, j), z in t.items():
        order = (-1,) + tuple(k for k in N if k not in (i, j))
        pairs = {}
        for r, c in permutations(order, 2):
            if r == -1 or c == -1:
                x = diff(z, t[i,c] if r == -1 else t[r,j])
            else:
                x = reduce_line(division(add(multiply(z,t[r,c]),multiply(t[r,j], t[i,c]),-1), h))
            need(degree(x) == 4)
            pairs[r,c] = x
        for triple in combinations(order, 3):
            cols = tuple(k for k in order if k not in triple)
            for k, omitted in enumerate(triple):
                square = [pairs[r,c] for r in triple if r != omitted for c in cols]
                key, p = rectangle(z, square)
                terminal[key] += sign(triple+cols)*p*(-1)**(i+j-int(j > i)+k)
    mixed = {k:x for k,x in mixed.items() if x}
    need(len(terminal) == 900 and all(abs(x) == 1 for x in terminal.values()))
    agrees = mixed == {k:-v for k,v in terminal.items()}
    return dict(comparison=agrees, support=len(mixed)), dict(grids=image(mixed), children=image(terminal))



def inverse(gram):
    n = len(gram)
    a = [[*map(Q, row), *(Q(i == j) for j in range(n))] for i,row in enumerate(gram)]
    for i in range(n):
        pos = next((k for k in range(i,n) if a[k][i]), None)
        need(pos is not None, "degenerate pairing")
        a[pos], a[i] = a[i], a[pos]
        a[i] = [v/a[i][i] for v in a[i]]
        for k in range(n):
            if k != i:
                a[k] = [v-a[k][i]*u for v,u in zip(a[k],a[i])]
    return [primitive(row[n:]) for row in a]


def unit_pairs(g, cols):
    f = norm(g)
    a, b = g
    reps = [plus(times(c,b),times(d,a),-1) for c,d in cols]
    for v in reps:
        coprime(v, f)
    for v, w in combinations(reps, 2):
        rows = [rem(mod(times(x,y)),f) for x,y in ((v,v),(v,w),(w,w))]
        need(any(det([(row+(0,)*5)[:5] for row in rows], col) % P for col in combinations(range(5), 3)))


def det(rows, cols):
    return sum(sign(p)*prod(z[k] for z,k in zip(rows,p)) for p in permutations(cols))


class SignedFrame(NamedTuple):
    """One labelled contribution before combining the dictionary columns."""
    label: tuple
    sign: int
    basis: tuple

    def flag(self):
        return dict(levels=[3, 2, 1, 0], basis=[list(map(str, column)) for column in self.basis])


def signed_frames(source):
    rows = []
    flags(source, export=rows)
    return tuple(rows)


def check_signed_frames(source, rows):
    """Rebuild the full ordered labels, oriented coefficients and actual bases."""
    expected = signed_frames(source)
    need(type(rows) in (tuple, list) and len(rows) == len(expected), "frame count")
    for row, actual in zip(rows, expected, strict=True):
        need(encode(row) == encode(actual), "signed frame mismatch")
    return expected


def flags(source, *, export=None):
    h, *v = map(read, seq(source, 7, 7))
    f = norm(h, pivot=True)
    table = [[division(multiply(a,b), h, False) for b in v] for a in v]
    gram = [[lead(p, 7) for p in row] for row in table]
    lifts = {}
    for i, d in enumerate(inverse(gram)):
        x = ZERO
        for c, a in zip(d,v):
            x = add(x,a,c)
        coprime(norm(x), f)
        coprime(norm(v[i]), f)
        for j in N:
            if i == j:
                continue
            u = ZERO
            for c, a in zip(d,table[j]):
                u = add(u,a,c)
            need(degree(u) == 5)
            bound(t for p in u for t in p)
            coprime(norm(u), f)
            lifts[i,j] = u
    need(len(set(map(reduce_line, lifts.values()))) == 30)
    col = Counter()
    for (i,j), g in lifts.items():
        mid = tuple(t for t in N if t not in (i,j))
        unit_pairs(g, [h]+[lifts[i,t] for t in mid])
        unit_pairs(g, [h]+[lifts[t,j] for t in mid])
        order = (-1,)+mid
        for k in order:
            basis = {}
            for l in order:
                if k == l:
                    continue
                if k == -1 or l == -1:
                    y = diff(g, lifts[i,l] if k == -1 else lifts[k,j])
                else:
                    y = reduce_line(division(add(multiply(lifts[i,l],lifts[k,j]),
                                                 multiply(g,lifts[k,l]),-1), h))
                need(degree(y) == 4)
                basis[l] = tuple(lead(y,r) for r in (0,2,4,3))
            need(det(list(basis.values()), range(4)))
            spans = {}
            for r in (1, 2, 3):
                for part in combinations(basis,r):
                    line = [basis[l] for l in part]
                    spans[frozenset(part)] = primitive([det(line, js) for js in combinations(range(4),r)])
            for p in permutations(basis):
                # The child boundary and five-insertion sign agree term by term.
                w = p+(k,)
                interior = tuple(l for l in w if l != -1)
                epsilon = sign(w)*(-1)**(i+j-int(j > i))
                need(epsilon == sign((j,)+interior+(i,))*(-1)**(5+w.index(-1)))
                key = tuple(spans[frozenset(p[:r])] for r in (1,2,3))
                bound(t for u in key for t in u)
                label = (reduce_line(g), key)
                col[label] += epsilon
                if export is not None:
                    export.append(SignedFrame(label, epsilon, tuple(basis[t] for t in p)))
    need(len(col) == 3600 and all(abs(v) == 1 for v in col.values()))
    return col


def letter(s):
    v = rational(s)
    need(v not in (0,1) and max(v.numerator.bit_length(), v.denominator.bit_length()) <= 512)
    return v


def symbols(g):
    n = g["weight"]
    need(type(n) is int and n in (2,3))
    cols = []
    for row in seq(g["tuples"],64):
        v = list(map(letter,seq(row,n,n)))
        if n == 2:
            a, b = v
            terms = [(1,a),(-1,b),(1,b/a),(-1,(1-1/a)/(1-1/b)),(1,(1-a)/(1-b))]
        else:
            u = [1-v[i]+v[i-1]*v[i] for i in range(3)]
            need(all(u))
            terms = [(1,-prod(v))]
            for i, a in enumerate(v):
                b, c = v[(i+1)%3], v[i-1]
                z, w = u[i], u[i-1]
                terms += [(1,z),(1,z/(a*c)),(1,w/(z*b)),(-1,z/c),
                          (1,-w*a/z),(-1,w/(z*b*c)),(1,a)]
        col = Counter()
        for sign_, x in terms:
            need(x not in (0,1))
            need(max(x.numerator.bit_length(), x.denominator.bit_length()) <= BITS.get())
            col[str(x)] += sign_
        cols.append(col)
    rhs = Counter()
    for t in seq(g["target"],1024):
        x, a = seq(t,2,2)
        need(coefficient(a))
        rhs[str(letter(x))] += a
    return cols, rhs


def combine(cols, coeff):
    y = Counter()
    for c, n in zip(cols, coeff, strict=True):
        for k,t in c.items():
            y[k] += n*t
    return {k:v for k,v in y.items() if v}


def equation(g, proof, cols, rhs):
    indices = seq(g["columns"], len(cols))
    need(indices and indices == sorted(set(indices)))
    need(all(type(i) is int and 0 <= i < len(cols) for i in indices))
    keys = sorted(set(rhs).union(*(set(c) for c in cols)))
    pos = {k:i for i,k in enumerate(keys)}
    b = [rhs.get(k,0) for k in keys]
    bound(b)
    bound(x for c in cols for x in c.values())
    def leaf(idx, ev):
        member = ev["member"]
        need(type(member) is bool)
        dim = len(idx) if member else len(keys)
        vec = seq(ev["vector"],min(dim,1024))
        previous = -1
        x = {}
        for pair in vec:
            i, t = seq(pair,2,2)
            need(type(i) is int and previous < i < dim)
            previous = i
            x[i] = rational(t)
            need(x[i])
        need(sum(t.denominator.bit_length() for t in x.values()) <= 16384)
        entries = sorted([pos[k],j,str(v)] for j,col in enumerate(idx) for k,v in cols[col].items() if v)
        if member:
            acc = Counter()
            for j,t in x.items():
                for k,v in cols[idx[j]].items():
                    acc[k] += v*t
            need(all(acc[k] == b[i] for i,k in enumerate(keys)), "unsatisfied row")
        else:
            need(sum(b[i]*v for i,v in x.items()),"dual misses target")
            for j in idx:
                need(not sum(cols[j].get(keys[i],0)*v for i,v in x.items()), "dual misses column")
        matrix = dict(format="encabulator/sparse-matrix-v1",rows=len(keys),columns=len(idx),entries=entries)
        out = dict(member=member,vector=vec,labels_sha256=digest(keys),rows=len(keys),columns=idx,entries=len(entries),
                    matrix_sha256=digest(matrix),rhs_sha256=digest([[i,str(z)] for i,z in enumerate(b) if z]))
        if not member:
            out["conflict"] = [[i,digest(keys[i]),[cols[j].get(keys[i],0) for j in idx],str(b[i])] for i in x]
        return out,x
    init, x = leaf(indices, proof["initial"])
    expected = dict(initial=init)
    member = init["member"]
    if g["method"] == "separator_enlargement":
        need(not member and len(indices) < len(cols))
        priority = [(j, sum(cols[j].get(keys[i],0)*v for i,v in x.items())) for j in range(len(cols)) if j not in indices]
        need(all(max(t.numerator.bit_length(),t.denominator.bit_length()) <= BITS.get() for _,t in priority))
        expected["priorities"] = [[j,str(p)] for j,p in sorted(priority,key=lambda z:(-abs(z[1]),z[0]))]
        expected["expanded"], _ = leaf(list(range(len(cols))), proof["expanded"])
        member = expected["expanded"]["member"]
    return dict(member=member,decided=True), expected


ROUTES = {
    "marked_minor_faces": ("array.signed","frames"),
    "compatible_pool": ("array.pool","frames columns weights rows target_rows"),
    "both_planes": ("curve.project","matrix"),
    "symbol_templates": ("symbols.relation","weight tuples target columns"),
    "prepared_signed_grid": ("elliptic.repair","frames columns weights rows target_rows"),
    "separator_enlargement": ("elliptic.repair","frames columns weights rows target_rows"),
    "order_six_blocks": ("elliptic.block_image","frames weights"),
    "terminal_comparison": ("elliptic.terminal_member","pivot lifts"),
    "joint_terminal_flags": ("elliptic.terminal_member","sources columns weights rows target_rows")
}


def replay(g, proof):
    route = g["method"]
    kind, names = ROUTES[route]
    if route == "both_planes" and "points" in g:
        names += " points"
    if route == "prepared_signed_grid" and "preparation" in g:
        names += " preparation"
    if route == "symbol_templates" and "places" in g:
        names += " places"
    need(set(g) == {"format","kind","method",*names.split()})
    need(g["format"] == "encabulator/solver-goal-v1" and g["kind"] == kind)
    if route == "both_planes":
        v = list(map(read, seq(g["matrix"],8,8)))
        q = {(i,j):add(multiply(v[i],v[4+j]), multiply(v[j],v[4+i]),-1) for i,j in EDGES}
        need(all(z != ZERO for z in q.values()))
        bound(t for z in q.values() for p in z for t in p)
        details = project(q)
        if "points" in g:
            orders = []
            seen = set()
            for v_ in seq(g["points"],32):
                x,y = map(integer,seq(v_,2,2))
                need(y and y*y == x**3+17 and (x,y) not in seen)
                seen.add((x,y))
                orders.append([divisor_orders(f,x,y) for f in q.values()])
            left = [degree(f)-sum(row[i] for row in orders) for i,f in enumerate(q.values())]
            need(min(left)>=0)
            details.update(orders=orders,unaccounted_degree=left)
        return dict(retained=details["retained"]), details
    if route == "terminal_comparison":
        return comparison(g)
    if route == "symbol_templates":
        cols, target = symbols(g)
        conclusion, expected = equation(g,proof,cols,target)
        if "places" in g:
            labels = sorted(set(target).union(*cols))
            previous = 1
            cases = []
            for p in seq(g["places"],16):
                need(type(p) is int and previous < p <= 65521 and all(p%d != 0 for d in range(2, int(p**.5)+1)))
                residues = []
                for letter_ in labels:
                    t = Q(letter_)
                    a = t.numerator*pow(t.denominator,-1,p) % p
                    need(a not in (0,1))
                    residues.append(a)
                cases.append(dict(prime=p,distinct=len(set(residues)),residues_sha256=digest(residues)))
                previous = p
            expected["specializations"] = cases
        return conclusion, expected
    if route == "joint_terminal_flags":
        cols = list(map(flags,seq(g["sources"],6)))
        w = list(map(coefficient,seq(g["weights"],6,len(cols))))
        counts = Counter(k for c in cols for k in c)
        b = combine(cols,w)
        mode, target = g["rows"],g["target_rows"]
        need(mode in ("private","all") and target in ("private","all"))
        if "private" in (mode,target):
            b = {k:v for k,v in b.items() if counts[k] == 1}
        if mode == "private":
            cols = [{k:v for k,v in c.items() if counts[k] == 1} for c in cols]
        return equation(g,proof,cols,b)
    frames = []
    for v in seq(g["frames"],32):
        h, *entries = map(read, seq(v,10,10))
        frames.append(chart(h,entries))
    need(frames)
    if route == "marked_minor_faces":
        need(len(frames) == 1)
        c = column(frames[0])
        return dict(faces=30,support=len(c)),image(c)
    w = list(map(coefficient,seq(g["weights"],32,len(frames))))
    if route == "order_six_blocks":
        trace = []
        for f, s in zip(frames,w):
            correct(f,s,trace)
        cols, coeff = zip(*trace)
        out = combine(cols,coeff)
        bound(out.values())
        n = Counter(max(map(degree,k)) for k in out)
        return (dict(kernel=n[6] == 0,high_terms=n[6],image_terms=n[5]),
                dict(trace=[digest(image(c),True) for c in cols],weights=coeff,output=image(out)))
    mode, target = g["rows"],g["target_rows"]
    need(mode in ("all","top","sigma") and target in ("top","all","lower"))
    if route == "prepared_signed_grid":
        need(mode == "sigma" and target == "lower")
    raw, kept = zip(*(columns(f,mode=="sigma") for f in frames))
    cols = kept if mode=="sigma" else raw
    b = combine(cols,w)
    if target != "all":
        b = {k:v for k,v in b.items() if (max(map(degree,k)) == 6) == (target == "top")}
    if mode == "top":
        cols = [{k:v for k,v in c.items() if max(map(degree,k)) == 6} for c in cols]
        b = {k:v for k,v in b.items() if max(map(degree,k)) == 6}
    conclusion, expected = equation(g,proof,cols,b)
    if route == "prepared_signed_grid":
        z = combine(raw,w)
        need(z and all(max(map(degree,k)) <= 5 for k in z))
        bound(z.values())
        need(all(z.get(k)==v for k,v in b.items()))
        details = dict(before_projection=image(z),excluded=len(z)-len(b))
        if "preparation" in g:
            data = g["preparation"]
            need(set(data) == {"source","subtract"})
            source = list(map(coefficient,seq(data["source"],32,len(raw))))
            subtract = list(map(coefficient,seq(data["subtract"],32,len(raw))))
            need([a-b for a,b in zip(source,subtract)] == w)
            start, correction = combine(raw,source),combine(raw,subtract)
            bound(start.values())
            bound(correction.values())
            top = sum(max(map(degree,k)) == 6 for k in start)
            need(top)
            diff = Counter(start)
            diff.subtract(correction)
            need({k:v for k,v in diff.items() if v} == z)
            details["subtraction"] = dict(source=image(start),correction=image(correction),removed_height_six=top)
        if conclusion["member"]:
            t = [0]*len(raw)
            for i,q in expected["initial"]["vector"]:
                t[g["columns"][i]] = Q(q)
            residual = Counter(z)
            residual.subtract(combine(raw,t))
            keys = sorted(k for k in residual if residual[k])
            need(all(max(residual[k].numerator.bit_length(),residual[k].denominator.bit_length()) <= BITS.get()
                     for k in keys))
            details["residual"] = dict(labels_sha256=digest(keys),coefficients=[str(residual[k]) for k in keys])
            conclusion["raw_equal"] = not keys
        expected["preparation"] = details
    return conclusion,expected


def check(goal, result, bits=65536):
    """Reject any changed source compilation, verdict, scope or arithmetic leaf."""
    need(type(bits) is int and 1 <= bits <= 131072)
    token = BITS.set(bits)
    try:
        conclusion, expected = replay(goal,result["proof"])
        conclusion["type"] = goal["kind"]
        scope = "finite_dictionary" if "member" in conclusion else "finite_equation"
        need(encode(result,True) == encode(dict(scope=scope,route=goal["method"],
                                               proof=expected,conclusion=conclusion),True))
    except (KeyError, TypeError, IndexError, ArithmeticError) as error:
        raise ValueError("invalid elliptic evidence") from error
    finally:
        BITS.reset(token)
