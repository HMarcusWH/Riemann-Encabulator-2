import assert from 'node:assert/strict';
import test from 'node:test';
import { verifySemialgebraicBound } from './ideal.mjs';

const polynomial = (...terms) => terms.map(([coefficient, ...exponents]) => ({ coefficient, exponents }));
const unit = polynomial(['1', 0, 0]);
const x = polynomial(['1', 1, 0]);
const yMinusOne = polynomial(['-1', 0, 0], ['1', 0, 1]);
const xPlusY = polynomial(['1', 0, 1], ['1', 1, 0]);
const equality = polynomial(['-1', 0, 0], ['1', 0, 1], ['1', 1, 0]);
const lowerObjective = polynomial(['21/4', 0, 0], ['-7/2', 0, 1], ['1/4', 0, 2],
  ['-1', 1, 0], ['1', 2, 0]);
const lowerProblem = {
  variables: 2,
  objective: lowerObjective,
  inequalities: [
    { polynomial: x, relation: 'nonnegative' },
    { polynomial: yMinusOne, relation: 'nonpositive' },
  ],
  equalities: [equality],
};
const lowerWitness = {
  kind: 'lower',
  value: '2',
  remainder: [x, polynomial(['-1/2', 0, 0], ['1/2', 0, 1])],
  inequalityMultipliers: [[unit], [unit]],
  equalityMultipliers: [polynomial(['-2', 0, 0])],
};

test('verifies a sharp rational multivariate lower bound with both inequality orientations', () => {
  // f−2 = x² + ((y−1)/2)² + x + (1−y) − 2(x+y−1).
  assert.equal(verifySemialgebraicBound(lowerProblem, lowerWitness), true);
  assert.equal(verifySemialgebraicBound(lowerProblem, { ...lowerWitness, kind: 'upper' }), false);
  assert.equal(verifySemialgebraicBound(lowerProblem, { ...lowerWitness, value: '9/4' }), false);
  const reversed = [lowerProblem.inequalities[0], { polynomial: yMinusOne, relation: 'nonnegative' }];
  assert.equal(verifySemialgebraicBound({ ...lowerProblem, inequalities: reversed }, lowerWitness), false);
});

test('verifies a multivariate upper bound using a nonconstant SOS multiplier', () => {
  // 1−f = (x+y)²(1−y).
  const objective = polynomial(['1', 0, 0], ['-1', 0, 2], ['1', 0, 3], ['-2', 1, 1],
    ['2', 1, 2], ['-1', 2, 0], ['1', 2, 1]);
  const problem = { variables: 2, objective, inequalities: [lowerProblem.inequalities[1]], equalities: [] };
  const witness = { kind: 'upper', value: '1', remainder: [], inequalityMultipliers: [[xPlusY]],
    equalityMultipliers: [] };
  assert.equal(verifySemialgebraicBound(problem, witness), true);
  const negativeFactor = polynomial(['-1', 0, 1], ['-1', 1, 0]);
  assert.equal(verifySemialgebraicBound(problem, { ...witness, inequalityMultipliers: [[negativeFactor]] }), true);
  assert.equal(verifySemialgebraicBound(problem, { ...witness, inequalityMultipliers: [[x]] }), false);
});

test('equality terms are unrestricted signed polynomials tied to the exact equalities', () => {
  // f = (x−y)² + (x−y)(y−x²).
  const difference = polynomial(['-1', 0, 1], ['1', 1, 0]);
  const constraint = polynomial(['1', 0, 1], ['-1', 2, 0]);
  const objective = polynomial(['-1', 1, 1], ['1', 2, 0], ['1', 2, 1], ['-1', 3, 0]);
  const problem = { variables: 2, objective, inequalities: [], equalities: [constraint] };
  const witness = { kind: 'lower', value: '0', remainder: [difference], inequalityMultipliers: [],
    equalityMultipliers: [difference] };
  assert.equal(verifySemialgebraicBound(problem, witness), true);
  assert.equal(verifySemialgebraicBound(problem, { ...witness, equalityMultipliers: [[]] }), false);
  assert.equal(verifySemialgebraicBound({ ...problem, equalities: [equality] }, witness), false);
});

test('accepts constants and a free SOS when the constraint lists are empty', () => {
  const problem = { variables: 0, objective: polynomial(['5']), inequalities: [], equalities: [] };
  const witness = { kind: 'lower', value: '0', remainder: [polynomial(['2']), polynomial(['1'])],
    inequalityMultipliers: [], equalityMultipliers: [] };
  assert.equal(verifySemialgebraicBound(problem, witness), true);
  assert.equal(verifySemialgebraicBound(problem, { ...witness, value: '5', remainder: [] }), true);
  assert.equal(verifySemialgebraicBound(problem, { ...witness, value: '5' }), false);
});

test('rejects malformed or inexact certificate data', () => {
  assert.throws(() => verifySemialgebraicBound(lowerProblem, { ...lowerWitness, value: '4/2' }),
    { code: 'INVALID_PROOF' });
  assert.throws(() => verifySemialgebraicBound(lowerProblem, { ...lowerWitness, equalityMultipliers: [] }),
    { code: 'INVALID_PROOF' });
  assert.throws(() => verifySemialgebraicBound(lowerProblem, { ...lowerWitness, inequalityMultipliers: Array(2) }),
    { code: 'INVALID_PROOF' });
  assert.throws(() => verifySemialgebraicBound(lowerProblem, { ...lowerWitness, equalityMultipliers: Array(1) }),
    { code: 'INVALID_PROOF' });
  const strict = [{ polynomial: x, relation: 'positive' }, lowerProblem.inequalities[1]];
  assert.throws(() => verifySemialgebraicBound({ ...lowerProblem, inequalities: strict }, lowerWitness),
    { code: 'INVALID_PROOF' });
  const changed = [[]];
  changed.map = read => lowerWitness.equalityMultipliers.map(read);
  assert.equal(verifySemialgebraicBound(lowerProblem, { ...lowerWitness, equalityMultipliers: changed }), false);
});

test('meters combined witnesses and checks degree limits before cancellation', () => {
  assert.throws(() => verifySemialgebraicBound(lowerProblem, lowerWitness, 40), { code: 'RESOURCE_LIMIT' });
  assert.throws(() => verifySemialgebraicBound(lowerProblem, lowerWitness, 1_000_001), { code: 'INVALID_PROOF' });
  const tooManyConstraints = { ...lowerProblem, equalities: Array(15).fill(equality) };
  assert.throws(() => verifySemialgebraicBound(tooManyConstraints, lowerWitness), { code: 'RESOURCE_LIMIT' });
  assert.throws(() => verifySemialgebraicBound(lowerProblem,
    { ...lowerWitness, remainder: [polynomial(['1', 33, 0])] }), { code: 'RESOURCE_LIMIT' });
  const high = { variables: 2, objective: [], inequalities: [], equalities: [polynomial(['1', 64, 0])] };
  assert.throws(() => verifySemialgebraicBound(high,
    { kind: 'lower', value: '0', remainder: [], inequalityMultipliers: [], equalityMultipliers: [x] }),
  { code: 'RESOURCE_LIMIT' });
});
