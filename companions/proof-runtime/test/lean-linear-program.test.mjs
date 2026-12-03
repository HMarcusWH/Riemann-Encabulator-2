import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { encodeCanonicalGoal } from '../admission.mjs';
import { generateLeanConsumer } from '../lean-adapter.mjs';
import { certifyLinearProgram } from '../planner.mjs';
import { encodeProof } from '../verify.mjs';

const fixture = suffix => JSON.parse(readFileSync(new URL(`../examples/linear-program-infeasible.${suffix}.json`, import.meta.url), 'utf8'));
const goal = value => Buffer.from(encodeCanonicalGoal(value));
const proof = certificate => Buffer.from(encodeProof(certificate));

test('Farkas export checks the exact multiplier against the independent equality-form goal', () => {
  const { problem, witness } = fixture('input');
  const result = generateLeanConsumer(proof(certifyLinearProgram(problem, witness)), goal(fixture('goal')));
  assert.equal(result.manifest.status, 'generated');
  assert.equal(result.manifest.rule, 'linearProgramCertificate');
  assert.equal(result.manifest.bridge.theorem, 'Encabulator.LinearProgram.farkas_infeasible');
  assert.match(result.expected, /¬ ∃ x : Fin 1 → ℝ/u);
  assert.match(result.consumer, /0 ≤ \(multiplier ᵥ\* constraints\) j/u);
  assert.match(result.consumer, /multiplier ⬝ᵥ rhs < 0/u);
});

test('Farkas export rejects a changed objective or failed multiplier before generating Lean', () => {
  const { problem, witness } = fixture('input');
  const certificate = certifyLinearProgram(problem, witness);
  const target = fixture('goal');
  const changed = { ...target, problem: { ...target.problem, objective: ['1'] } };
  assert.throws(() => generateLeanConsumer(proof(certificate), goal(changed)), { code: 'TARGET_MISMATCH' });
  certificate.steps[1].witness.dual = ['-1'];
  assert.throws(() => generateLeanConsumer(proof(certificate), goal(target)));
});
