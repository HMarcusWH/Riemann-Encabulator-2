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
  const impossible = { ...problem, constraints: [['0', '0']] };
  const separated = planLinearProgram(impossible);
  assert.equal(separated.witness.kind, 'infeasible');
  assert(verifyLinearProgram(impossible, separated.witness));
});

test('phase I separates a cone obstruction requiring both original equations', () => {
  const problem = { objective: ['0', '0'], constraints: [['1', '1'], ['1', '2']], rhs: ['1', '3'] };
  const result = planLinearProgram(problem);
  assert.equal(result.status, 'verified');
  assert.equal(result.witness.kind, 'infeasible');
  assert(result.witness.dual.every(y => y !== '0'));
  assert(verifyLinearProgram(problem, result.witness));
  assert.deepEqual(planLinearProgram(problem, { systems: 1 }), { status: 'unproved', reason: 'solve-budget' });
});

test('dependent rows preserve the original optimality and ray certificates', () => {
  const problem = { objective: ['2', '1'], constraints: [['0', '0'], ['1', '1'], ['-2', '-2']], rhs: ['0', '3', '-6'] };
  const optimal = planLinearProgram(problem);
  assert.equal(optimal.witness.kind, 'optimal');
  assert.deepEqual(optimal.witness.primal, ['0', '3']);
  assert.equal(optimal.witness.dual.length, 3);
  assert(verifyLinearProgram(problem, optimal.witness));
  const free = { ...problem, objective: ['1', '-2'], constraints: [['1', '-1'], ['2', '-2']], rhs: ['1', '2'] };
  const unbounded = planLinearProgram(free);
  assert.equal(unbounded.witness.kind, 'unbounded');
  assert(verifyLinearProgram(free, unbounded.witness));
});

test('all one-variable pairs of small equalities agree with direct classification', () => {
  const small = [-1, 0, 1];
  for (const a of small) for (const b of small) for (const d of small) for (const e of small) {
    for (const c of small) {
      const equations = [[a, b], [d, e]];
      const fixed = equations.find(([coefficient]) => coefficient !== 0);
      const x = fixed ? fixed[1] / fixed[0] : 0;
      const feasible = x >= 0 && equations.every(([coefficient, rhs]) => coefficient * x === rhs);
      const expected = !feasible ? 'infeasible' : !fixed && c < 0 ? 'unbounded' : 'optimal';
      const problem = { objective: [String(c)], constraints: [[String(a)], [String(d)]], rhs: [String(b), String(e)] };
      const result = planLinearProgram(problem);
      assert.equal(result.witness?.kind, expected, JSON.stringify(problem));
      assert(verifyLinearProgram(problem, result.witness));
    }
  }
});

test('zero columns do not consume the basis solve budget', () => {
  const size = 8;
  const constraints = Array.from({ length: size }, (_, i) =>
    Array.from({ length: 2 * size }, (_, j) => i + size === j ? '1' : '0'));
  const problem = { constraints, rhs: Array(size).fill('1'), objective: Array(2 * size).fill('0') };
  const result = planLinearProgram(problem, { systems: 2 });
  assert.equal(result.status, 'verified');
  assert(verifyLinearProgram(problem, result.witness));
});

test('nonzero dependent column prefixes do not consume exact solve slots', () => {
  const size = 8, width = 24;
  const constraints = Array.from({ length: size }, (_, i) =>
    Array.from({ length: width }, (_, j) => (j <= width - size ? i === 0 : i === j - width + size) ? '1' : '0'));
  const problem = { constraints, rhs: Array(size).fill('1'), objective: Array(width).fill('0') };
  const result = planLinearProgram(problem, { systems: 2 });
  assert.equal(result.status, 'verified');
  assert(verifyLinearProgram(problem, result.witness));
});
