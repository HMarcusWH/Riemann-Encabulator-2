"""Regenerate six scales and compare twelve proof replays to rational elimination."""
import json
from fractions import Fraction as Q
from math import gcd, lcm, ceil
from pathlib import Path
import subprocess

CHECK = """
import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
import {planAdaptiveMinimum,checkAdaptiveMinimum} from './domains/covariance.mjs';
for (const {problem,point,value} of JSON.parse(readFileSync(0,'utf8'))) {
  const proof = planAdaptiveMinimum(problem);
  const answer = checkAdaptiveMinimum(problem,proof);
  assert.deepEqual(answer.point, point);
  assert.equal(answer.conditionalTotal, value);
  const bad = structuredClone(problem);
  bad.gram[0][1] = bad.gram[1][0] = '0';
  assert.throws(()=>checkAdaptiveMinimum(bad,proof));
  proof.proof.statement.value = '0';
  assert.throws(()=>checkAdaptiveMinimum(problem,proof));
}
"""
I = range(3)


def columns(j):
    n = 2*j
    mu = [0, 1] + [0]*(n-1)
    for d in range(1, n+1):
        for i in range(d+d, n+1, d):
            mu[i] -= mu[d]
    harmonic = lambda w: sum(Q(x, k) for k, x in enumerate(w, 1))
    u, v = [[int(a < k <= a+j//2) for k in range(1, n+1)] for a in (j, 3*j//2)]
    result = []
    for mask in (None, 1, 0):
        w = [mu[k] if k <= j or k % 2 == mask else 0 for k in range(1, n+1)]
        total = Q(-2-sum(w), j//2)
        a = (-harmonic(w)-total*harmonic(v))/(harmonic(u)-harmonic(v))
        fixed = [x+a*y+(total-a)*z for x, y, z in zip(w, u, v)]
        if not (sum(fixed) == -2 and harmonic(fixed) == 0):
            raise ArithmeticError("column constraints failed")
        result.append(fixed)
    return result


def affine(matrix):
    a = [r+[Q(1)] for r in matrix]
    for k in I:
        a[k] = [v/a[k][k] for v in a[k]]
        for i in I:
            if i != k:
                a[i] = [x-a[i][k]*y for x, y in zip(a[i], a[k])]
    objective = 1/sum(r[-1] for r in a)
    return [r[-1]*objective for r in a], objective


def matrix(values):
    return [list(map(str, r)) for r in values]


def scale(j):
    n, h, z = 2*j, j*j, 1 << (2*j.bit_length()+24)
    w = columns(j)
    d = lcm(*(x.denominator for col in w for x in col))
    residuals = []
    for col in w:
        jumps = [0]*(h+1)
        for k, x in enumerate(col, 1):
            delta = int(x*d)
            for multiple in range(k, h+1, k):
                jumps[multiple] += delta
        jumps[0] = d
        for k in range(1, h+1):
            jumps[k] = jumps[k-1]-jumps[k]
        if any(jumps[1:j+1]):
            raise ArithmeticError("residual below initial cutoff")
        residuals.append(jumps)
    indices = range(j+1, h+1)
    den = [d*d*k*(k+1) for k in indices]
    gram = [[Q(sum(r[k]*s[k]*z//t for k, t in zip(indices, den)), z)
             for r in residuals] for s in residuals]
    unit = Q(h-j, z)
    norm = sum((sum(map(abs, col))/2)**2 for col in w)/(h+1)
    scalar = Q(ceil(norm*z), z)
    b = lcm(*range(1, n+1))
    scaled = [[int(x*d)*(b//k) for k, x in enumerate(col, 1)] for col in w]
    gram_tail = [[0]*3 for _ in I]
    for k in range(2, n+1):
        for l in range(2, n+1):
            f = gcd(k, l)**2-1
            if f:
                for i in I:
                    for m in range(i+1):
                        gram_tail[i][m] += f*scaled[i][k-1]*scaled[m][l-1]
    factor = (Q(n*n, (h+1)**2)+Q(1, h+1))/(3*(d*b)**2)
    cov = [[Q((gram_tail[max(i,m)][min(i,m)]*factor*z)//1, z) for m in I] for i in I]
    for tail, charge, shift in (
        (dict(kind="scalar", value=str(scalar)), [[0]*3 for _ in I], scalar),
        (dict(kind="covariance", matrix=matrix(cov), entryError=str(Q(1,z))), cov, Q(3,z)),
    ):
        goal = [[gram[i][m]+charge[i][m]+(3*unit+shift)*(m == i) for m in I] for i in I]
        point, value = affine(goal)
        if j == 256 and tail["kind"] == "covariance":
            if not (Q(258084446, 10**10) < value < Q(258084447, 10**10)):
                raise ArithmeticError("J=256 upper outside expected interval")
        print(j, tail["kind"], float(value), flush=True)
        yield dict(problem=dict(gram=matrix(gram), entryError=str(unit), tail=tail),
                   point=list(map(str, point)), value=str(value))


if __name__ == "__main__":
    cases = [case for i in range(3, 9) for case in scale(2**i)]
    subprocess.run(["node", "--input-type=module", "-e", CHECK], input=json.dumps(cases),
                   text=True, check=True, cwd=Path(__file__).resolve().parents[3] / "companions/proof-runtime")
