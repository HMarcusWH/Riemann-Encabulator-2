import test from 'node:test';
import assert from 'node:assert/strict';
import { planLinearProgram } from './linear-program.mjs';
import { verifyLinearProgram } from './certificates.mjs';

test('construct a replayable rational LP optimum', () => {
  const problem = { objective: ['2', '1'], constraints: [['1', '1']], rhs: ['1/3'] };
  const result = planLinearProgram(problem);
  assert.deepEqual(result, { status: 'verified', witness: { kind: 'optimal', primal: ['0', '1/3'], dual: ['1'] } });
  assert(verifyLinearProgram(problem, result.witness));
});

test('return an improving ray, or an explicit inconclusive search result', () => {
  const problem = { objective: ['1', '-2'], constraints: [['1', '-1']], rhs: ['2'] };
  const result = planLinearProgram(problem);
  assert.equal(result.status, 'verified');
  assert.equal(result.witness.kind, 'unbounded');
  assert.deepEqual(result.witness.ray, ['1', '1']);
  assert.deepEqual(planLinearProgram(problem, { systems: 1 }), { status: 'unproved', reason: 'solve-budget' });
  assert.equal(planLinearProgram({ ...problem, constraints: [['0', '0']] }).status, 'unproved');
});
