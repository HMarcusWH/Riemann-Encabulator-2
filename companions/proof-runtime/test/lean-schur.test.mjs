import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';
import { encodeCanonicalGoal } from '../admission.mjs';
import { generateLeanConsumer } from '../lean-adapter.mjs';
import { certifySingularSchur } from '../planner.mjs';
import { encodeProof } from '../verify.mjs';

const example = kind => JSON.parse(readFileSync(new URL(
  `../examples/singular-schur.${kind}.json`, import.meta.url), 'utf8'));
const input = example('input');
const goal = example('goal');
const proofBytes = witness => Buffer.from(encodeProof(certifySingularSchur(input.matrix, witness)));
const goalBytes = value => Buffer.from(encodeCanonicalGoal(value));

test('Schur exports the same target for rescaled kernel certificates', () => {
  const first = generateLeanConsumer(proofBytes(input.witness), goalBytes(goal));
  const second = generateLeanConsumer(proofBytes({
    ...input.witness, kernel: ['1/2', '-1/2'], scale: '-4',
  }), goalBytes(goal));
  assert.equal(first.expected, second.expected);
  assert.equal(first.manifest.goalSha256, second.manifest.goalSha256);
  assert.notEqual(first.consumer, second.consumer);
  assert.notEqual(first.manifest.proofSha256, second.manifest.proofSha256);
  assert.equal(first.manifest.bridge.theorem, 'Encabulator.SingularSchur.resonant_energy');
  assert.match(first.consumer, /predecessor_checked : predecessor.PosSemidef/);
  assert.match(first.consumer, /coupling_checked : coupling ≠ 0/);
  assert.match(first.consumer, /resonant_energy targetMatrix/);
});

test('Schur generation requires the exact original matrix, witness and value', () => {
  for (const change of [
    { matrix: [['1','1','1'],['1','1','0'],['1','0','4']] },
    { witness: ['-2','1','1'] }, { quadraticValue: '-2' },
  ]) {
    assert.throws(() => generateLeanConsumer(proofBytes(input.witness), goalBytes({ ...goal, ...change })),
      { code: 'TARGET_MISMATCH' });
  }
});
