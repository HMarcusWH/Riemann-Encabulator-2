import assert from 'node:assert/strict';
import test from 'node:test';
import { weightedGram, checkAdaptiveMinimum, planAdaptiveMinimum } from './covariance.mjs';

const gram = weightedGram([['2', '1'], ['0', '1']], ['1', '1']);
const problem = { gram, entryError: '1/8', tail: { kind: 'scalar', value: '1/2' } };

test('adaptive envelope charges all mixed terms and both error sources', () => {
  assert.deepEqual(gram, [['4', '2'], ['2', '2']]);
  const proof = planAdaptiveMinimum(problem);
  const answer = checkAdaptiveMinimum(problem, proof);
  assert.deepEqual(answer.point, ['3/14', '11/14']);
  assert.equal(answer.conditionalTotal, '145/56');
  assert.throws(() => checkAdaptiveMinimum({ ...problem, gram: [['4', '0'], ['0', '2']] }, proof));
  assert.throws(() => checkAdaptiveMinimum({ ...problem, tail: { kind: 'covariance',
    matrix: [['1/2', '0'], ['0', '1/2']], entryError: '0' } }, proof), /kind/);
  proof.proof.statement.point[0] = '0';
  assert.throws(() => checkAdaptiveMinimum(problem, proof), /sum/);
});

test('reject an indefinite mixed term, including through a zero pivot', () => {
  for (const x of ['0', '1']) {
    const tail = { kind: 'covariance', matrix: [[x, '2'], ['2', '1']], entryError: '0' };
    assert.throws(() => planAdaptiveMinimum({ ...problem, tail }), /pivot/);
  }
  assert.throws(() => planAdaptiveMinimum({ ...problem, entryError: '-1' }), /allowance/);
});
