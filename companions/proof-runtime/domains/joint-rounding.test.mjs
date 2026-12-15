import assert from 'node:assert/strict';
import test from 'node:test';
import { verifyCommonLaw, verifySharedPair, evaluateTwoChains, planJointRounding, verifyJointRounding }
  from './joint-rounding.mjs';

test('a shared law passes while neither individual atom does', () => {
  const tests = { scores: [['2', '0'], ['0', '2']], minima: ['1', '1'] };
  assert.equal(verifyCommonLaw(tests, ['1/2', '1/2']), true);
  assert.equal(verifyCommonLaw(tests, ['0', '1']), false);
  assert.equal(verifyCommonLaw(tests, ['1', '0']), false);
  assert.throws(() => verifyCommonLaw(tests, [['0', '1'], ['1', '0']]));
  assert.equal(verifySharedPair([[[1, 2]], [[2, 1]]], [1, 2]), false);
  assert.equal(verifySharedPair([[[2, 1], [1, 2]], [[1, 2]]], [1, 2]), true);
  assert.deepEqual(evaluateTwoChains(['1/3', '2/3'], ['-1', '2'], ['0', '0']),
    { meet: '-1/3', join: '4/3', squaredDistance: '3' });
});

const base = { tests: [{ id: 'scale1', bias: '0' }, { id: 'scale2', bias: '0' }], theta: '1/2', logCap: '1' };
const cell = { probabilities: ['1/2', '1/2', '0'], rows: [[0, ['1', '0', '1']], [1, ['0', '1', '1']]] };

test('one choice per cell for every test, with bias and support checks', () => {
  const problem = { ...base, kind: 'independent', cells: [cell, cell] };
  const proposal = planJointRounding(problem);
  assert.deepEqual(proposal.assignment, [0, 1]);
  assert.equal(verifyJointRounding(problem, proposal).accepted, true);
  const control = a => verifyJointRounding(problem, { ...proposal, assignment: a });
  assert.equal(control([0, 0]).accepted, false);
  assert.throws(() => control([2, 1]), /support/);
  assert.throws(() => control([[0, 0], [1, 1]]), /support/);
  assert.throws(() => verifyJointRounding({ ...problem, theta: '1/4' }, proposal), /pricing/);
  assert.throws(() => verifyJointRounding(problem, proposal, { maxIncidences: 3 }), /budget/);
  const biased = structuredClone(problem);
  biased.tests[0].bias = '4';
  assert.deepEqual(verifyJointRounding(biased, proposal).violated, ['scale1']);
});

test('conditional prices depend on the complete law, including unchosen branches', () => {
  const root = { probabilities: ['1/2', '1/2'], children: [{ scores: ['1', '0'] }, { scores: ['0', '1'] }] };
  const problem = { ...base, kind: 'conditional', root };
  const witness = planJointRounding(problem);
  const report = verifyJointRounding(problem, witness);
  assert.ok(report.accepted);
  assert.equal(report.margins[0].charge, '1/16');
  root.children[1].scores[0] = '10';
  assert.throws(() => verifyJointRounding(problem, witness), /jump/);
  root.children.pop();
  assert.throws(() => verifyJointRounding(problem, witness), /children/);
});
