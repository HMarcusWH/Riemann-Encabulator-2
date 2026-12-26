"""Finite AF5 checks adapted from BS PR 7, pin 70ad208b24cc9705f9b3b37f71b89f5e28d5c7dc.

These are characteristic-zero tensor and polynomial checks, independent
of a comparison to residue groups. The cut labels use determinant group C3.
"""

import sys
from collections import Counter
from fractions import Fraction
from itertools import combinations, combinations_with_replacement, product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "verification"))
from check_graph_periods import mul, rank
from check_linear import require
from check_polynomial import Ring


def cut_complex(n):
    require(n in (4, 5, 6), "unsupported rank")
    labels = list(product(range(1, n), range(3)))

    def complement(x):
        return n - x[0], -x[1] % 3

    def partitions(k):
        for parts in combinations_with_replacement(labels, k):
            if sum(x for x, _ in parts) == n and sum(y for _, y in parts) % 3 == 0:
                yield parts

    def pairings(a, b, c, d):
        def join(x, y):
            return x[0] + y[0], (x[1] + y[1]) % 3

        return Counter(
            (tuple(sorted((join(a, b), c, d))), tuple(sorted((join(c, d), a, b))))
        )

    triples = list(partitions(3))
    J = [
        [Fraction(t.count(x) - t.count(complement(x))) for t in triples]
        for x in labels
        if x < complement(x)
    ]
    moves = set()
    for a, b, c, d in partitions(4):
        pairs = (pairings(a, b, c, d), pairings(a, c, b, d), pairings(a, d, b, c))
        for left, right in combinations(pairs, 2):
            col = tuple(Fraction(left[t] - right[t]) for t in triples)
            if any(col):
                moves.add(max(col, tuple(-v for v in col)))
    return J, list(map(list, zip(*sorted(moves))))


def replay_cuts(J, S):
    require(not any(map(any, mul(J, S))), "oriented pairing boundary does not vanish")
    j, s = rank(J), rank(S)
    return len(J), len(S), len(S[0]), j, s, len(S) - j - s


def matched_quartic(reverse_slot=None):
    """Check all slots symbolically before any specialization or degree truncation."""
    r = Ring(list("xmnsrkq"))
    x, m, n, s, y, k, q = [r.var(i) for i in range(7)]
    one = r.const(1)
    add, sub, mul = r.add, r.sub, r.mul
    M, S, K = add(mul(m, x), n), add(mul(s, x), y), add(mul(k, x), q)
    B = add(M, mul(sub(x, one), S))
    A = add(mul(sub(one, x), S), mul(x, K))
    C = sub(add(mul(M, S), mul(K, S)), mul(K, M))
    H, I, J = sub(S, M), sub(K, S), add(A, B)
    require(
        mul(sub(x, one), C) == sub(mul(K, B), mul(M, A)) and J == add(M, mul(x, K)),
        "matching failed",
    )
    selected = {
        2: (1, C, mul(A, S), mul(I, B)),
        9: (1, mul(M, A), mul(B, K), mul(sub(x, one), C)),
        16: (1, mul(B, S), mul(C, x), mul(H, A)),
        4: (1, r.scale(mul(C, x), -1), mul(M, A), mul(S, J)),
        18: (1, r.scale(mul(B, K), -1), C, mul(S, J)),
        5: (-1, C, mul(A, K), mul(I, J)),
        19: (-1, mul(B, M), mul(C, x), mul(H, J)),
        12: (-1, mul(M, A), mul(x, mul(K, B)), mul(sub(x, one), mul(S, J))),
    }

    def prod(*args):
        a, b = one, one
        for num, den in args:
            a, b = mul(a, num), mul(b, den)
        return a, b

    def other(previous, current):
        (a, b), (c, d) = previous, current
        return add(mul(b, d), mul(c, sub(a, b))), mul(b, d)

    v = [(x, one), (S, M), (K, S)]
    u = [other(v[i - 1], v[i]) for i in range(3)]
    minus = (r.const(-1), one)
    entries = []
    for i in range(3):
        a, b, c = v[i], v[(i + 1) % 3], v[i - 1]
        z, w = u[i], u[i - 1]
        entries += [
            (1, z),
            (1, prod(z, c[::-1], a[::-1])),
            (1, prod(w, z[::-1], b[::-1])),
            (-1, prod(z, c[::-1])),
            (1, prod(minus, w, a, z[::-1])),
            (-1, prod(w, z[::-1], b[::-1], c[::-1])),
            (1, a),
        ]
    entries.extend([(1, prod(minus, *v)), (-3, (one, one))])
    require(len(entries) == 23, "missing constant")
    for slot, (sign, (a, d)) in enumerate(entries):
        require(a and d and (a != d or slot == 22), "invalid encoder argument")
        if slot in selected:
            coefficient, P, Q, diff = selected[slot]
            if reverse_slot == slot:
                P, Q = Q, P
            require(
                sign == coefficient and mul(a, Q) == mul(d, P) and sub(Q, P) == diff,
                "incorrect matched quartic",
            )
        else:
            for divisor in (x, M, S, K, A, B, C):
                while True:
                    left, right = r.divide(a, divisor), r.divide(d, divisor)
                    if left is None or right is None:
                        break
                    a, d = left, right
            require(
                max(r.degree(a, 0), r.degree(d, 0)) <= 2, "unexpected surviving degree"
            )
    # Disjoint linear factors prove coprimality. The degree-three difference
    # of the two monic quartics gives the additional homogeneous zero at infinity.
    roots = (2, 3, 4, Fraction(-7, 9)), (Fraction(1, 3), -2, Fraction(-5, 3), -8)
    require(set(roots[0]).isdisjoint(roots[1]), "common factor")
    P, O = [prod(*[(add(x, r.const(t)), one) for t in row])[0] for row in roots]
    difference = r.scale(
        mul(add(mul(x, x), one), sub(r.scale(x, 2), one)), Fraction(88, 9)
    )
    require(
        sub(P, O) == difference and r.degree(difference, 0) == 3, "example mismatch"
    )
    return list(selected)


if __name__ == "__main__":
    for n in (4, 5, 6):
        print(n, replay_cuts(*cut_complex(n)))
    print("matched quartic", matched_quartic())
