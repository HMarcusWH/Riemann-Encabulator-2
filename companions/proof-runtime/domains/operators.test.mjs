import assert from 'node:assert/strict';
import test from 'node:test';
import {
  addOperators, adjointOperator, applyOperator, composeOperators, verifyGramReconstruction,
  verifyOperatorAdjoint, verifyOperatorReconstruction,
} from './operators.mjs';

const operator = (rows, columns, ...terms) => ({
  rows, columns, entries: terms.map(([row, column, coefficient]) => ({ row, column, coefficient })),
});

const a = operator(3, 2, [0, 0, '1/2'], [1, 1, '-2'], [2, 0, '3'], [2, 1, '4']);
const b = operator(2, 3, [0, 0, '2'], [0, 2, '-1'], [1, 0, '1'], [1, 1, '1/2']);
const aTranspose = operator(2, 3, [0, 0, '1/2'], [0, 2, '3'], [1, 1, '-2'], [1, 2, '4']);
const ab = operator(3, 3, [0, 0, '1'], [0, 2, '-1/2'], [1, 0, '-2'], [1, 1, '-1'],
  [2, 0, '10'], [2, 1, '2'], [2, 2, '-3']);

test('applies, adds and composes rational operators in declared coordinates', () => {
  assert.deepEqual(applyOperator(a, ['4', '-1/2']), ['2', '1', '10']);
  const c = operator(3, 2, [0, 0, '-1/2'], [0, 1, '1/7'], [2, 0, '1/3']);
  assert.deepEqual(addOperators(a, c), operator(3, 2, [0, 1, '1/7'], [1, 1, '-2'],
    [2, 0, '10/3'], [2, 1, '4']));
  assert.deepEqual(composeOperators(a, b), ab);
  assert.deepEqual(applyOperator(ab, ['1', '2', '3']), applyOperator(a, applyOperator(b, ['1', '2', '3'])));
});

test('adjoint verifies the complete transposed sparse table', () => {
  assert.deepEqual(adjointOperator(a), aTranspose);
  assert.deepEqual(adjointOperator(aTranspose), a);
  assert.equal(verifyOperatorAdjoint(a, aTranspose), true);
  assert.equal(verifyOperatorAdjoint(a, b), false);
  assert.equal(verifyOperatorAdjoint(a, a), false);
  const missing = { ...aTranspose, entries: aTranspose.entries.slice(1) };
  assert.equal(verifyOperatorAdjoint(a, missing), false);
  const square = operator(2, 2, [0, 1, '2'], [1, 0, '-1']);
  assert.equal(verifyOperatorAdjoint(square, square), false);
});

test('reconstruction binds both ordered factors and the independently supplied target', () => {
  const witness = { left: a, right: b };
  assert.equal(verifyOperatorReconstruction(ab, witness), true);
  const wrong = { ...ab, entries: ab.entries.map((entry, i) => i === 6 ? { ...entry, coefficient: '-2' } : entry) };
  assert.equal(verifyOperatorReconstruction(wrong, witness), false);
  assert.equal(verifyOperatorReconstruction(operator(3, 4), witness), false);
  assert.equal(verifyOperatorReconstruction(ab, { left: a, right: ab }), false);
  assert.equal(verifyOperatorReconstruction(ab, { left: b, right: a }), false);
});

test('Gram reconstruction verifies the adjoint even when a forgery gives the same product', () => {
  const target = operator(2, 2, [0, 0, '37/4'], [0, 1, '12'], [1, 0, '12'], [1, 1, '20']);
  assert.equal(verifyGramReconstruction(target, { factor: a, adjoint: aTranspose }), true);
  assert.equal(verifyGramReconstruction(operator(2, 2, [0, 0, '37/4'], [1, 1, '20']),
    { factor: a, adjoint: aTranspose }), false);
  const factor = operator(2, 1, [0, 0, '2']);
  const adjoint = operator(1, 2, [0, 0, '2']);
  const forgery = operator(1, 2, [0, 0, '2'], [0, 1, '7']);
  const gram = operator(1, 1, [0, 0, '4']);
  assert.equal(verifyOperatorReconstruction(gram, { left: forgery, right: factor }), true);
  assert.equal(verifyGramReconstruction(gram, { factor, adjoint: forgery }), false);
  assert.equal(verifyGramReconstruction(gram, { factor, adjoint }), true);
});

test('empty matrices retain both dimensions through all operations', () => {
  const toEmpty = operator(0, 4);
  const fromEmpty = operator(3, 0);
  assert.deepEqual(applyOperator(toEmpty, ['1', '1', '1', '1']), []);
  assert.deepEqual(applyOperator(fromEmpty, []), ['0', '0', '0']);
  assert.deepEqual(adjointOperator(toEmpty), operator(4, 0));
  assert.deepEqual(composeOperators(fromEmpty, toEmpty), operator(3, 4));
  assert.deepEqual(composeOperators(operator(0, 3), fromEmpty), operator(0, 0));
  assert.deepEqual(addOperators(fromEmpty, fromEmpty), fromEmpty);
  assert.equal(verifyOperatorAdjoint(fromEmpty, operator(0, 3)), true);
  assert.equal(verifyOperatorAdjoint(fromEmpty, operator(0, 4)), false);
  assert.equal(verifyOperatorReconstruction(operator(3, 4), { left: fromEmpty, right: toEmpty }), true);
  assert.equal(verifyGramReconstruction(operator(4, 4), { factor: toEmpty, adjoint: operator(4, 0) }), true);
});

test('rejects invalid shapes and noncanonical tables before using them', () => {
  assert.throws(() => addOperators(operator(0, 3), operator(0, 4)), { code: 'INVALID_PROOF' });
  assert.throws(() => composeOperators(operator(3, 0), operator(1, 4)), { code: 'INVALID_PROOF' });
  assert.throws(() => applyOperator(operator(0, 4), []), { code: 'INVALID_PROOF' });
  assert.throws(() => applyOperator(a, Array(2)), { code: 'INVALID_PROOF' });
  for (const bad of [operator(-1, 0), operator(1.5, 0), operator(-0, 0), operator(0, 1, [0, 0, '1']),
    operator(2, 2, [2, 0, '1']), operator(2, 2, [0, 2, '1']), operator(2, 2, [-0, 0, '1']),
    operator(2, 2, [0, 1, '1'], [0, 0, '1']), operator(2, 2, [0, 0, '1'], [0, 0, '-1']),
    operator(2, 2, [0, 0, '0']), operator(2, 2, [0, 0, '2/2']), { ...a, entries: Array(4) }]) {
    assert.throws(() => adjointOperator(bad), { code: 'INVALID_PROOF' });
  }
  assert.throws(() => verifyOperatorReconstruction(ab, { left: a }), { code: 'INVALID_PROOF' });
  assert.throws(() => verifyGramReconstruction(operator(2, 2), { factor: a, adjoint: aTranspose, other: a }),
    { code: 'INVALID_PROOF' });
});

test('direct API reads indexed wire data even if array methods are overridden', () => {
  const actual = operator(1, 1, [0, 0, '1']);
  const wrong = operator(1, 1, [0, 0, '2']);
  wrong.entries[Symbol.iterator] = () => actual.entries.values();
  assert.equal(verifyOperatorAdjoint(actual, wrong), false);
  const x = ['2'];
  x.map = () => [[1n, 1n]];
  assert.deepEqual(applyOperator(actual, x), ['2']);
});

test('resource limits are enforced on shape, entry count, work and output arithmetic', () => {
  assert.throws(() => adjointOperator(operator(25, 0)), { code: 'RESOURCE_LIMIT' });
  assert.throws(() => adjointOperator({ rows: 24, columns: 24, entries: Array(577) }),
    { code: 'RESOURCE_LIMIT' });
  assert.throws(() => composeOperators(a, b, 12), { code: 'RESOURCE_LIMIT' });
  assert.throws(() => verifyOperatorReconstruction(ab, { left: a, right: b }, 12),
    { code: 'RESOURCE_LIMIT' });
  assert.throws(() => applyOperator(a, ['1', '1'], 100_001), { code: 'INVALID_PROOF' });
  const large = '9'.repeat(256);
  const row = operator(1, 2, [0, 0, large], [0, 1, large]);
  const column = operator(2, 1, [0, 0, large], [1, 0, '-' + large]);
  assert.throws(() => applyOperator(row, [large, '0']), { code: 'RESOURCE_LIMIT' });
  assert.deepEqual(composeOperators(row, column), operator(1, 1));
  assert.equal(verifyOperatorReconstruction(operator(1, 1), { left: row, right: column }), true);
});
