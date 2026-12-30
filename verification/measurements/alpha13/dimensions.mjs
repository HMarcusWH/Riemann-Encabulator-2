// Run from the parent of node_modules containing the unpacked tarball.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
import * as root from '@riemann-encabulator/proof-runtime';
import * as exact from '@riemann-encabulator/proof-runtime/exact';

const pkg = JSON.parse(readFileSync(new URL('./package.json', import.meta.resolve('@riemann-encabulator/proof-runtime'))));
const shape = obj => Object.fromEntries(Object.entries(obj).map(([k, v]) =>
  [k, typeof v === 'function' ? 'function/' + v.length : typeof v]));
const digest = path => createHash('sha256').update(readFileSync(path)).digest('hex');
const original = process.argv[2] === 'before';
const {ONE, ZERO, matrixVector, vectorAdd, dot, signedGram, explicitGram} = exact;
assert.equal(root.ProofError, exact.ProofError);
assert.equal('dot' in root, false);
const counts = {valid: 0, rejected: 0, typeError: 0, silentlyReturned: 0};
const invalid = op => {
  try { op(); counts.silentlyReturned++; }
  catch (e) {
    if (e instanceof root.ProofError && e.code === 'INVALID_PROOF') counts.rejected++;
    else if (e instanceof TypeError) counts.typeError++;
    else throw e;
  }
};
const check = (actual, expected) => { assert.deepEqual(actual, expected); counts.valid++; };
const ones = n => Array(n).fill(ONE), total = n => [BigInt(n), 1n];
for (let n = 0; n <= 4; n++) {
  for (let m = 0; m <= 4; m++) {
    const x = ones(n), y = ones(m);
    if (n !== m) {
      for (const op of [dot, vectorAdd, signedGram, explicitGram]) invalid(() => op(x, y, ONE));
    } else {
      check(dot(x, y), total(n));
      check(vectorAdd(x, y), Array(n).fill(total(2)));
      check(signedGram(x, y, ONE), Array(n).fill(Array(n).fill(ZERO)));
      check(explicitGram(x, y), {determinant: ZERO, vector: Array(n).fill(ZERO)});
    }
    for (let k = 0; k <= 4; k++) {
      const v = ones(k);
      if (n === m && m === k) check(matrixVector([x,y], v), [total(k), total(k)]);
      else invalid(() => matrixVector([x, y], v));
    }
  }
}
for (const n of [25, 1024]) check(dot(ones(n), ones(n)), total(n));
check(matrixVector([], ones(3)), []);
check(matrixVector([ones(2), [ZERO, ONE], ones(2)], ones(2)), [total(2), ONE, total(2)]);
if (!original) assert.deepEqual(counts, {valid: 29, rejected: 200, typeError: 0, silentlyReturned: 0});
console.log(JSON.stringify({
  name: pkg.name, version: pkg.version, private: pkg.private, subpaths: pkg.exports,
  sharedProofError: root.ProofError === exact.ProofError,
  root: shape(root), exact: shape(exact), counts,
  tarballSha256: digest(process.argv[3]), exactSha256: digest(new URL(import.meta.resolve(pkg.name + '/exact'))),
}, null, 2));
