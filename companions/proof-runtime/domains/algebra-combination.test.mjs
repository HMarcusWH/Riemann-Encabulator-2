import assert from 'node:assert/strict';
import test from 'node:test';
import {
  addRealRoots, compareRealRoots, multiplyRealRoots, verifyRealRoot,
} from './algebra.mjs';

const root = (coefficients, lower, upper) => ({ coefficients, lower, upper });
const zero = root(['0', '1'], '-1', '1');
const half = root(['-1/2', '1'], '0', '1');
const sqrt2 = root(['-2', '0', '1'], '1', '2');
const negativeSqrt2 = root(sqrt2.coefficients, '-2', '-1');
const sqrt3 = root(['-3', '0', '1'], '1', '2');

function assertRoot(actual, expected) {
  assert.equal(verifyRealRoot(actual), true);
  assert.equal(compareRealRoots(actual, expected), 0);
}

test('sum and product agree with independent quadratic radical identities', () => {
  const radicalSum = root(['1', '0', '-10', '0', '1'], '3', '4');
  const radicalDifference = root(radicalSum.coefficients, '0', '1/2');
  const radicalProduct = root(['-6', '0', '1'], '2', '3');
  assertRoot(addRealRoots(sqrt2, sqrt3), radicalSum);
  assertRoot(addRealRoots(sqrt3, negativeSqrt2), radicalDifference);
  assertRoot(multiplyRealRoots(sqrt2, sqrt3), radicalProduct);
  assertRoot(multiplyRealRoots(sqrt3, negativeSqrt2), root(radicalProduct.coefficients, '-3', '-2'));
});

test('selects the branch from broad or overlapping valid input brackets', () => {
  const a = root(sqrt2.coefficients, '0', '100');
  const b = root(sqrt3.coefficients, '1/10', '32');
  assertRoot(addRealRoots(a, b), root(['1', '0', '-10', '0', '1'], '3', '4'));
  assertRoot(multiplyRealRoots(a, b), root(['-6', '0', '1'], '2', '3'));
  assertRoot(addRealRoots(b, a), root(['1', '0', '-10', '0', '1'], '3', '4'));
});

test('same, opposite and exactly zero inputs handle repeated elimination roots', () => {
  const two = root(['-2', '1'], '1', '3');
  const minusTwo = root(['2', '1'], '-3', '-1');
  assertRoot(addRealRoots(sqrt2, sqrt2), root(['-8', '0', '1'], '2', '3'));
  assertRoot(addRealRoots(sqrt2, negativeSqrt2), zero);
  assertRoot(multiplyRealRoots(sqrt2, sqrt2), two);
  assertRoot(multiplyRealRoots(sqrt2, negativeSqrt2), minusTwo);
  assertRoot(addRealRoots(zero, sqrt2), sqrt2);
  assertRoot(multiplyRealRoots(sqrt2, zero), zero);
  assertRoot(multiplyRealRoots(zero, zero), zero);
});

test('eliminates repeated factors and handles a zero conjugate with nonzero target', () => {
  const repeated = root(['4', '0', '-4', '0', '1'], '1', '2');
  const zeroConjugate = root(['0', '-2', '0', '1'], '1', '2');
  const actualZero = root(zeroConjugate.coefficients, '-1', '1');
  const shifted = root(['-7/4', '-1', '1'], '1', '2');
  const scaled = root(['-1/2', '0', '1'], '0', '1');
  assertRoot(addRealRoots(repeated, half), shifted);
  assertRoot(multiplyRealRoots(repeated, half), scaled);
  assertRoot(multiplyRealRoots(zeroConjugate, sqrt3), root(['-6', '0', '1'], '2', '3'));
  assertRoot(multiplyRealRoots(actualZero, sqrt3), zero);
});

test('handles odd degrees and the maximum admitted elimination order', () => {
  const cubeRoot2 = root(['-2', '0', '0', '1'], '1', '2');
  const shifted = root(['-3', '3', '-3', '1'], '2', '3');
  assertRoot(addRealRoots(cubeRoot2, root(['-1', '1'], '0', '2')), shifted);
  assertRoot(multiplyRealRoots(cubeRoot2, half), root(['-1/4', '0', '0', '1'], '0', '1'));

  const fourthRoot2 = root(['-2', '0', '0', '0', '1'], '1', '2');
  const sixthRoot3 = root(['-3', '0', '0', '0', '0', '0', '1'], '1', '2');
  const twelfthRoot72 = root(['-72', ...Array(11).fill('0'), '1'], '1', '2');
  assertRoot(multiplyRealRoots(fourthRoot2, sixthRoot3), twelfthRoot72);
});

test('invalid roots and exhausted degree or work have typed outcomes', () => {
  const fifthRoot2 = root(['-2', '0', '0', '0', '0', '1'], '1', '2');
  assert.throws(() => addRealRoots(fifthRoot2, fifthRoot2), { code: 'RESOURCE_LIMIT' });
  assert.throws(() => multiplyRealRoots(fifthRoot2, fifthRoot2), { code: 'RESOURCE_LIMIT' });
  assert.throws(() => addRealRoots(sqrt2, sqrt3, 0), { code: 'RESOURCE_LIMIT' });
  assert.throws(() => multiplyRealRoots(sqrt2, sqrt3, 400), { code: 'RESOURCE_LIMIT' });
  assert.throws(() => addRealRoots(sqrt2, sqrt3, 1_000_001), { code: 'INVALID_PROOF' });
  assert.throws(() => multiplyRealRoots(root(sqrt2.coefficients, '-2', '2'), sqrt3),
    { code: 'INVALID_PROOF' });
  assert.throws(() => addRealRoots(root(['-1', '1'], '1', '2'), half), { code: 'INVALID_PROOF' });
});

test('root validation replays the caller-owned indexed coefficients', () => {
  const coefficients = ['2', '0', '1'];
  coefficients.map = callback => sqrt2.coefficients.map(callback);
  assert.throws(() => addRealRoots(root(coefficients, '1', '2'), half), { code: 'INVALID_PROOF' });
  assert.throws(() => multiplyRealRoots(root(['-8/4', '0', '1'], '1', '2'), half),
    { code: 'INVALID_PROOF' });
});
