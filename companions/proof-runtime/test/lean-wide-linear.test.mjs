import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { encodeCanonicalGoal } from '../admission.mjs';
import { generateLeanConsumer } from '../lean-adapter.mjs';
import { planProof } from '../planner.mjs';
import { encodeProof, linearPolicy } from '../verify.mjs';

// A wide obstruction built here so the packed tests need no repository files: 40 equations in
// 32 unknowns, where row 39 repeats row 7 with another right side. The repository's 165 x 160
// Beilinson-Soule obstruction is checked by the Lean receipts and the portable instance replay.
const EQUATIONS = 40;
const VARIABLES = 32;
const matrix = Array.from({ length: EQUATIONS }, (_, i) => Array.from({ length: VARIABLES }, (_, j) => {
  if (j === i % VARIABLES) return '1';
  if (j === (i + 1) % VARIABLES) return `${-(i % 5) - 1}/${[7, 11, 13][i % 3]}`;
  return '0';
}));
matrix[39] = [...matrix[7]];
const rhs = matrix.map((_, i) => String(i % 4));
rhs[39] = '1/2';
const system = { variables: VARIABLES, matrix, rhs };
const left = Array.from({ length: EQUATIONS }, (_, i) => (i === 7 ? '-1' : i === 39 ? '1' : '0'));
const statement = { type: 'linearSystemInconsistent', system };
const certificate = {
  format: 'riemann-encabulator/proof-v1',
  conclusion: 'outside-span',
  statement,
  steps: [
    { id: 'system', rule: 'rationalLinearSystem', premises: [], witness: system },
    { id: 'outside-span', rule: 'linearInconsistency', premises: ['system'], witness: { left } },
  ],
};
const files = {
  'proof.json': Buffer.from(encodeProof(certificate)),
  // encodeCanonicalGoal checks the version 1 ceiling; the canonical bytes are the proof encoding.
  'goal.json': Buffer.from(encodeProof(statement)),
};
const wide = name => files[name];
const policy = linearPolicy();
const example = suffix => JSON.parse(readFileSync(new URL(`../examples/linear-inconsistency.${suffix}.json`, import.meta.url), 'utf8'));

test('a wide obstruction is admitted under policy version 2 and exported as a sparse row combination', () => {
  const result = generateLeanConsumer(wide('proof.json'), wide('goal.json'), { policy });
  assert.equal(result.manifest.rule, 'linearInconsistency');
  assert.equal(result.manifest.proofSha256, createHash('sha256').update(wide('proof.json')).digest('hex'));
  assert.equal(result.manifest.bridge.theorem, 'Encabulator.LinearSystem.inconsistent');
  assert.match(result.expected, /^set_option maxRecDepth 100000$/mu);
  assert.match(result.expected, /def inputMatrix : Matrix \(Fin 40\) \(Fin 32\) ℝ/u);
  assert.match(result.consumer, /multiplier : Fin 40 → ℝ := Pi\.single 7 \(-1 : ℝ\) \+ Pi\.single 39 \(1 : ℝ\)$/mu);
  assert.match(result.consumer, /have row7 : inputMatrix 7 = !\[/u);
  assert.match(result.consumer, /have row39 : inputMatrix 39 = !\[/u);
  assert.match(result.consumer, /^#print axioms EncabulatorConsumer\.checked$/mu);
  assert.doesNotMatch(result.consumer, /fin_cases/u);
});

test('the default route keeps the version 1 ceiling and a changed multiplier is refused', () => {
  assert.throws(() => generateLeanConsumer(wide('proof.json'), wide('goal.json')), { code: 'RESOURCE_LIMIT' });
  const proof = JSON.parse(wide('proof.json'));
  proof.steps[1].witness.left[39] = '2';
  assert.throws(() => generateLeanConsumer(Buffer.from(encodeProof(proof)), wide('goal.json'), { policy }),
    { code: 'INVALID_PROOF' });
  const restricted = { ...policy, allowedRules: ['rationalLinearSystem'] };
  assert.throws(() => generateLeanConsumer(wide('proof.json'), wide('goal.json'), { policy: restricted }));
});

test('small systems render exactly as before, with or without the version 2 policy', () => {
  const proof = Buffer.from(encodeProof(planProof('linear-inconsistency', example('input'))));
  const goal = Buffer.from(encodeCanonicalGoal(example('goal')));
  const plain = generateLeanConsumer(proof, goal);
  assert.doesNotMatch(plain.expected, /maxRecDepth/u);
  assert.match(plain.consumer, /fin_cases j/u);
  assert.deepEqual(generateLeanConsumer(proof, goal, { policy }), plain);
});
