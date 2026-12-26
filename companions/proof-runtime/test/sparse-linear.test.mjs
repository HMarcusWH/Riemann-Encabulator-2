import assert from 'node:assert/strict';
import { test } from 'node:test';
import { sparsePolicy, verifySparse } from '../sparse-linear.mjs';
import { encodeProof, verifyLinearProof, linearPolicy } from '../verify.mjs';

test('sparse replay binds its separate target and checks empty rows and witnesses', () => {
  const statement = {
    type: 'linearSystemInconsistent',
    system: {
      variables: 1, matrix: { rows: 3, columns: 1, entries: [[0, 0, '1'], [1, 0, '1']] },
      rhs: ['1', '2', '0'],
    },
  };
  const doc = { format: 'encabulator/sparse-linear-proof-v1', statement, witness: { left: ['1', '-1', '0'] } };
  const goal = encodeProof({ format: 'encabulator/sparse-linear-goal-v1', statement });
  const check = () => verifySparse(encodeProof(doc), goal, sparsePolicy());
  assert.equal(check().work, 24);
  assert.throws(() => verifyLinearProof(doc, statement, linearPolicy()));
  assert.throws(() => verifySparse(encodeProof(doc), goal, encodeProof(linearPolicy())));
  doc.witness.left[1] = '1';
  assert.throws(check);
  doc.witness.left[1] = '-1';
  statement.system.matrix.entries.push([1, 0, '-1']);
  assert.throws(check);
});
