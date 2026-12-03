import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { encodeCanonicalGoal } from '../admission.mjs';
import { generateLeanConsumer } from '../lean-adapter.mjs';
import { planProof } from '../planner.mjs';
import { encodeProof } from '../verify.mjs';

const fixture = suffix => JSON.parse(readFileSync(new URL(`../examples/affine-quadratic.${suffix}.json`, import.meta.url), 'utf8'));
const proof = certificate => Buffer.from(encodeProof(certificate));
const goal = value => Buffer.from(encodeCanonicalGoal(value));

test('Lean export binds the exact affine minimizer, objective value, and strict uniqueness', () => {
  const result = generateLeanConsumer(proof(planProof('affine-quadratic', fixture('input'))), goal(fixture('goal')));
  assert.equal(result.manifest.rule, 'uniqueGlobalMinimum');
  assert.equal(result.manifest.bridge.theorem, 'Encabulator.AffineQuadratic.strict_minimum');
  assert.match(result.expected, /constraints \*ᵥ targetPoint = rhs ∧ objective targetPoint = targetValue/u);
  assert.match(result.expected, /x ≠ targetPoint → objective targetPoint < objective x/u);
  assert.match(result.consumer, /columns \* coordinates \+ correction \* constraints = 1/u);
  assert.match(result.consumer, /leftInverse \* lowerᵀ = 1/u);
  assert.match(result.consumer, /columnsᵀ \* hessian \* columns/u);
});

test('affine Lean export rejects a different exact value and a forged nullspace witness', () => {
  const planned = planProof('affine-quadratic', fixture('input'));
  const target = fixture('goal');
  assert.throws(() => generateLeanConsumer(proof(planned), goal({ ...target, value: '-4' })),
    { code: 'TARGET_MISMATCH' });
  planned.steps.find(step => step.rule === 'kernelBasis').witness.columns[0] = ['1', '0'];
  assert.throws(() => generateLeanConsumer(proof(planned), goal(target)), /outside the constraint kernel/);
});

test('affine Lean export supports an unrestricted vector space and a singleton feasible space', () => {
  const unrestricted = { hessian: [['2']], linear: ['-1'], constraints: [], rhs: [] };
  const singleton = { hessian: [['-2']], linear: ['0'], constraints: [['1']], rhs: ['2'] };
  const unrestrictedGoal = { type: 'uniqueGlobalMinimum', problem: unrestricted, point: ['1/2'], value: '-1/4' };
  const singletonGoal = { type: 'uniqueGlobalMinimum', problem: singleton, point: ['2'], value: '-4' };
  const unrestrictedResult = generateLeanConsumer(proof(planProof('affine-quadratic', unrestricted)), goal(unrestrictedGoal));
  const singletonResult = generateLeanConsumer(proof(planProof('affine-quadratic', singleton)), goal(singletonGoal));
  assert.match(unrestrictedResult.expected, /constraints : Matrix \(Fin 0\)/);
  assert.match(singletonResult.consumer, /pivots : Fin 0/u);
});
