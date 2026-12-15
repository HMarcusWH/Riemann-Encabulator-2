"""Independent integer construction and direct ordered-pair and triple controls."""
from collections import defaultdict
from fractions import Fraction
from itertools import product
from math import isqrt, lcm
from pathlib import Path
import json
import subprocess

CHECK = """
import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
import {aggregateSignedCorrelation, gramTiles} from './domains/signed-correlation.mjs';
import {verifyOperatorReconstruction, verifyOperatorAdjoint} from './domains/operators.mjs';
import {ZERO, add, writeRational, readRational} from './exact.mjs';
const {problem, grouped, triples} = JSON.parse(readFileSync(0,'utf8'));
const result = aggregateSignedCorrelation(problem,{traceCutoff:triples.length});
assert.deepEqual(result.grouped, grouped);
assert.deepEqual(result.q2Bins, triples);
assert.ok(result.correctionBins > 0);
const reassembled = result.crossProducts.map(row => row.map(()=>ZERO));
let tiles = 0;
for (const {row,column,target,left,right} of gramTiles(problem)) {
  if (row === column) assert.ok(verifyOperatorAdjoint(right,left));
  assert.ok(verifyOperatorReconstruction(target,{left,right}));
  for (const e of target.entries) {
    const i=row+e.row, j=column+e.column;
    reassembled[i][j] = add(reassembled[i][j], readRational(e.coefficient));
    if (row !== column) reassembled[j][i] = reassembled[i][j];
  }
  if (target.entries.length) target.entries.pop();
  else target.entries.push({row:0,column:0,coefficient:'1'});
  assert.equal(verifyOperatorReconstruction(target,{left,right}),false);
  tiles++;
}
assert.deepEqual(reassembled.map(row=>row.map(writeRational)),result.crossProducts);
console.log(JSON.stringify([grouped.length, tiles, result.lowBins.length, result.correctionBins, result.q2]));
"""


def case(n):
    j, degree = 2**n, (n+1)//3
    cells = []
    left, end = j, (n+1)*j
    while left < end:
        width = 2**(left.bit_length()-4)
        cells.append((left, width))
        left += width
    if not (left == end):
        raise ArithmeticError("cells do not partition the grid")
    den = lcm(*(w**(degree-1) for _, w in cells), *(j*abs(k*k-1) for k in range(0, degree, 2)))
    mu = [0, 1] + [0]*(j-1)
    for i in range(1, j+1):
        for m in range(2*i, j+1, i):
            mu[m] -= mu[i]
    rows = {}
    for d in range(isqrt(j)+1, j+1):
        if not mu[d]:
            continue
        row = []
        for u, w in cells:
            moments = [-mu[d]*(j//d)*w*den//(j*(1-k*k)) if k % 2 == 0 else 0
                       for k in range(degree)]
            for y in range(d*((u+d-1)//d), u+w, d):
                x = 2*(y-u)-w
                # k <= 2 in this family
                for k, t in enumerate([den, den*x//w, 2*den*x*x//(w*w)-den][:degree]):
                    moments[k] += mu[d]*t
            row.extend(moments)
        rows[d] = row
    grouped, gram = defaultdict(int), {}
    for i, a in enumerate(rows):
        for b in list(rows)[:i+1]:
            v = sum(x*y for x, y in zip(rows[a], rows[b]))
            grouped[lcm(a, b)] += v*(1 if a == b else 2)
            if n <= 7:
                gram[a, b] = gram[b, a] = v
    total = len(rows)
    triples = []
    if n <= 7:
        triples = [0]*(j*j)
        for a, b, c in product(rows, repeat=3):
            key = lcm(a, b, c)
            if a != b and c != b and key <= len(triples):
                triples[key-1] += (total-2+(a == c))*(gram[a, b]*gram[c, b]+gram[a, c]*gram[b, b])
    data = dict(problem=dict(labels=list(rows), rows=[list(map(str, r)) for r in rows.values()],
                             population=total, cutoff=n*n*j, denominator=str(den)),
                grouped=[[k, str(Fraction(v, den**2))] for k, v in sorted(grouped.items())],
                triples=[str(Fraction(v, den**4)) for v in triples])
    answer = subprocess.check_output(
        ["node", "--input-type=module", "-e", CHECK], input=json.dumps(data).encode(),
        cwd=Path(__file__).resolve().parents[3] / "companions/proof-runtime")
    return json.loads(answer)


if __name__ == "__main__":
    results = [case(n) for n in range(5, 11)]
    print(results)
    if not (results[0][-1] == "5912169/32"):
        raise ArithmeticError("wrong Q2 trace at level 5")
    if not ([sum(col) for col in list(zip(*results))[:4]] == [139042, 478, 169632, 14971]):
        raise ArithmeticError("unexpected bin or mutation coverage")
