import assert from 'node:assert/strict';
import test from 'node:test';
import { compareRealRoots, verifyRealRoot } from './algebra.mjs';
import { isolateSymmetricEigenvalues, symmetricCharacteristicPolynomial } from './eigenvalues.mjs';

const root = (coefficients, lower, upper) => ({ coefficients, lower, upper });
const zero = root(['0', '1'], '-1', '1');

test('handles dense rational similarity with repeated irrational eigenvalues', () => {
  // Reflect diag(B,B,3) by Q=I−2uuᵀ/5 with u=(1,1,1,1,1) and B=[[1,1],[1,−1]].
  const matrix = [
    ['13/25', '33/25', '-12/25', '8/25', '-22/25'],
    ['33/25', '3/25', '8/25', '28/25', '-2/25'],
    ['-12/25', '8/25', '13/25', '33/25', '-22/25'],
    ['8/25', '28/25', '33/25', '3/25', '-2/25'],
    ['-22/25', '-2/25', '-22/25', '-2/25', '43/25'],
  ];
  const expected = [
    [root(['-2', '0', '1'], '-2', '-1'), 2],
    [root(['-2', '0', '1'], '1', '2'), 2],
    [root(['-3', '1'], '2', '4'), 1],
  ];
  const coefficients = ['-12', '4', '12', '-4', '-3', '1']; // (z²−2)²(z−3)
  assert.deepEqual(symmetricCharacteristicPolynomial(matrix), coefficients);
  const result = isolateSymmetricEigenvalues(matrix);
  assert.deepEqual(result.coefficients, coefficients);
  assert.equal(result.eigenvalues.length, expected.length);
  for (const [i, { root: isolated, multiplicity }] of result.eigenvalues.entries()) {
    const [reference, count] = expected[i];
    assert.deepEqual(isolated.coefficients, coefficients);
    assert.equal(verifyRealRoot(isolated), true);
    assert.equal(compareRealRoots(isolated, reference), 0);
    assert.equal(multiplicity, count);
  }
});

test('accepts empty order, repeated rational roots, and rank-zero order eight', () => {
  assert.deepEqual(symmetricCharacteristicPolynomial([]), ['1']);
  assert.deepEqual(isolateSymmetricEigenvalues([], 0), { coefficients: ['1'], eigenvalues: [] });
  const diagonal = [['2/3', '0'], ['0', '2/3']];
  const repeated = isolateSymmetricEigenvalues(diagonal, 0);
  assert.deepEqual(repeated.coefficients, ['4/9', '-4/3', '1']);
  assert.equal(repeated.eigenvalues.length, 1);
  assert.equal(repeated.eigenvalues[0].multiplicity, 2);
  assert.equal(compareRealRoots(repeated.eigenvalues[0].root, root(['-2/3', '1'], '0', '1')), 0);

  const rankZero = isolateSymmetricEigenvalues(Array.from({ length: 8 }, () => Array(8).fill('0')), 0);
  assert.deepEqual(rankZero.coefficients, [...Array(8).fill('0'), '1']);
  assert.equal(rankZero.eigenvalues.length, 1);
  assert.equal(rankZero.eigenvalues[0].multiplicity, 8);
  assert.equal(compareRealRoots(rankZero.eigenvalues[0].root, zero), 0);
});

test('checks canonical symmetric inputs and explicit bounded computations', () => {
  const nonsymmetric = [['0', '2'], ['1', '0']];
  nonsymmetric.map = callback => [['0', '1'], ['1', '0']].map(callback);
  assert.throws(() => isolateSymmetricEigenvalues(nonsymmetric), { code: 'INVALID_PROOF' });
  assert.throws(() => symmetricCharacteristicPolynomial([['0', '0']]), { code: 'INVALID_PROOF' });
  assert.throws(() => symmetricCharacteristicPolynomial([['2/2']]), { code: 'INVALID_PROOF' });
  assert.throws(() => symmetricCharacteristicPolynomial(Array.from({ length: 9 }, () => ['0'])),
    { code: 'RESOURCE_LIMIT' });
  assert.throws(() => isolateSymmetricEigenvalues([['0', '1'], ['1', '0']], 0), { code: 'RESOURCE_LIMIT' });
  assert.throws(() => isolateSymmetricEigenvalues([['1']], -1), { code: 'INVALID_PROOF' });
  const large = '9'.repeat(256);
  assert.throws(() => symmetricCharacteristicPolynomial([[large, '0'], ['0', large]]),
    { code: 'RESOURCE_LIMIT' });
});
