import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { encodeCanonicalGoal } from '../admission.mjs';
import { generateLeanConsumer } from '../lean-adapter.mjs';
import { planProof } from '../planner.mjs';
import { encodeProof } from '../verify.mjs';

// The degree-5 Beilinson-Soule obstruction: 165 equations in 160 unknowns.
const wide = name => readFileSync(new URL(`../../../qa/integration/beilinson-soule/obstruction-d5/${name}`, import.meta.url));
const policy = JSON.parse(wide('policy.json'));
const example = suffix => JSON.parse(readFileSync(new URL(`../examples/linear-inconsistency.${suffix}.json`, import.meta.url), 'utf8'));

test('a wide obstruction is admitted under policy version 2 and exported as a sparse row combination', () => {
  const result = generateLeanConsumer(wide('proof.json'), wide('goal.json'), { policy });
  assert.equal(result.manifest.rule, 'linearInconsistency');
  assert.equal(result.manifest.proofSha256, createHash('sha256').update(wide('proof.json')).digest('hex'));
  assert.equal(result.manifest.bridge.theorem, 'Encabulator.LinearSystem.inconsistent');
  assert.match(result.expected, /^set_option maxRecDepth 100000$/mu);
  assert.match(result.expected, /def inputMatrix : Matrix \(Fin 165\) \(Fin 160\) ℝ/u);
  assert.match(result.consumer, /multiplier : Fin 165 → ℝ := Pi\.single 25 \(-1 : ℝ\) \+ Pi\.single 73 \(1 : ℝ\)$/mu);
  assert.match(result.consumer, /have row25 : inputMatrix 25 = !\[/u);
  assert.match(result.consumer, /have row73 : inputMatrix 73 = !\[/u);
  assert.match(result.consumer, /^#print axioms EncabulatorConsumer\.checked$/mu);
  assert.doesNotMatch(result.consumer, /fin_cases/u);
});

test('the default route keeps the version 1 ceiling and a changed multiplier is refused', () => {
  assert.throws(() => generateLeanConsumer(wide('proof.json'), wide('goal.json')), { code: 'RESOURCE_LIMIT' });
  const proof = JSON.parse(wide('proof.json'));
  proof.steps[1].witness.left[73] = '2';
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
