"""Independent arithmetic for the bounded integral composition providers.

Rust uses polynomial subset determinants. Here we verify polynomial identities by
a degree bound and enough exact integer evaluations, including singular points.
No observed prefix stands in for the tail.
"""
from itertools import combinations
from math import gcd, prod
import json


def need(ok, what):
    if not ok:
        raise ValueError(what)


def same(a, b, what):
    def raw(x):
        return json.dumps(x, sort_keys=True, allow_nan=False, separators=(",", ":"))
    need(raw(a) == raw(b), what)


def fields(s, names):
    need(type(s) is dict and set(s) == set(names.split()), "invalid fields: " + names)


def integer(token, bits=64):
    need(type(token) is str and 0 < len(token) <= bits // 3 + 2, "integer extent")
    n = int(token)
    need(str(n) == token and n.bit_length() <= bits, "noncanonical or oversized integer")
    return n


def matrix(value, h, w, bits):
    need(type(value) is list and len(value) == h and
         all(type(r) is list and len(r) == w for r in value), "wrong matrix dimensions")
    return [[integer(x, bits) for x in r] for r in value]


def read_tower(s):
    fields(s, "kind period modulus objective")
    m = integer(s["modulus"])
    word = s["period"]
    need(s["kind"] == "integral_tower" and m >= 0 and m != 1 and
         s["objective"] == "derived_zero" and type(word) is list and 1 <= len(word) <= 16,
         "invalid cyclic tower")
    return m, prod(map(integer, word))


def tower(s):
    m, p = read_tower(s)
    divisors, witness = ["1"], None
    if not m and abs(p) > 1:
        # (1-p²)x₀−1 must be divisible by p^(2n) for every n. Its only
        # possible integral value is zero, yet 1−p² does not divide 1.
        coefficient = 1 - p*p
        need(1 % coefficient != 0, "missing obstruction")
        witness = {"difference": ["1", "0"], "coefficient": str(coefficient)}
        length, order = None, 1
    else:
        d = 1
        for n in range(1, 66):
            a = gcd(m, pow(p, n, m) if m else p**n)
            if a == d:
                break
            divisors.append(str(a))
            d = a
        else:
            raise ValueError("unstable finite image")
        length, order = len(divisors)-1, m // d if d else 1
    ok = witness is None
    return dict(conclusion=dict(status="certified" if ok else "obstructed", mittag_leffler=ok,
                                stable_after_periods=length, limit_order=str(order), derived_zero=ok),
                witness=dict(product=str(p), image_divisors=divisors, nonzero_class=witness))


def read_causal(s):
    fields(s, "kind assembly objective cells bands")
    need(s["kind"] == "causal_complex" and s["assembly"] in ("product", "completion", "direct_sum")
         and s["objective"] in ("strong", "compression"), "causal complex")
    cells = s["cells"]
    need(type(cells) is list and 1 <= len(cells) <= 8 and
         all(type(t) is list and len(t) == 3 and
             all(type(n) is int and 0 <= n <= 6 for n in t) and any(t) for t in cells), "cell ranks")
    p, x, y = map(sum, zip(*cells))
    need(1 <= p <= 6 and max(x, y) <= 6 if p else 1 <= min(x, y) <= max(x, y) <= 7,
         "aggregate ranks")
    need(type(s["bands"]) is list and 1 <= len(s["bands"]) <= 7, "band count")
    return p, x, y, [matrix(b, p+y, p+x, 64) for b in s["bands"]]


def determinant(m):
    """Fraction-free elimination, with det of the empty minor equal to 1."""
    n = len(m)
    if not n:
        return 1
    a = [r[:] for r in m]
    sign = previous = 1
    for j in range(n-1):
        pivot = next((i for i in range(j, n) if a[i][j]), None)
        if pivot is None:
            return 0
        if pivot != j:
            a[j], a[pivot] = a[pivot], a[j]
            sign = -sign
        for i in range(j+1, n):
            for k in range(j+1, n):
                a[i][k] = (a[i][k]*a[j][j] - a[i][j]*a[j][k]) // previous
        previous = a[j][j]
    return sign*a[-1][-1]


def factors(m, h, w):
    out, previous = [], 1
    for k in range(1, min(h, w)+1):
        d = 0
        for rows in combinations(range(h), k):
            for cols in combinations(range(w), k):
                d = gcd(d, determinant([[m[i][j] for j in cols] for i in rows]))
        if d == 0:
            break
        out.append(d//previous)
        previous = d
    return out


def evaluate(bands, z):
    out = [[0]*len(row) for row in bands[0]]
    for b in reversed(bands):
        out = [[v*z+t for v, t in zip(row, more)] for row, more in zip(out, b)]
    return out


def nonzero(m):
    return any(any(row) for row in m)


def verify_polynomials(w, p, x, y, bands):
    fields(w, "det adj numerator")
    r = len(bands)-1
    need(type(w["det"]) is list and 1 <= len(w["det"]) <= 1+p*r, "determinant degree")
    d = [integer(v, 512) for v in w["det"]]
    need(len(d) == 1 or d[-1], "determinant tail")

    def read(name, height, width, degree):
        value = w[name]
        need(type(value) is list and 1 <= len(value) <= degree+1, "matrix degree")
        ms = [matrix(b, height, width, 512) for b in value]
        need(len(ms) == 1 or nonzero(ms[-1]), "matrix tail")
        return ms

    h = read("adj", p, p, (p-1)*r)
    n = read("numerator", y, x, (p+1)*r)
    # The input minor bounds are p*r and (p-1)*r. N=dF-CHB has
    # degree at most (p+1)*r. Verify at that many + 1 distinct points.
    for z in range((p+1)*r+1):
        m = evaluate(bands, z)
        a = [row[:p] for row in m[:p]]
        det = determinant(a)
        need(det == sum(t*z**i for i, t in enumerate(d)), "determinant identity")
        adj = evaluate(h, z)
        for i in range(p):
            for j in range(p):
                need(adj[i][j] == (-1)**(i+j)*determinant(
                    [row[:i]+row[i+1:] for row in a[:j]+a[j+1:]]), "adjugate identity")
        for i, row in enumerate(evaluate(n, z)):
            for j, t in enumerate(row):
                # A bordered determinant equals det(A) F_ij - C_i adj(A) B_j.
                bordered = [u[:p]+[u[p+j]] for u in m[:p]+[m[p+i]]]
                need(determinant(bordered) == t, "bordered minor identity")
    return d, n


def target(d, n, x, y, finite):
    delay = next((i for i, a in enumerate(n) if nonzero(a)), None)
    if delay is None:
        delay, m = 0, n[0]
    else:
        m = [[v*d[0] for v in row] for row in n[delay]]
        if n[delay:] != [[[t*v for v in row] for row in m] for t in d]:
            return None
    diagonal = factors(m, y, x)
    torsion = [str(t) for t in diagonal if t > 1]
    complete = not finite or (x == y == len(diagonal) and not torsion)
    return dict(delay=delay, smith=list(map(str, diagonal)), kernel_free=x-len(diagonal),
                cokernel_free=y-len(diagonal), torsion=torsion, head_free=delay*y,
                complete=complete, re_zero=True, w_zero=True, strong=complete)


def causal(s, witness):
    p, x, y, bands = read_causal(s)
    finite = s["assembly"] == "direct_sum"
    extra = {}
    need(type(witness) is dict, "malformed causal witness")
    if p == 0:
        pick = next(([i,j] for i in range(y) for j in range(x)
                     if abs(bands[0][i][j]) == 1 and
                     (not finite or all(b[i][j] == 0 for b in bands[1:]))), None)
        if pick is None:
            same(witness, {"selected": None}, "unexpected automatic witness")
            return dict(status="unknown", compression=False, convergence=None, obstruction=None, selected=None)
        witness = dict(witness)
        same(witness.pop("selected", None), pick, "automatic pivot")
        extra = {"selected": pick}
        i, j = pick
        for b in bands:
            b[i], b[0] = b[0], b[i]
            for row in b:
                row[j], row[0] = row[0], row[j]
        p, x, y = 1, x-1, y-1
    d, n = verify_polynomials(witness, p, x, y, bands)
    obstruction = ("pivot_at_zero" if abs(d[0]) != 1 else
                   "infinite_inverse" if finite and len(d) > 1 else None)
    compressed = obstruction is None
    convergence = target(d, n, x, y, finite) if compressed else None
    status = "certified" if compressed else "obstructed"
    if not compressed and s["objective"] == "strong":
        status = "unknown"
    if compressed and s["objective"] == "strong":
        if convergence is None:
            status = "unknown"
        elif not convergence["strong"]:
            status, obstruction = "obstructed", "incomplete_target"
    return dict(status=status, compression=compressed, obstruction=obstruction,
                convergence=convergence, **extra)


def check(s, certificate):
    fields(certificate, "conclusion witness")
    if s["kind"] == "integral_tower":
        expected = tower(s)
    else:
        expected = dict(conclusion=causal(s, certificate["witness"]), witness=certificate["witness"])
    same(certificate, expected, "integral verdict differs from independent replay")
    return expected["conclusion"]
