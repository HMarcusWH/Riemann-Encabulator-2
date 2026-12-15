"""Optional independent LP proposer for finite regression examples.

NumPy/SciPy are needed only to rediscover candidates. No numerical output is
trusted. Regeneration and the exact checks work offline using Python alone.
"""
from fractions import Fraction as Q
import json
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import linprog

from regenerate import coefficients, cells, wire, checked


def solve(rows, width, estimate):
    """Select exact pivots. Keep rational approximations only in free columns."""
    reduced = []
    for row in rows:
        a = list(map(Q, row))
        for pivot, basis in reduced:
            if a[pivot]:
                a = [x - y*a[pivot] for x, y in zip(a, basis)]
        pivot = next((i for i in range(width) if a[i]), None)
        if pivot is None:
            if a[-1]:
                raise ValueError("inconsistent active set")
            continue
        reduced.append((pivot, [x/a[pivot] for x in a]))
    x = [Q(float(v)).limit_denominator(10**6) for v in estimate]
    for i, row in reversed(reduced):
        x[i] = row[-1] - sum(row[j]*x[j] for j in range(width) if j != i)
    return x


def propose(matrix):
    # A scalar Toeplitz dual b=(q,0,...,0) suffices for these cases.
    B = np.asarray(matrix, dtype=float)
    h, d = B.shape
    lower = []
    for sign in (-1, 1):
        dual = linprog(-sign*B[:, 0], A_eq=B[:, 1:].T, b_eq=np.zeros(d-1), bounds=(0, 1))
        if not dual.success:
            raise ValueError(dual.message)
        full = [i for i, x in enumerate(dual.x) if x >= 1-1e-8]
        partial = [i for i, x in enumerate(dual.x) if 1e-8 < x < 1-1e-8]
        weights = solve(([matrix[i][j] for i in partial]+[-sum(matrix[i][j] for i in full)]
                         for j in range(1, d)), len(partial), dual.x[partial])
        u = dict.fromkeys(full, Q(1))
        u.update(zip(partial, weights))
        lower.append(dict(sign=str(sign), box=[[i, str(v)] for i, v in sorted(u.items()) if v]))
        if sign < 0:
            value = -sum(v*matrix[i][0] for i, v in u.items())
            # Seek an interior point of the boundary cone on the optimal face.
            # Sampled constraints generate a proposal only. The interval oracle
            # then certifies the whole circle, including between sampled angles.
            direction = np.where(dual.x > .5, 1, -1)[:, None]
            circle = np.cos(np.linspace(0, np.pi, 513)[:, None]*np.arange(1, d))
            a_ub = np.vstack([np.column_stack([direction*B[:, 1:], np.zeros(h)]),
                              np.column_stack([-circle, np.ones(len(circle))])])
            b_ub = np.r_[(-direction[:, 0]*B[:, 0]), np.ones(len(circle))]
            eq = np.column_stack([B[partial, 1:], np.zeros(len(partial))])
            fit = linprog(np.r_[np.zeros(d-1), -1], A_ub=a_ub, b_ub=b_ub,
                          A_eq=eq, b_eq=-B[partial, 0], bounds=(None, None))
            if not fit.success:
                raise ValueError(fit.message)
            active = np.where(abs(B[:, 0]+B[:, 1:]@fit.x[:-1]) < 1e-6)[0]
            a = [Q(1)]+solve((matrix[i][1:]+[-matrix[i][0]] for i in active), d-1, fit.x[:-1])
    return dict(a=list(map(str, a)), value=str(value), sign="-1", lower=lower,
                boundary="l1" if sum(map(abs, a[1:])) <= 1 else "chebyshev")


if __name__ == "__main__":
    table = cells(4096)
    cases = {}
    for exponent in range(4, 13):
        b = coefficients(table, exponent)
        proposal = propose(b)
        print(exponent, proposal["value"], proposal["boundary"], flush=True)
        cases[str(exponent)] = checked(b, proposal)
    with Path(sys.argv[1]).open('xb') as f:
        f.write(wire(cases))
