import assert from 'node:assert/strict';
import { test } from 'node:test';
import { encodeCanonicalGoal } from '../admission.mjs';
import { generateLeanConsumer } from '../lean-adapter.mjs';
import { planProof } from '../planner.mjs';
import { encodeProof } from '../verify.mjs';

const bytes = value => Buffer.from(value, 'utf8');
const goal = coefficients => bytes(encodeCanonicalGoal({ type: 'polynomialNonnegative', coefficients }));
const certificate = (coefficients, squares) => planProof('sum-of-squares', { coefficients, witness: { squares } });

test('SOS exports a global real polynomial identity and binds the submitted factors', () => {
  const coefficients = ['5/2', '1', '1'];
  const one = certificate(coefficients, [['1/2', '1'], ['3/2']]);
  const two = certificate(coefficients, [['-3/2'], ['1/2', '1']]);
  const target = goal(coefficients);
  const first = generateLeanConsumer(bytes(encodeProof(one)), target);
  const second = generateLeanConsumer(bytes(encodeProof(two)), target);
  assert.equal(first.expected, second.expected);
  assert.notEqual(first.consumer, second.consumer);
  assert.ok(first.expected.includes('∀ x : ℝ, 0 ≤ target x'));
  assert.ok(first.consumer.includes('target x = normSq (components x)'));
  assert.equal(first.manifest.source.declarations[0], `${first.manifest.source.module}.normSq_pos`);
  assert.throws(() => generateLeanConsumer(bytes(encodeProof(one)), goal(['5/2', '2', '1'])), { code: 'TARGET_MISMATCH' });
  one.steps.at(-1).witness.squares[0][1] = '2';
  assert.throws(() => generateLeanConsumer(bytes(encodeProof(one)), target), { code: 'INVALID_PROOF' });
});

test('the zero polynomial accepts an empty sum and explicit zero factors', () => {
  for (const squares of [[], [['0', '0']]]) {
    const output = generateLeanConsumer(bytes(encodeProof(certificate(['0'], squares))), goal(['0']));
    assert.ok(output.consumer.includes(`Fin ${squares.length} → ℝ`));
  }
});
