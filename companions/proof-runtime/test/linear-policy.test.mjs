import assert from 'node:assert/strict';
import { test } from 'node:test';
import { MAX_DIMENSION, MAX_LINEAR_DIMENSION, dimensionCeiling } from '../exact.mjs';
import { certifyLinearInconsistency } from '../planner.mjs';
import { decodeProof, encodeProof, linearPolicy, verifyLinearProof, verifyProof } from '../verify.mjs';

function wide(n) {
  const row = Array(n).fill('1');
  const system = { variables: n, matrix: [row, row], rhs: ['1', '2'] };
  return { system, goal: { type: 'linearSystemInconsistent', system } };
}

const prove = system => decodeProof(encodeProof({
  format: 'riemann-encabulator/proof-v1', conclusion: 'no',
  statement: { type: 'linearSystemInconsistent', system },
  steps: [
    { id: 's', rule: 'rationalLinearSystem', premises: [], witness: system },
    { id: 'no', rule: 'linearInconsistency', premises: ['s'], witness: { left: ['1', '-1'] } },
  ],
}));

test('version 2 lifts the linear ceiling while version 1 replay is unchanged', () => {
  const { system, goal } = wide(300);
  const proof = prove(system);
  assert.throws(() => verifyProof(proof, goal), { code: 'RESOURCE_LIMIT' });
  assert.deepEqual(verifyLinearProof(proof, goal, linearPolicy()), goal);
  assert.equal(dimensionCeiling(), MAX_DIMENSION);
  const small = wide(3);
  assert.deepEqual(verifyProof(prove(small.system), small.goal), small.goal);
  assert.deepEqual(verifyLinearProof(prove(small.system), small.goal, linearPolicy()), small.goal);
  const edge = wide(MAX_LINEAR_DIMENSION);
  assert.deepEqual(verifyLinearProof(prove(edge.system), edge.goal, linearPolicy()), edge.goal);
  const over = wide(MAX_LINEAR_DIMENSION + 1);
  assert.throws(() => verifyLinearProof(prove(over.system), over.goal, linearPolicy()), { code: 'RESOURCE_LIMIT' });
  const narrow = linearPolicy();
  narrow.limits.maxLinearDimension = MAX_DIMENSION;
  const extra = wide(MAX_DIMENSION + 1);
  assert.throws(() => verifyLinearProof(prove(extra.system), extra.goal, narrow),
    { code: 'RESOURCE_LIMIT', limit: 'maxLinearDimension', phase: 'replay' });
  assert.equal(dimensionCeiling(), MAX_DIMENSION);
});

test('version 2 policies are strict and witnesses still matter', () => {
  const { system, goal } = wide(40);
  const proof = prove(system);
  const policy = linearPolicy();
  const variants = [
    [{ ...policy, format: 'riemann-encabulator/rust-proof-policy-v1' }, 'UNSUPPORTED_GOAL'],
    [{ ...policy, allowedRules: [...policy.allowedRules, 'positiveByLdl'] }, 'UNSUPPORTED_GOAL'],
    [{ ...policy, limits: { ...policy.limits, maxLinearDimension: 1025 } }, 'INVALID_PROOF'],
    [{ ...policy, limits: { ...policy.limits, maxLinearDimension: 23 } }, 'INVALID_PROOF'],
    [{ ...policy, limits: { ...policy.limits, maxLinearDimension: 39 } }, 'RESOURCE_LIMIT'],
    [{ ...policy, allowedRules: ['rationalLinearSystem'] }, 'INVALID_PROOF'],
  ];
  for (const [variant, code] of variants) {
    assert.throws(() => verifyLinearProof(proof, goal, variant), { code });
  }
  const wrong = structuredClone(proof);
  wrong.steps[1].witness.left = ['1', '1'];
  assert.throws(() => verifyLinearProof(wrong, goal, policy), { code: 'INVALID_PROOF' });
  const other = structuredClone(goal);
  other.system.rhs = ['1', '3'];
  assert.throws(() => verifyLinearProof(proof, other, policy), { code: 'TARGET_MISMATCH' });
  // The planner's small certificates replay under both policies.
  const planned = certifyLinearInconsistency({ variables: 1, matrix: [['1'], ['1']], rhs: ['0', '1'] }, { left: ['1', '-1'] });
  assert.equal(verifyLinearProof(decodeProof(encodeProof(planned)), planned.statement, policy).type, 'linearSystemInconsistent');
});
