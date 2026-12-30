import assert from 'node:assert/strict';
import { test } from 'node:test';
import { ProofError } from '@riemann-encabulator/proof-runtime';
import {
  ONE, ZERO, dot, explicitGram, matrixVector, quadratic, restriction, signedGram, vectorAdd,
} from '@riemann-encabulator/proof-runtime/exact';

const invalid = error => error instanceof ProofError && error.code === 'INVALID_PROOF';
for (const [name, op] of Object.entries({ dot, vectorAdd, signedGram, explicitGram })) {
  for (const [left, right] of [[[ONE], [ONE, ONE]], [[ONE, ONE], [ONE]]]) {
    test(name + ' rejects lengths ' + left.length + ' and ' + right.length, () => {
      assert.throws(() => op(left, right, ONE), invalid);
    });
  }
}

test('matrixVector rejects short and long rows wherever they occur', () => {
  for (const rows of [[[ONE], [ONE, ONE]], [[ONE, ONE], [ONE]]]) {
    for (const vector of [[ONE], [ONE, ONE]]) {
      assert.throws(() => matrixVector(rows, vector), invalid);
    }
  }
});

test('missing entries cannot be skipped by map or reduce', () => {
  assert.throws(() => dot(Array(1), [ONE]), invalid);
  assert.throws(() => vectorAdd([ONE], Array(1)), invalid);
  assert.throws(() => matrixVector(Array(1), [ONE]), invalid);
  assert.throws(() => matrixVector([Array(1)], [ONE]), invalid);
});

test('quadratic forms and restrictions require square matrices', () => {
  assert.throws(() => quadratic([[ONE], [ONE]], [ONE]), invalid);
  assert.throws(() => restriction([[ONE], [ONE]], [[ONE]]), invalid);
  assert.throws(() => restriction([[ONE], [ONE, ONE]], []), invalid);
});

test('rectangular products and zero-dimensional operations stay exact', () => {
  assert.deepEqual(matrixVector([[ONE, ONE, ZERO], [ZERO, ONE, ZERO]], [ONE, ONE, ZERO]), [[2n, 1n], ONE]);
  assert.deepEqual(matrixVector([[ONE], [ZERO]], [ONE]), [ONE, ZERO]);
  assert.deepEqual(matrixVector([], [ONE]), []);
  assert.deepEqual(matrixVector([[], []], []), [ZERO, ZERO]);
  assert.deepEqual(restriction([[ONE]], []), []);
  assert.deepEqual(restriction([], [[]]), [[ZERO]]);
  assert.deepEqual(quadratic([], []), ZERO);
  assert.deepEqual(dot([], []), ZERO);
  assert.deepEqual(vectorAdd([], []), []);
});
