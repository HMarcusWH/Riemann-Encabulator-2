import test from 'node:test';
import assert from 'node:assert/strict';
import {
  compareRealRoots, equalOnCommonDomain, isolateRealRoots, simplifyRationalFunction,
  verifyPolynomialFactorization, verifyRealRoot, signAtRealRoot, transformRealRoot,
} from './algebra.mjs';
import { verifyConvexQuadraticMinimum, verifyLinearProgram, verifyMaximumFlow, verifyPolynomialBound, verifySumOfSquares } from './certificates.mjs';

test('isolate rational, repeated, and irrational roots without floating point', () => {
  const roots = isolateRealRoots(['0', '-1', '0', '1']);
  assert.equal(roots.length, 3);
  assert(roots.every(verifyRealRoot));
  assert.equal(compareRealRoots(roots[0], roots[1]), -1);
  assert.equal(isolateRealRoots(['1', '-2', '1']).length, 1);
  assert.equal(isolateRealRoots(['1', '0', '1']).length, 0);
  assert.equal(isolateRealRoots(['-1', '-1', '0', '1']).length, 1);
  assert.throws(() => verifyRealRoot({ ...roots[0], lower: '-1' }));
  assert.throws(() => isolateRealRoots(['0', '-1', '0', '1'], 0), { code: 'RESOURCE_LIMIT' });
});

test('compare root identity using gcd and order overlapping distinct roots', () => {
  const positiveRoot = roots => roots.at(-1);
  const sqrt2 = positiveRoot(isolateRealRoots(['-2', '0', '1']));
  const same = positiveRoot(isolateRealRoots(['0', '-2', '0', '1']));
  const sqrt3 = positiveRoot(isolateRealRoots(['-3', '0', '1']));
  assert.equal(compareRealRoots(sqrt2, same), 0);
  assert.equal(compareRealRoots(sqrt2, sqrt3), -1);
  assert.equal(compareRealRoots(sqrt3, sqrt2), 1);
});

test('symbolic cancellation preserves domain and factor products are exact', () => {
  const numerator = ['-1', '0', '1'];
  const denominator = ['-1', '1'];
  assert.deepEqual(simplifyRationalFunction(numerator, denominator), {
    numerator: ['1', '1'], denominator: ['1'], nonzero: denominator,
  });
  assert(equalOnCommonDomain(numerator, denominator, ['1', '1'], ['1']));
  assert(!equalOnCommonDomain(numerator, denominator, ['2', '1'], ['1']));
  assert(verifyPolynomialFactorization(numerator, [['-1', '1'], ['1', '1']]));
  assert(!verifyPolynomialFactorization(numerator, [['-1', '1'], ['-1', '1']]));
});

test('LP optimality, infeasibility and unboundedness have distinct witnesses', () => {
  const problem = { objective: ['1', '2'], constraints: [['1', '1']], rhs: ['1'] };
  assert(verifyLinearProgram(problem, { kind: 'optimal', primal: ['1', '0'], dual: ['1'] }));
  assert(!verifyLinearProgram(problem, { kind: 'optimal', primal: ['0', '1'], dual: ['2'] }));
  assert(verifyLinearProgram({ ...problem, rhs: ['-1'] }, { kind: 'infeasible', dual: ['1'] }));
  assert(verifyLinearProgram({ objective: ['-1'], constraints: [], rhs: [] },
    { kind: 'unbounded', primal: ['0'], ray: ['1'] }));
  assert(!verifyLinearProgram(problem, { kind: 'unbounded', primal: ['1', '0'], ray: ['0', '1'] }));
});

test('check each coefficient in a sum-of-squares witness', () => {
  assert(verifySumOfSquares(['2', '-2', '1'], [['-1', '1'], ['1']]));
  assert(!verifySumOfSquares(['2', '-1', '1'], [['-1', '1'], ['1']]));
  assert(!verifySumOfSquares(['1'], [['0', '1']]));
});

test('maximum flow requires conservation and equality with a cut', () => {
  const network = { vertices: 3, source: 0, sink: 2, edges: [
    { from: 0, to: 1, capacity: '2' }, { from: 1, to: 2, capacity: '1' },
    { from: 0, to: 2, capacity: '3/2' },
  ] };
  assert(verifyMaximumFlow(network, { flows: ['1', '1', '3/2'], cut: [true, true, false] }));
  assert(!verifyMaximumFlow(network, { flows: ['2', '1', '3/2'], cut: [true, true, false] }));
  assert(!verifyMaximumFlow(network, { flows: ['1', '1', '3/2'], cut: [true, false, false] }));
});

test('constrained polynomial bounds use exact nonnegative multiplier identities', () => {
  const f = ['0', '0', '1'];
  const interval = [['1', '0', '-1']];
  assert(verifyPolynomialBound(f, interval, { kind: 'upper', value: '1', multipliers: [[['1']]], remainder: [] }));
  assert(verifyPolynomialBound(f, interval, { kind: 'lower', value: '0', multipliers: [[]], remainder: [['0', '1']] }));
  assert(!verifyPolynomialBound(f, interval, { kind: 'upper', value: '1/2', multipliers: [[['1']]], remainder: [] }));
});

test('reject missing rational entries and non-replayable symbolic output', () => {
  assert.throws(() => verifyPolynomialFactorization(['1'], Array(1)), /position 0/);
  assert.throws(() => isolateRealRoots(Array(2)), /position 0/);
  const large = '9'.repeat(256);
  assert.throws(() => simplifyRationalFunction([large], [`1/${large}`]), { code: 'RESOURCE_LIMIT' });
  assert(equalOnCommonDomain([large], [`1/${large}`], [large], [`1/${large}`]));
});

test('evaluate signs at algebraic roots and compose exact rational affine changes', () => {
  const root = isolateRealRoots(['-2', '0', '1']).at(-1);
  assert.equal(signAtRealRoot(root, ['-2', '0', '1']), 0);
  assert.equal(signAtRealRoot(root, ['-1', '1']), 1);
  assert.equal(signAtRealRoot(root, ['-2', '1']), -1);
  const transformed = transformRealRoot(root, '-2', '1');
  assert.deepEqual(transformed.coefficients, ['-7', '-2', '1']);
  assert.equal(compareRealRoots(transformed, isolateRealRoots(['-7', '-2', '1'])[0]), 0);
});

test('convex quadratic certificate accepts active and inactive inequalities with a semidefinite Hessian', () => {
  const problem = { hessian: [['2', '0'], ['0', '0']], linear: ['0', '0'], equalities: [['0', '1']],
    equalityBounds: ['1'], inequalities: [['-1', '0'], ['1', '0']], inequalityBounds: ['-2', '3'] };
  const witness = { point: ['2', '1'], equalityMultipliers: ['0'], inequalityMultipliers: ['4', '0'],
    factor: { lower: [['1', '0'], ['0', '1']], diagonal: ['2', '0'] } };
  assert(verifyConvexQuadraticMinimum(problem, witness));
  assert(!verifyConvexQuadraticMinimum(problem, { ...witness, inequalityMultipliers: ['5', '1'] }));
  assert(!verifyConvexQuadraticMinimum(problem, { ...witness, point: ['1', '1'] }));
  assert.throws(() => verifyConvexQuadraticMinimum({ ...problem, hessian: [['-2', '0'], ['0', '0']] }, witness), /reconstruct/);
});
