"""Enumerate primitive triples up to 64 and check complete prime roles."""
import json
from math import gcd, prod
from pathlib import Path
import subprocess

CHECK = """
import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
import { verifyHeightLedger } from './domains/height-ledger.mjs';
let count = 0;
for (const {values,factorizations,radical,primitive} of JSON.parse(readFileSync(0,'utf8'))) {
  const problem = {values,primitiveSum:true,layers:[]};
  const witness = {factorizations,radical,layers:[]};
  if (primitive) {
    const report = verifyHeightLedger(problem,witness);
    assert.ok(report.pairwiseCoprime);
    assert.equal(report.radical,radical);
    count++;
  } else assert.throws(()=>verifyHeightLedger(problem,witness),/primitive/);
  assert.throws(()=>verifyHeightLedger({...problem,primitiveSum:false},{...witness,radical:'0'}),/radical/);
}
console.log('Primitive sums',count);
"""


def factors(n):
    result = []
    for p in range(2, n+1):
        power = 0
        while n % p == 0:
            power += 1
            n //= p
        if power:
            result.append([p, power])
    return result


if __name__ == "__main__":
    cases = []
    for c in range(2, 65):
        for a in range(1, c//2+1):
            values = [a, c-a, c]
            factorizations = list(map(factors, values))
            radical = prod(p for p, _ in factors(prod(values)))
            cases.append(dict(values=list(map(str, values)), factorizations=factorizations,
                              radical=str(radical), primitive=gcd(a, c) == 1))
    subprocess.run(["node", "--input-type=module", "-e", CHECK], input=json.dumps(cases),
                   text=True, check=True, cwd=Path(__file__).resolve().parents[3] / "companions/proof-runtime")
