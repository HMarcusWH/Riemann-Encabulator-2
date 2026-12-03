import test from 'node:test';
import assert from 'node:assert/strict';
import { verifyPolynomialFactorization } from './algebra.mjs';
import { factorPolynomial, solveTriangularRational, verifyTriangularRationalPoint } from './factor.mjs';

test('Kronecker factors rational and repeated factors without a rational root', () => {
  const result = factorPolynomial(['1/2', '0', '1', '0', '1/2']);
  assert.deepEqual(result, { unit: '1/2', factors: [['1', '0', '1'], ['1', '0', '1']] });
  assert(verifyPolynomialFactorization(['1/2', '0', '1', '0', '1/2'], [[result.unit], ...result.factors]));
  assert.deepEqual(factorPolynomial(['1', '0', '1']), { unit: '1', factors: [['1', '0', '1']] });
  assert.deepEqual(factorPolynomial(['-1', '-1', '0', '1']), { unit: '1', factors: [['-1', '-1', '0', '1']] });
  assert.deepEqual(factorPolynomial(['2/3']), { unit: '2/3', factors: [] });
});

test('factorization handles nonmonic rational factors and integer-root shortcut', () => {
  const polynomial = ['0', '2', '7', '6'];
  const { unit, factors } = factorPolynomial(polynomial);
  assert.deepEqual({ unit, factors }, { unit: '6', factors: [['0', '1'], ['1/2', '1'], ['2/3', '1']] });
  assert(verifyPolynomialFactorization(polynomial, [[unit], ...factors]));
  assert.throws(() => factorPolynomial(['0']), /zero polynomial/);
  assert.throws(() => factorPolynomial(['1', '0', '1'], 2), { code: 'RESOURCE_LIMIT' });
});

test('solve finite triangular rational fibers, deduplicating repeated roots', () => {
  const system = { variables: 2, equations: [
    [{ coefficient: '-1', exponents: [0, 0] }, { coefficient: '1', exponents: [2, 0] }],
    [{ coefficient: '1', exponents: [2, 0] }, { coefficient: '-2', exponents: [1, 1] }, { coefficient: '1', exponents: [0, 2] }],
  ] };
  const points = solveTriangularRational(system);
  assert.deepEqual(points, [['-1', '-1'], ['1', '1']]);
  assert(points.every(point => verifyTriangularRationalPoint(system, point)));
  assert(!verifyTriangularRationalPoint(system, ['1', '-1']));
  const zeroFiber = { ...system, equations: [system.equations[0], []] };
  assert.throws(() => solveTriangularRational(zeroFiber), { code: 'UNSUPPORTED' });
  assert.deepEqual(solveTriangularRational({
    variables: 1, equations: [[{ coefficient: '2', exponents: [0] }, { coefficient: '1', exponents: [2] }]],
  }), []);
  assert.throws(() => solveTriangularRational({ ...system, equations: [system.equations[1], []] }), /later variable/);
});

test('reject sparse JS arrays and missing polynomial terms in public calls', () => {
  const valid = { variables: 1, equations: [[{ coefficient: '1', exponents: [1] }]] };
  assert.throws(() => factorPolynomial(Array(1)), { code: 'INVALID_PROOF' });
  assert.throws(() => solveTriangularRational({ ...valid, equations: Array(1) }), { code: 'INVALID_PROOF' });
  assert.throws(() => solveTriangularRational({ ...valid, equations: [Array(1)] }), { code: 'INVALID_PROOF' });
  assert.throws(() => solveTriangularRational({
    ...valid, equations: [[{ coefficient: '1', exponents: Array(1) }]],
  }), { code: 'INVALID_PROOF' });
  assert.throws(() => verifyTriangularRationalPoint(valid, Array(1)), { code: 'INVALID_PROOF' });
});

test('factor output stays within the rational replay limit', () => {
  const n = '9'.repeat(256);
  assert.throws(() => factorPolynomial([n, '1/' + n]), { code: 'RESOURCE_LIMIT' });
});
