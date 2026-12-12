import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { encodeCanonicalGoal } from '../admission.mjs';
import { generateLeanConsumer, generateLeanSpectralCheckerConsumer } from '../lean-adapter.mjs';
import { planProof } from '../planner.mjs';
import { encodeProof } from '../verify.mjs';

const mode = 'spectral-core-shift';
const fixture = suffix => JSON.parse(readFileSync(new URL(`../examples/${mode}.${suffix}.json`, import.meta.url), 'utf8'));
const proof = () => Buffer.from(encodeProof(planProof(mode, fixture('input'))));
const goal = value => Buffer.from(encodeCanonicalGoal(value));

test('spectral Lean export binds the exact target and the supplied projector, leakage, and LDL factors', () => {
  const result = generateLeanConsumer(proof(), goal(fixture('goal')));
  assert.equal(result.manifest.status, 'generated');
  assert.equal(result.manifest.rule, 'spectralCoreShift');
  assert.equal(result.manifest.source.blob, '6b475df818c67d8f094cbda3dc6c7d129dfda282');
  assert.equal(result.manifest.bridge.theorem, 'Encabulator.SpectralCore.shift_bound');
  assert.match(result.expected, /lowerBound : ℝ := \(-12 : ℝ\)/u);
  assert.match(result.consumer, /projector = columns \* coordinates/);
  assert.match(result.consumer, /frobeniusSquared \(targetMatrix - projector \* targetMatrix\)/);
  assert.match(result.consumer, /factor \* diagonal pivots \* factorᴴ/u);
  assert.match(result.consumer, /shift_bound targetMatrix projector columns coordinates/);
});

test('spectral Lean export rejects a different lower bound and a different exact matrix', () => {
  const target = fixture('goal');
  assert.throws(() => generateLeanConsumer(proof(), goal({ ...target, lowerBound: '-13' })),
    { code: 'TARGET_MISMATCH' });
  target.matrix[2][2] = '-4';
  assert.throws(() => generateLeanConsumer(proof(), goal(target)), { code: 'TARGET_MISMATCH' });
});

test('compact spectral export binds the same external target and reflects the factored leakage check', () => {
  const target = fixture('goal');
  const compact = generateLeanSpectralCheckerConsumer(proof(), goal(target));
  const standard = generateLeanConsumer(proof(), goal(target));
  assert.equal(compact.manifest.goalSha256, standard.manifest.goalSha256);
  assert.equal(compact.manifest.refinement.theorem, 'Encabulator.SpectralReplay.sound');
  assert.match(compact.expected, /def targetRat/u);
  assert.match(compact.consumer, /projector := columns \* coordinates/);
  assert.match(compact.consumer, /decide \+kernel/);
  assert.throws(() => generateLeanSpectralCheckerConsumer(proof(), goal({ ...target, lowerBound: '-13' })),
    { code: 'TARGET_MISMATCH' });
});
