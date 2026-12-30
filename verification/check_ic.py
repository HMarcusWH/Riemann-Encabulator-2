"""Independent arithmetic for the bounded integral composition providers.

Rust uses polynomial minors and Newton identities. Here we verify polynomial identities by
a degree bound and enough exact integer evaluations, including singular points.
No observed prefix stands in for the tail.
"""
from itertools import combinations
from math import gcd, prod, lcm
from fractions import Fraction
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
             all(type(n) is int and 0 <= n <= 42 for n in t) and any(t) for t in cells), "cell ranks")
    p, x, y = map(sum, zip(*cells))
    need(1 <= p <= 42 and max(x, y) <= 6 if p else 1 <= min(x, y) <= max(x, y) <= 7,
         "aggregate ranks")
    need(type(s["bands"]) is list and 1 <= len(s["bands"]) <= 7, "band count")
    layers=len(s["bands"])
    need(p**4*layers**2<=3211264, "causal block work")
    bands=[matrix(b, p+y, p+x, 64) for b in s["bands"]]
    bits=max(z.bit_length() for b in bands for row in b for z in row)
    need((p+1)*(bits+((p+1)*layers).bit_length())<=2048, "causal witness bits")
    return p,x,y,bands


def reserve(s):
    if s["kind"]!="causal_complex":
        return 32768
    p=sum(cell[0] for cell in s["cells"])
    return 32768+((p**4*len(s["bands"])**2+63)//64 if p>6 else 0)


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


def minor(m, rows, cols):
    return determinant([[m[i][j] for j in cols] for i in rows])


def factors(m, h, w):
    out, previous = [], 1
    for k in range(1, min(h, w)+1):
        d = 0
        for rows in combinations(range(h), k):
            for cols in combinations(range(w), k):
                d = gcd(d, minor(m, rows, cols))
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


def automatic_pivot(bands, x, y, finite):
    """Reconstruct the first eligible pivot without trusting a supplied selection."""
    for i in range(y):
        for j in range(x):
            if abs(bands[0][i][j]) == 1 and (not finite or all(b[i][j] == 0 for b in bands[1:])):
                return [i, j]

    # A size-k minor has degree at most k*r. Cache the nonzero evaluation
    # points for the direct-sum constancy test across all row/column choices.
    r = len(bands)-1
    bound = min(7, x, y)
    samples = [evaluate(bands, z) for z in range(1, bound*r+1)] if finite else []
    for k in range(2, bound+1):
        for rows in combinations(range(y), k):
            for cols in combinations(range(x), k):
                d = minor(bands[0], rows, cols)
                if abs(d) == 1 and all(minor(m, rows, cols) == d for m in samples[:k*r]):
                    return dict(rows=list(rows), columns=list(cols))
    return None


def pivot_order(selected, size):
    # Legacy scalar selection used a swap. Block selection preserves the
    # relative order of all coordinates outside the selected minor.
    if type(selected) is int:
        order = list(range(size))
        order[0], order[selected] = selected, 0
        return order
    return selected + [i for i in range(size) if i not in selected]


def matrix_series(value, height, width, degree):
    need(type(value) is list and 1 <= len(value) <= degree+1, "matrix degree")
    ms = [matrix(b, height, width, 2048) for b in value]
    need(len(ms) == 1 or nonzero(ms[-1]), "matrix tail")
    return ms


def verify_polynomials(w, p, x, y, bands):
    fields(w, "det adj numerator")
    r = len(bands)-1
    need(type(w["det"]) is list and 1 <= len(w["det"]) <= 1+p*r, "determinant degree")
    d = [integer(v, 2048) for v in w["det"]]
    need(len(d) == 1 or d[-1], "determinant tail")

    h = matrix_series(w["adj"], p, p, (p-1)*r)
    n = matrix_series(w["numerator"], y, x, (p+1)*r)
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
                if any(d):
                    # A H = d I determines H uniquely over Q(t) when d is
                    # nonzero as a polynomial, even at a singular sample.
                    need(sum(a[i][l]*adj[l][j] for l in range(p)) == (det if i == j else 0),
                         "adjugate identity")
                else:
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


def apply_shears(steps, n, x, y):
    """Replay elementary polynomial additions on the decoded numerator."""
    need(type(steps) is list and 1 <= len(steps) <= 16, "shear count")
    for step in steps:
        need(type(step) is list and len(step) == 5, "invalid shear")
        axis, dst, src, lag, token = step
        need(axis in ("row", "column"), "shear axis")
        size = y if axis == "row" else x
        need(type(dst) is int and type(src) is int and 0 <= dst < size and 0 <= src < size
             and dst != src, "shear indices")
        need(type(lag) is int and 1 <= lag <= 42, "shear lag")
        scale = integer(token)
        need(scale, "zero shear factor")

        # A distinct source is unchanged by the operation. Read only the
        # original lags, extending the target as far as the full product.
        changed = False
        for t in range(len(n)):
            values = n[t][src] if axis == "row" else [row[src] for row in n[t]]
            if not any(values):
                continue
            changed = True
            need(t+lag <= 42, "shear degree")
            while len(n) <= t+lag:
                n.append([[0]*x for _ in range(y)])
            for k, value in enumerate(values):
                i, j = (dst, k) if axis == "row" else (k, dst)
                n[t+lag][i][j] += scale*value
                need(n[t+lag][i][j].bit_length() <= 512, "shear coefficient")
        need(changed, "unused shear")
        while len(n) > 1 and not nonzero(n[-1]):
            n.pop()
    return n


def projected_target(projection, p, x, y, bands):
    fields(projection, "correction residual")
    r = len(bands)-1
    h = matrix_series(projection["correction"], y, p, p*r)
    s = matrix_series(projection["residual"], y, x, (p+1)*r)
    # [H I]D = [0 S]. Both sides have degree at most (p+1)*r,
    # including the product of the last correction and input bands.
    for z in range((p+1)*r+1):
        m = evaluate(bands, z)
        for i, (row, residual) in enumerate(zip(evaluate(h, z), evaluate(s, z))):
            image = [m[p+i][j] + sum(row[k]*m[k][j] for k in range(p)) for j in range(p+x)]
            need(image == [0]*p + residual, "polynomial projection identity")
    # Lower-coordinate lifts of successive partial sums obstruct completeness
    # only via a repeated cokernel class. A kernel class need not lift.
    claim = target([1], s, x, y, True)
    need(claim is not None and (claim["cokernel_free"] or claim["torsion"]),
         "no projected cokernel obstruction")
    return claim


def verified_selection(pick,x,y):
    """Only assert admissibility. The determinant test follows on the reordered matrix."""
    def axis(a,n):
        return type(a) is int and 0 <= a < n
    if type(pick) is list:
        need(len(pick)==2 and axis(pick[0],y) and axis(pick[1],x),"pivot coordinate")
    else:
        fields(pick,"rows columns")
        for a,n in ((pick["rows"],y),(pick["columns"],x)):
            need(type(a) is list and 2<=len(a)<=n and all(axis(i,n) for i in a)
                 and sorted(set(a))==a, "pivot axis")
        need(len(pick["rows"])==len(pick["columns"]),"pivot shape")
    return pick


def deep_class(proof, d, x, y, bands):
    """Check UD e0 = u(1-az)e0 coefficientwise, then L UD(1/a) = 0.

    U is block lower unitriangular. Both U and its inverse preserve every
    polynomial tail. Repeated substitution gives [e0] = [(az)^n e0] for
    every n. A nonzero functional on this class rules out separatedness.
    Neither division by the pivot in Z[z] nor an inverse in the completion
    is assumed. The verifier never searches for a shear or a functional.
    """
    fields(proof, "rule shear class shift_factor pivot_unit evaluation functional")
    need(proof["rule"] == "nonseparation_v1" and len(d) == 2, "linear pivot required")
    a, u = integer(proof["shift_factor"]), integer(proof["pivot_unit"])
    need(a != 0 and abs(u) == 1 and d == [u, -a*u], "changed class relation")
    same(proof["class"], ["1"]+["0"]*y, "changed class")
    h = matrix_series(proof["shear"], y, 1, len(bands)-1)
    need(all(abs(v[0]).bit_length() <= 512 for m in h for v in m), "shear bit budget")
    # Match the entire first column, including the final convolution tail.
    for i in range(y):
        coeff = [m[i+1][0] for m in bands]+[0]*len(h)
        for k, row in enumerate(h):
            for j, b in enumerate(bands):
                coeff[k+j] += row[i][0]*b[0][0]
        need(not any(coeff), "shear fails polynomial identity")
    z = Fraction(1,a)
    same(proof["evaluation"], str(z), "different evaluation")
    row = proof["functional"]
    need(type(row) is list and len(row) == y+1, "wrong readout width")
    values, common = [], 1
    for v in row:
        need(type(v) is str and len(v) <= 622, "readout size")
        numerator, sep, denominator = v.partition("/")
        den = integer(denominator,1024) if sep else 1
        need(den > 0, "positive denominator")
        value = Fraction(integer(numerator,1024), den)
        need(str(value) == v, "noncanonical readout")
        common = lcm(common,den)
        need(common.bit_length() <= 1024, "readout denominator budget")
        values.append(value)
    need(values[0] == 1, "functional misses the class")
    H, D = evaluate(h,z), evaluate(bands,z)
    for j in range(1+x):
        image = D[0][j]
        for i in range(y):
            image += values[i+1]*(D[1+i][j]+H[i][0]*D[0][j])
        need(image == 0, "functional does not kill every boundary")


def causal(s, witness, *, chosen=False):
    p, x, y, bands = read_causal(s)
    finite = s["assembly"] == "direct_sum"
    extra = {}
    need(type(witness) is dict, "malformed causal witness")
    if p == 0:
        pick = verified_selection(witness.get("selected"),x,y) if chosen else automatic_pivot(bands, x, y, finite)
        if pick is None:
            same(witness, {"selected": None}, "unexpected automatic witness")
            return dict(status="unknown", compression=False, convergence=None, obstruction=None, selected=None)
        witness = dict(witness)
        same(witness.pop("selected", None), pick, "automatic pivot")
        extra = {"selected": pick}
        if type(pick) is list:
            i, j = pick
            p = 1
        else:
            i, j = pick["rows"], pick["columns"]
            p = len(i)
        rows, cols = pivot_order(i, y), pivot_order(j, x)
        bands = [[[b[i][j] for j in cols] for i in rows] for b in bands]
        x, y = x-p, y-p
    core = {k: v for k, v in witness.items() if k not in ("shears", "projection", "nonseparation")}
    d, n = verify_polynomials(core, p, x, y, bands)
    obstruction = ("pivot_at_zero" if abs(d[0]) != 1 else
                   "infinite_inverse" if finite and len(d) > 1 else None)
    if "nonseparation" in witness:
        need(chosen and p == 1 and finite and s["objective"] == "strong"
             and obstruction == "infinite_inverse" and "shears" not in witness
             and "projection" not in witness, "invalid nonseparation scope")
        deep_class(witness["nonseparation"], d, x, y, bands)
        return dict(status="obstructed", compression=False, convergence=None,
                    obstruction="nonseparated_target", pivot_obstruction=obstruction, **extra)
    if chosen and extra and "projection" not in witness:
        need(obstruction is None, "inadmissible pivot")
    if "projection" in witness:
        need(obstruction == "infinite_inverse" and s["objective"] == "strong"
             and "shears" not in witness, "unexpected projection")
        return dict(status="obstructed", compression=False, obstruction="incomplete_target",
                    pivot_obstruction=obstruction, convergence=None,
                    projected_target=projected_target(witness["projection"], p, x, y, bands), **extra)
    compressed = obstruction is None
    convergence = target(d, n, x, y, finite) if compressed else None
    if "shears" in witness:
        need(compressed and convergence is None, "unexpected shears")
        convergence = target(d, apply_shears(witness["shears"], n, x, y), x, y, finite)
        need(convergence is not None, "shears did not yield a single delay")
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


def check(s, certificate, *, chosen=False):
    fields(certificate, "conclusion witness")
    if s["kind"] == "integral_tower":
        expected = tower(s)
    else:
        expected = dict(conclusion=causal(s, certificate["witness"], chosen=chosen), witness=certificate["witness"])
    same(certificate, expected, "integral verdict differs from independent replay")
    return expected["conclusion"]
