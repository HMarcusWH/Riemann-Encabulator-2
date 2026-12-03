import assert from 'node:assert/strict';
import { test } from 'node:test';
import { admitProof, encodeCanonicalGoal } from '../admission.mjs';
import { MAX_DIMENSION } from '../exact.mjs';
import { generateLeanConsumer } from '../lean-adapter.mjs';
import { certifyLinearInconsistency, certifySumOfSquares, planProof } from '../planner.mjs';
import { decodeProof, encodeProof, verifyProof } from '../verify.mjs';

const system = { variables: 2, matrix: [['1/2', '1'], ['1', '2']], rhs: ['0', '-1/3'] };
const left = ['2', '-1'];
const inconsistency = { type: 'linearSystemInconsistent', system };
const coefficients = ['5/2', '1', '1'];
const squares = [['1/2', '1'], ['3/2']];
const nonnegative = { type: 'polynomialNonnegative', coefficients };
const encoded = value => Buffer.from(encodeProof(value));
const goal = value => Buffer.from(encodeCanonicalGoal(value));
const admit = (proof, expected) => admitProof(encoded(proof), goal(expected));

test('check a rational left obstruction in the original coordinates and match an external goal', () => {
  const proof = certifyLinearInconsistency(system, { left });
  assert.deepEqual(proof.steps.map(step => step.rule), ['rationalLinearSystem', 'linearInconsistency']);
  assert.deepEqual(verifyProof(decodeProof(encodeProof(proof)), inconsistency), inconsistency);
  assert.deepEqual(planProof('linear-inconsistency', { system, witness: { left } }), proof);
  assert.equal(admit(proof, inconsistency).status, 'established');
  assert.equal(admit(certifyLinearInconsistency(system, { left: ['-2', '1'] }), inconsistency).status, 'established');
});

test('reject wrong left obstructions, a different system, and an unrelated premise', () => {
  const proof = certifyLinearInconsistency(system, { left });
  const another = { ...system, rhs: ['0', '-2/3'] };
  const anotherGoal = { ...inconsistency, system: another };
  assert.equal(admit(proof, anotherGoal).code, 'TARGET_MISMATCH');
  assert.equal(admit(certifyLinearInconsistency(another, { left }), anotherGoal).status, 'established');
  assert.throws(() => certifyLinearInconsistency(system, { left: ['1', '0'] }), /does not annihilate/);
  assert.throws(() => certifyLinearInconsistency({ ...system, rhs: ['1', '2'] }, { left }), /annihilates the original right-hand side/);
  assert.throws(() => certifyLinearInconsistency(system, { left: ['0', '0'] }), /annihilates the original right-hand side/);
  proof.steps[1].premises = ['inconsistent'];
  assert.equal(admit(proof, inconsistency).status, 'rejected');
});

test('linear facts support zero variables and zero rows and enforce original dimensions', () => {
  const emptyVariables = { variables: 0, matrix: [[], []], rhs: ['0', '1'] };
  const proof = certifyLinearInconsistency(emptyVariables, { left: ['0', '1'] });
  assert.equal(admit(proof, { type: 'linearSystemInconsistent', system: emptyVariables }).status, 'established');
  assert.throws(() => certifyLinearInconsistency({ variables: 0, matrix: [], rhs: [] }, { left: [] }),
    /annihilates the original right-hand side/);
  assert.throws(() => certifyLinearInconsistency({ variables: 3, matrix: [], rhs: [] }, { left: [] }),
    /annihilates the original right-hand side/);
  assert.throws(() => certifyLinearInconsistency({ ...system, variables: 0 }, { left }), /must have 0 entries/);
  assert.throws(() => certifyLinearInconsistency({ ...system, variables: -1 }, { left }), /invalid linear system variable count/);
  assert.throws(() => certifyLinearInconsistency({ ...system, variables: MAX_DIMENSION + 1 }, { left }),
    { code: 'RESOURCE_LIMIT' });
});

test('construct a left obstruction in original coordinates, including systems with no variables', () => {
  for (const system of [
    { variables: 2, matrix: [['0', '0'], ['0', '2'], ['0', '-3']], rhs: ['0', '2', '4'] },
    { variables: 0, matrix: [[], []], rhs: ['0', '-1'] },
  ]) {
    const proof = planProof('linear-inconsistency', { system });
    assert.equal(admit(proof, { type: 'linearSystemInconsistent', system }).status, 'established');
    assert.throws(() => planProof('linear-inconsistency', { system, witness: {} }));
  }
  for (const system of [
    { variables: 0, matrix: [], rhs: [] },
    { variables: 2, matrix: [['0', '1'], ['0', '2']], rhs: ['3', '6'] },
  ]) assert.throws(() => planProof('linear-inconsistency', { system }), { code: 'NO_CERTIFICATE' });
});

test('check all coefficients of a rational SOS identity and admit its exact polynomial goal', () => {
  const proof = certifySumOfSquares(coefficients, { squares });
  assert.deepEqual(proof.steps.map(step => step.rule), ['rationalPolynomial', 'sumOfSquares']);
  assert.deepEqual(verifyProof(decodeProof(encodeProof(proof)), nonnegative), nonnegative);
  assert.deepEqual(planProof('sum-of-squares', { coefficients, witness: { squares } }), proof);
  assert.equal(admit(proof, nonnegative).status, 'established');
  const zero = { type: 'polynomialNonnegative', coefficients: ['0'] };
  assert.equal(admit(certifySumOfSquares(['0'], { squares: [] }), zero).status, 'established');
});

test('Lean export uses the original system and supplied left obstruction for the exact goal', () => {
  const proof = certifyLinearInconsistency(system, { left });
  const result = generateLeanConsumer(encoded(proof), goal(inconsistency));
  assert.equal(result.manifest.bridge.theorem, 'Encabulator.LinearSystem.inconsistent');
  assert.match(result.expected, /¬ ∃ x : Fin 2 → ℝ, inputMatrix \*ᵥ x = rhs/u);
  assert.match(result.consumer, /multiplier ᵥ\* inputMatrix = 0/u);
  assert.match(result.consumer, /multiplier ⬝ᵥ rhs ≠ 0/u);
});

test('reject a mismatched SOS target, incorrect coefficients, and noncanonical polynomial facts', () => {
  const proof = certifySumOfSquares(coefficients, { squares });
  assert.equal(admit(proof, { ...nonnegative, coefficients: ['1', '0', '1'] }).code, 'TARGET_MISMATCH');
  assert.throws(() => certifySumOfSquares(['5/2', '0', '1'], { squares }), /do not reconstruct/);
  assert.throws(() => certifySumOfSquares(['1'], { squares: [['0', '1']] }), /do not reconstruct/);
  assert.throws(() => certifySumOfSquares(['-1'], { squares: [['1']] }), /do not reconstruct/);
  assert.throws(() => certifySumOfSquares(['1', '0'], { squares: [['1']] }), /trailing zero/);
  assert.throws(() => certifySumOfSquares([], { squares: [] }), /invalid dimension/);
  assert.throws(() => certifySumOfSquares(Array(MAX_DIMENSION + 1).fill('1'), { squares }), { code: 'RESOURCE_LIMIT' });
  assert.equal(admitProof(encoded(proof), encoded({ ...nonnegative, coefficients: ['1', '0'] })).status, 'invalid_input');
  proof.steps[1].witness = { squares, gram: [] };
  assert.equal(admit(proof, nonnegative).status, 'rejected');
});
