# Adapted from the executable reference in RE2 issue #52.
"""Direct correction of one-pair cubic tensors, following Beilinson–Soulé PR 6.

Python 3.11+ standard library. Run with -IB, optionally --full or --example.
This is a research prototype. It constructs lower-degree corrections to J.
It does not prove a reduction of the resulting closed class in B_3.

Use Group(zero, add, neg) with ordered, hashable labels. The group identity
labels infinity. A cubic is (P, O, z) with pole and one triples and the extra
rational zero. The other zero is the same quadratic B for every cubic.
The caller supplies genuine cubic data. The generic routine checks group
and divisor conditions. Verify the extra zero separately in the field model.
See the mathematical specification in RE2 issue #52 for the derivation.
"""

import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass
from fractions import Fraction
from itertools import combinations, combinations_with_replacement, product
import json
from typing import Callable


@dataclass(frozen=True)
class Group:
    zero: object
    add: Callable
    neg: Callable

    def sub(self, x, y):
        return self.add(x, self.neg(y))

    def total(self, labels):
        s = self.zero
        for x in labels:
            s = self.add(s, x)
        return s


def need(test, message):
    if not test:
        raise ValueError(message)


def exact(x):
    if type(x) not in (int, str, Fraction):
        raise ValueError("use an integer or exact rational")
    return Fraction(x)


def bump(v, key, coeff):
    new = v.get(key, 0) + coeff
    if new:
        v[key] = new
    else:
        v.pop(key, None)


def axpy(v, u, factor=1):
    for key, coeff in u.items():
        bump(v, key, factor * coeff)


def pair(x, y):
    return (x, y) if x <= y else (y, x)


def validate_cubic(A, key):
    P, O, z = key
    need(len(P) == len(O) == 3, "two triples required")
    need(A.total(P) == A.total(O), "unequal group sums")
    need(not set(P).intersection(O) and z not in P + O, "overlapping fibres")


def defect4(A, a, b, c):
    """The sixteen terms of 4 * (G_a(b+c) - G_a(b) - G_a(c)).

    Output keys are original quadratic columns (X,Y), not their indices.
    Equal pairs vanish. Sorting within each pair preserves multiplicities.
    """
    s = A.zero
    out = {}

    def q(x, y, r, k):
        X = pair(x, y)
        Y = pair(A.neg(r), A.add(A.add(x, y), r))
        if X != Y:
            bump(out, (X, Y), k)

    def block(x, y, r, k):
        q(x, y, r, k)
        q(x, y, s, -k)
        q(s, x, r, -k)
        q(s, y, r, -k)

    block(a, b, c, 2)
    block(a, c, b, 2)
    block(b, c, a, -2)
    q(s, s, b, 1)
    q(s, s, c, 1)
    q(s, s, A.add(b, c), 1)
    q(s, s, a, -2)
    return out


def column4(A, cubic):
    """Collect four times the quadratic coefficients for one input column."""
    validate_cubic(A, cubic)
    P, O, z = cubic
    out = {}
    weights = Counter(P)
    weights[z] -= 1
    used = 0
    for h, weight in weights.items():
        for triple, sign in ((O, 1), (P, -1)):
            u, v, w = (A.sub(x, h) for x in triple)
            for x, y in ((u, v), (A.add(u, v), w)):
                if x != A.zero and y != A.zero:
                    used += 16
                    axpy(out, defect4(A, h, x, y), -sign * weight)
    need(used <= 208, "too many quadratic occurrences")
    return out


def odd_moment(A, cubic):
    """One coordinate per inversion pair. A nonzero value is a separator."""
    P, O, z = cubic
    out = {}
    for X, Y in ((P, O), (O, (z,)), ((z,), P)):
        for x in X:
            for y in Y:
                t = A.sub(y, x)
                u = A.neg(t)
                if t != u:
                    bump(out, min(t, u), 1 if t < u else -1)
    return out


def validate_quadratic(A, X, Y):
    need(len(X) == len(Y) == 2 and X != Y, "invalid split pairs")
    need(not set(X).intersection(Y) and A.total(X) == A.total(Y),
         "quadratic pairs must be disjoint with equal sum")


def tensors4(A, cubic, Q4):
    """Check 4L = 4L2 + 4 * moment tensor e_0 in all rows."""
    P, O, z = cubic
    v = {}
    for h, k in [(h, 1) for h in P] + [(z, -1)]:
        for triple, sign in ((O, 1), (P, -1)):
            for x in triple:
                bump(v, (x, h), 4 * k * sign)
    axpy(v, local_expansion(A, Q4), -1)
    for t, m in odd_moment(A, cubic).items():
        bump(v, (t, A.zero), -2 * m)
        bump(v, (A.neg(t), A.zero), 2 * m)
    need(not v, "local tensor mismatch")


def local_expansion(A, Q):
    v = {}
    for (X, Y), k in Q.items():
        validate_quadratic(A, X, Y)
        for h in X:
            for x in X:
                bump(v, (x, h), -k)
            for y in Y:
                bump(v, (y, h), k)
    return v


# B is a separate divisor, ordered before all rational labels.
B = object()


def divisor(positive, negative):
    v = Counter(positive)
    v.subtract(negative)
    return {i: k for i, k in v.items() if k}


def j_column(zeros, poles, ones):
    """Full divisors, including infinity. J=(Df wedge D(1-f)) tensor Df."""
    d = divisor(zeros, poles)
    e = divisor(ones, poles)
    out = {}
    for i, a in d.items():
        for j, b in e.items():
            if i == j:
                continue
            forward = i is B or (j is not B and i < j)
            u, v, ab = (i, j, a*b) if forward else (j, i, -a*b)
            for k, c in d.items():
                bump(out, (u, v, k), ab*c)
    return out


def remainder(A, cubics, quadratics, linears):
    """Expand actual fibre divisors, independently of the 16-term identity."""
    residual = {}
    for key, coeff in cubics.items():
        validate_cubic(A, key)
        P, O, z = key
        axpy(residual, j_column((B, z), P, O), exact(coeff))
    for (X, Y), coeff in quadratics.items():
        validate_quadratic(A, X, Y)
        axpy(residual, j_column((B,), X, Y), -exact(coeff))
    for (i, j, k), coeff in linears.items():
        need(len({i, j, k}) == 3, "invalid degree-one symbol")
        axpy(residual, j_column((i,), (j,), (k,)), -exact(coeff))
    return residual


def linear_correction(A, tensor):
    """Expand the rational remainder by cyclic triples and repeated indices."""
    s = A.zero
    need(all(B not in key for key in tensor), "a quadratic coordinate survived")
    v = {key: k for key, k in tensor.items() if s not in key}
    out = {}

    def take(i, j, k, coeff):
        if coeff:
            bump(out, (i, j, k), coeff)
            col = j_column((i,), (j,), (k,))
            axpy(v, {key: n for key, n in col.items() if s not in key}, -coeff)

    triples = {tuple(sorted(key)) for key in v if len(set(key)) == 3}
    for i, j, k in sorted(triples):
        ri = v.get((j, k, i), 0)
        rj = -v.get((i, k, j), 0)
        rk = v.get((i, j, k), 0)
        need(ri + rj + rk == 0, "total wedge is nonzero")
        take(i, j, k, -ri)
        take(j, k, i, rk)
    for (i, j, t), coeff in list(v.items()):
        need(t in (i, j), "distinct triple left over")
        if t == i:
            take(i, s, j, coeff)
        else:
            take(j, s, i, -coeff)
    need(not v, "degree-one reconstruction failed")
    return out


def correct(A, cubics):
    """Return (odd separator coordinates, Q, L) for cubics minus Q minus L.

    For a nonzero moment both correction maps are None. For a zero moment
    the two returned maps carry original pair/triple labels and exact weights.
    """
    moments = {}
    for key, weight in cubics.items():
        validate_cubic(A, key)
        axpy(moments, odd_moment(A, key), exact(weight))
    if moments:
        return moments, None, None
    Q = {}
    for key, weight in cubics.items():
        q4 = column4(A, key)
        tensors4(A, key, q4)
        axpy(Q, q4, exact(weight) / 4)
    L = linear_correction(A, remainder(A, cubics, Q, {}))
    need(not remainder(A, cubics, Q, L), "full J replay failed")
    return {}, Q, L


def check_identity(A, a, b, c):
    """Expand both sides into pairs of basis labels using integer arithmetic."""
    target = {}
    for value, k in ((A.add(b, c), 1), (b, -1), (c, -1)):
        bump(target, (A.add(a, value), a), 4*k)
        bump(target, (a, a), -4*k)
        bump(target, (value, A.zero), -2*k)
        bump(target, (A.neg(value), A.zero), 2*k)
    witness = defect4(A, a, b, c)
    need(local_expansion(A, witness) == target, "defect identity failed")
    return target, witness


def free(n):
    return Group((0,) * n,
                 lambda x, y: tuple(a + b for a, b in zip(x, y, strict=True)),
                 lambda x: tuple(-a for a in x))


def test_universal():
    A = free(3)
    a, b, c = ((1, 0, 0), (0, 1, 0), (0, 0, 1))
    target, w = check_identity(A, a, b, c)
    need(len(w) == 16 and len(target) == 10, "unexpected universal support")
    for term in w:
        altered = w.copy()
        altered[term] *= -1
        need(local_expansion(A, altered) != target, "sign mutation escaped")
    print("Z^3: 16 columns, 10 tensor entries, 16 sign flips rejected")

    count = 0
    for n in range(1, 17):
        A = Group(0, lambda x, y: (x+y) % n, lambda x: -x % n)
        for args in product(range(n), repeat=3):
            check_identity(A, *args)
            count += 1
    print("Cyclic orders 1 through 16:", count, "specializations")

    # A generic formal cubic with six independent labels, before any
    # field-specific restrictions. The two triples have the same sum.
    A = free(6)
    u, v, w, x, y, z = [tuple(int(i == j) for j in range(6)) for i in range(6)]
    P = (u, v, w)
    O = (x, y, A.sub(A.total(P), A.add(x, y)))
    term = P, O, z
    q4 = column4(A, term)
    tensors4(A, term, q4)
    need(len(q4) <= 208, "uniform bound exceeded")
    # Translating all labels preserves the odd moment, so the difference
    # must be correctable even when the triples live in an infinite group.
    r = A.add(x, z)
    moved = tuple(A.add(r, p) for p in P), tuple(A.add(r, p) for p in O), A.add(r, z)
    need(bool(correct(A, {term: 1})[0]), "obstruction test was vacuous")
    for k in (1, Fraction(-5, 7)):
        m, q, ell = correct(A, {term: k, moved: -k})
        need(not m and q and ell, "generic translated test was vacuous")
        need(all((4 * v / k).denominator == 1 for v in [*q.values(), *ell.values()]),
             "denominator bound")
        for cols in (q, ell):
            first = next(iter(cols))
            lost = cols.pop(first)
            need(lost and remainder(A, {term: k, moved: -k}, q, ell),
                 "deleted correction was not detected")
            cols[first] = lost
    print("Z^6: full J replay for a translated difference, integer and rational scales")


def prime_cubics(p):
    """Generate genuine one-pair data directly by multiplying linear forms.

    For p among the odd primes in the driver use B=X^2-DY^2. Infinity is p.
    Store homogeneous forms in ascending X-degree with Y suppressed.
    """
    s = p
    D = next(d for d in range(2, p) if pow(d, (p-1)//2, p) == p-1)

    def add(a, b):
        if a == s:
            return b
        if b == s:
            return a
        if (a+b) % p == 0:
            return s
        return (a*b + D) * pow((a+b) % p, -1, p) % p

    A = Group(s, add, lambda x: s if x == s else (-x) % p)

    def form(triple):
        f = [1]
        for x in triple:
            a, b = (1, 0) if x == s else (-x, 1)
            f = [(a*u + b*v) % p for u, v in zip(f+[0], [0]+f, strict=True)]
        # Evaluate at theta, theta^2=D, then normalize by a base-field scalar.
        u, v = (f[0]+D*f[2]) % p, (f[1]+D*f[3]) % p
        r = pow(v or u, -1, p)
        return tuple(r*t % p for t in f)

    buckets = defaultdict(list)
    for P in combinations_with_replacement(range(p+1), 3):
        buckets[A.total(P)].append((P, form(P)))
    result = []
    for line in buckets.values():
        for (P, f), (O, g) in combinations(line, 2):
            if not set(P).isdisjoint(O):
                continue
            c0, c1, c2, c3 = [(x-y) % p for x, y in zip(f, g, strict=True)]
            need((c2 or c3) and (c0+D*c2) % p == (c1+D*c3) % p == 0,
                 "P-O did not factor through B")
            z = -c2 * pow(c3, -1, p) % p if c3 else s
            result.append((P, O, z))
    return A, result


def kernel(A, keys):
    """Generate one rational dependency for each nonpivot moment column."""
    pivots, cycles = {}, []
    for term in keys:
        col = {i: Fraction(c) for i, c in odd_moment(A, term).items()}
        v = {term: Fraction(1)}
        while col:
            i = min(col)
            if i not in pivots:
                pivots[i] = col, v
                break
            ref, w = pivots[i]
            factor = -col[i] / ref[i]
            axpy(col, ref, factor)
            axpy(v, w, factor)
        if not col:
            cycles.append(v)
    return len(pivots), cycles


def run_cases(p, full, show=False):
    A, keys = prime_cubics(p)
    rank, cycles = kernel(A, keys)
    need(len(keys) == {3: 8, 5: 72, 7: 328, 11: 2748, 13: 6118}[p], "symbol count")
    need(rank == (p-1)//2 and rank + len(cycles) == len(keys), "odd rank")
    for term in keys:
        q4 = column4(A, term)
        need(len(q4) <= 208, "column limit")
        tensors4(A, term, q4)
    chosen = cycles if full else cycles[:5]
    for v in chosen:
        m, q, ell = correct(A, v)
        need(not m, "incorrect kernel element")
    if show:
        for v in cycles:
            m, q, ell = correct(A, v)
            if q and ell:
                doc = {"p": p, "infinity": p, "B": "X^2 - 2*Y^2",
                       "convention": "J(cubics - quadratics - linears) = 0"}
                for name, data in [("cubics", v), ("quadratics", q), ("linears", ell)]:
                    doc[name] = [[str(k), key] for key, k in sorted(data.items())]
                print(json.dumps(doc, indent=2))
                return
        raise ValueError("no mixed example")
    print(f"F_{p}: {len(keys)} local identities, rank {rank}, "
          f"{len(chosen)}/{len(cycles)} full J replays", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--full", action="store_true", help="all moment kernel bases through p=13")
    parser.add_argument("--example", action="store_true", help="print a certificate over F_5")
    args = parser.parse_args()
    if args.example:
        run_cases(5, False, show=True)
        return
    test_universal()
    for p in ((3, 5, 7, 11, 13) if args.full else (3, 5, 7)):
        run_cases(p, args.full)


if __name__ == "__main__":
    main()
