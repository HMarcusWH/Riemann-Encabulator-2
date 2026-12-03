import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { encodeCanonicalGoal } from '../admission.mjs';
import { generateLeanConsumer, generateLeanSignedGramCheckerConsumer } from '../lean-adapter.mjs';
import { planProof } from '../planner.mjs';
import { encodeProof } from '../verify.mjs';

const fixture = file => JSON.parse(readFileSync(new URL(`../examples/${file}`, import.meta.url), 'utf8'));
const proofFor = mode => Buffer.from(encodeProof(planProof(mode, fixture(`${mode}.input.json`))));
const goalFor = mode => Buffer.from(encodeCanonicalGoal(fixture(`${mode}.goal.json`)));

test('signed Gram refinement uses the same independent target and evaluates an exact rational predicate', () => {
  const proof = proofFor('signed-gram');
  const goal = goalFor('signed-gram');
  const original = generateLeanConsumer(proof, goal);
  const result = generateLeanSignedGramCheckerConsumer(proof, goal);
  assert.equal(result.expected, original.expected);
  assert.equal(result.manifest.proofSha256, original.manifest.proofSha256);
  assert.equal(result.manifest.goalSha256, original.manifest.goalSha256);
  assert.equal(result.manifest.status, 'generated');
  assert.equal(result.manifest.refinement.predicate, 'Encabulator.SignedGram.check');
  assert.match(result.consumer, /import EncabulatorSignedGram/);
  assert.match(result.consumer, /weight := \(2 : ℚ\)/u);
  assert.match(result.consumer, /theorem premiseAccepted : check premises = true := by decide \+kernel/);
  assert.match(result.consumer, /check_sound premises premiseAccepted/);
  assert.equal(original.manifest.refinement, undefined);
});

test('signed Gram refinement rejects other rules and mismatched goals', () => {
  assert.throws(() => generateLeanSignedGramCheckerConsumer(proofFor('positive-definite'), goalFor('positive-definite')),
    { code: 'UNSUPPORTED_LEAN_RULE' });
  assert.throws(() => generateLeanSignedGramCheckerConsumer(proofFor('signed-gram'), goalFor('positive-definite')));
});
