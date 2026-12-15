import assert from 'node:assert/strict';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import { performance } from 'node:perf_hooks';

const includeComplement = process.argv[3] === '--include-complement';
if (process.argv.length !== (includeComplement ? 4 : 3)) {
  throw new Error('Usage: node verification/compare_node_proofs.mjs BASELINE_ROOT [--include-complement]');
}

async function runtime(name, base) {
  const { planProof } = await import(new URL('planner.mjs', base));
  const { encodeProof, decodeProof, verifyProof } = await import(new URL('verify.mjs', base));
  return { name, planProof, encodeProof, decodeProof, verifyProof };
}

const oldRoot = resolve(process.argv[2], 'companions', 'proof-runtime');
const previous = await runtime('baseline', pathToFileURL(oldRoot + '/'));
const current = await runtime('current', new URL('../companions/proof-runtime/', import.meta.url));
assert.notEqual(previous.planProof, current.planProof, 'Supply a separate baseline source tree');

const indices = Array.from({ length: 24 }, (_, i) => i);
const rows = fn => indices.map(i => indices.map(j => String(fn(i, j))));
const identity = rows((i, j) => Number(i === j));
const dense = rows((i, j) => i === j ? '39/2' : ['-1/3', '2/5', '3/7'][(i + j) % 3]);
const factor = rows((i, j) => i === j ? 26 : (i + j) % 3 - 1);
// All integer products and partial sums fit exactly in a JavaScript Number.
const shifted = rows((i, j) => indices.reduce((s, k) => s + factor[i][k] * factor[j][k], Number(i === j)));
const vector = indices.map(String);
const fixtures = [
  ['spectral-core-shift', { matrix: identity, columns: dense, epsilon: '0' }, 1],
  ['affine-quadratic', { hessian: dense, linear: vector, constraints: factor.slice(0, 10), rhs: vector.slice(0, 10) }, 1],
  ['positive-definite', { matrix: dense }, 3],
  ['positive-definite', { matrix: shifted, shiftedFactor: { shift: '1', factor } }, 5],
  ['signed-gram', { left: vector, right: vector.toReversed(), coefficient: '4/5' }, 15],
  ['spectral-complement-budget', { matrix: identity, columns: identity.slice(0, 12), epsilon: '1', gamma: '2' }, 3],
];

const results = [];
for (const [kind, input, count] of fixtures) {
  // The original alpha.1 baseline lacks the complement rule.
  const versions = kind === 'spectral-complement-budget' && !includeComplement ? [current] : [previous, current];
  const proof = versions[0].planProof(kind, input);
  const wire = versions[0].encodeProof(proof);
  for (const r of versions) {
    assert.equal(r.encodeProof(r.planProof(kind, input)), wire);
    assert.deepEqual(r.verifyProof(r.decodeProof(wire), proof.statement), proof.statement);
  }
  for (const stage of ['plan', 'verify']) {
    const samples = Object.fromEntries(versions.map(r => [r.name, []]));
    for (let k = -2; k < 9; k++) {
      for (const r of k % 2 ? versions : versions.toReversed()) {
        const start = performance.now();
        for (let n = 0; n < count; n++) {
          if (stage === 'plan') r.planProof(kind, input);
          else r.verifyProof(proof, proof.statement);
        }
        if (k >= 0) samples[r.name].push((performance.now() - start) / count);
      }
    }
    const medianMs = Object.fromEntries(versions.map(({ name }) => [name,
      samples[name].toSorted((a, b) => a - b)[4]]));
    const fixture = input.shiftedFactor ? 'positive-definite-shifted-factor' : kind;
    results.push({ fixture, stage, count, bytes: Buffer.byteLength(wire), medianMs, samplesMs: samples });
  }
}
console.log(JSON.stringify({ node: process.version, results }, null, 2));
