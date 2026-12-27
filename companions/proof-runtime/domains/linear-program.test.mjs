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

test('one basis and its transpose separate contradictory dependent rows', () => {
  // x_i + x_{i+n} = 1 for every i, so the last equation must sum to n.
  for (let n = 1; n <= 12; n++) for (const total of [n - 1, n + 1]) {
    const constraints = Array.from({ length: n }, (_, i) =>
      Array.from({ length: 2 * n }, (_, j) => i === j % n ? '1' : '0'));
    constraints.push(Array(2 * n).fill('1'));
    const problem = { constraints, rhs: [...Array(n).fill('1'), String(total)], objective: Array(2 * n).fill('1') };
    for (const reduceColumns of [true, false]) {
      assert.deepEqual(planLinearProgram(problem, { systems: 1, reduceColumns }),
        { status: 'unproved', reason: 'solve-budget' });
      const { witness } = planLinearProgram(problem, { systems: 2, reduceColumns });
      assert.equal(witness.kind, 'infeasible');
      assert(verifyLinearProgram(problem, witness));
      assert(!verifyLinearProgram({ ...problem, rhs: [...Array(n).fill('1'), String(n)] }, witness));
    }
  }
});

test('a signed first basis still detects inconsistency without spending a third solve', () => {
  const problem = { constraints: [['1', '-1'], ['2', '-2']], rhs: ['-1', '-1'], objective: ['1', '1'] };
  const { witness } = planLinearProgram(problem, { systems: 2 });
  assert.equal(witness.kind, 'infeasible');
  assert(verifyLinearProgram(problem, witness));
  const consistent = { ...problem, rhs: ['-1', '-2'] };
  assert(!verifyLinearProgram(consistent, witness));
  const result = planLinearProgram(consistent, { systems: 3 });
  assert.equal(result.witness.kind, 'optimal');
  assert(verifyLinearProgram(consistent, result.witness));
});

test('an oversized row relation yields to phase I under the same solve cap', () => {
  const n = '9'.repeat(256);
  const problem = { objective: ['1'], constraints: [[`1/${n}`], [n]], rhs: [`1/${n}`, '-1'] };
  // Normalizing the second multiplier to one would require n² in the first.
  assert.throws(() => planLinearProgram(problem, { systems: 2 }), { code: 'RESOURCE_LIMIT' });
  const { witness } = planLinearProgram(problem, { systems: 3 });
  assert.deepEqual(witness, { kind: 'infeasible', dual: ['-1', '1'] });
  assert(verifyLinearProgram(problem, witness));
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

test('positive parallel columns use exact unit costs and the original witness order', () => {
  const cases = [
    // The lower raw cost 2 would yield total cost 4 instead of 3.
    { objective: ['2', '3'], constraints: [['1', '2']], rhs: ['2'], primal: ['0', '1'] },
    { objective: ['-2', '-3'], constraints: [['-2', '-1']], rhs: ['-2'], primal: ['0', '2'] },
    { objective: ['5/2', '1/3'], constraints: [['0', '0'], ['-2/3', '-1/3'], ['2/5', '1/5']],
      rhs: ['0', '-1', '3/5'], primal: ['0', '3'] },
  ];
  for (const { primal, ...problem } of cases) {
    const original = structuredClone(problem);
    const result = planLinearProgram(problem, { systems: 2 });
    assert.equal(result.witness.kind, 'optimal');
    assert.deepEqual(result.witness.primal, primal);
    assert(verifyLinearProgram(problem, result.witness));
    assert.deepEqual(planLinearProgram(problem, { systems: 2, reduceColumns: false }),
      { status: 'unproved', reason: 'solve-budget' });
    assert.deepEqual(problem, original);
  }
  const tied = { objective: ['1', '2'], constraints: [['1', '2']], rhs: ['2'] };
  assert.deepEqual(planLinearProgram(tied).witness.primal, ['2', '0']);
  const face = { objective: ['4', '1', '1', '4'], constraints: [['1', '1', '0', '2'], ['1', '0', '1', '2']], rhs: ['2', '2'] };
  assert.deepEqual(planLinearProgram(face).witness.primal, ['0', '2', '2', '0']);
});

test('lifting keeps opposite directions and checks feasibility even for a negative-cost zero column', () => {
  const opposite = { objective: ['0', '-2', '-1'], constraints: [['1', '2', '-1']], rhs: ['2'] };
  const ray = planLinearProgram(opposite, { systems: 3 }).witness;
  assert.deepEqual(ray, { kind: 'unbounded', primal: ['0', '1', '0'], ray: ['0', '1/2', '1'] });
  assert(verifyLinearProgram(opposite, ray));
  assert.equal(verifyLinearProgram(opposite, { ...ray, ray: ['0', '1', '1'] }), false);
  const withZero = { objective: ['2', '1', '0', '-1'], constraints: [['1', '2', '0', '0']], rhs: ['2'] };
  assert.deepEqual(planLinearProgram(withZero).witness.ray, ['0', '0', '0', '1']);
  const infeasible = { ...withZero, rhs: ['-1'] };
  const separation = planLinearProgram(infeasible, { systems: 2 }).witness;
  assert.equal(separation.kind, 'infeasible');
  assert(verifyLinearProgram(infeasible, separation));
  assert.equal(verifyLinearProgram(infeasible, { ...separation, dual: ['0'] }), false);
  const empty = { constraints: [], rhs: [], objective: ['0', '-1'] };
  assert.deepEqual(planLinearProgram(empty).witness.ray, ['0', '1']);
});

test('ray normalization is exact past machine precision and validates the whole input before reduction', () => {
  const q = 10n ** 255n;
  const near = { objective: ['0', '0'], constraints: [['1', '1'], ['1', `${q + 1n}/${q}`]], rhs: ['2', `${2n * q + 1n}/${q}`] };
  assert.deepEqual(planLinearProgram(near, { systems: 2 }).witness.primal, ['1', '1']);
  const wide = { objective: [String(q), '0'], constraints: [[`1/${q}`, `1/${q}`], [String(q), String(q)]],
    rhs: [`1/${q}`, String(q)] };
  assert.deepEqual(planLinearProgram(wide, { systems: 2 }).witness.primal, ['0', '1']);
  assert.throws(() => planLinearProgram({ ...wide, objective: ['2/2', '0'] }), { code: 'INVALID_PROOF' });
  assert.throws(() => planLinearProgram({ ...wide, objective: ['9'.repeat(257), '0'] }), { code: 'RESOURCE_LIMIT' });
  assert.throws(() => planLinearProgram({ objective: Array(25).fill('1'), constraints: [Array(25).fill('1')], rhs: ['1'] }),
    { code: 'RESOURCE_LIMIT' });
  assert.throws(() => planLinearProgram(wide, { reduceColumns: 'false' }), { code: 'INVALID_PROOF' });
  for (const systems of [0, 4097, 1.5]) assert.throws(() => planLinearProgram(wide, { systems }), /invalid LP solve budget/);
});

test('an oversized reduced point falls back to original columns without resetting the shared solve budget', () => {
  const n = '9'.repeat(256);
  const problem = { objective: ['0', '-1', '-1'], constraints: [['1', `1/${n}`, '-1']], rhs: [n] };
  // The representative would need n². Two solves are already spent when serialization fails.
  const baseline = planLinearProgram(problem, { systems: 4, reduceColumns: false });
  assert.deepEqual(baseline.witness, { kind: 'unbounded', primal: [n, '0', '0'], ray: ['1', '0', '1'] });
  assert.throws(() => planLinearProgram(problem, { systems: 2 }), { code: 'RESOURCE_LIMIT' });
  assert.deepEqual(planLinearProgram(problem, { systems: 5 }), { status: 'unproved', reason: 'solve-budget' });
  assert.deepEqual(planLinearProgram(problem, { systems: 6 }), baseline);
});

test('a reduced signed point can shift along an improving ray without choosing another basis', () => {
  const problem = { objective: ['1', '3', '-4'], constraints: [['1', '2', '-3']], rhs: ['-2'] };
  const old = structuredClone(problem);
  const { witness } = planLinearProgram(problem, { systems: 2 });
  assert.equal(witness.kind, 'unbounded');
  assert.deepEqual(witness.primal, ['0', '0', '2/3']);
  assert(verifyLinearProgram(problem, witness));
  assert.deepEqual(problem, old);
  assert(!verifyLinearProgram({ ...problem, objective: ['1', '3', '-3'] }, witness));
  assert.equal(planLinearProgram({ ...problem, objective: ['1', '3', '-3'] }).witness.kind, 'optimal');
});

test('an oversized separating dual keeps the cheap phase-I witness under the same cap', () => {
  const a = '1/1' + '0'.repeat(255);
  const problem = { objective: ['0', '0', '0'], constraints: [[a, '0', a], ['1', a, '1']], rhs: ['1', '-1'] };
  for (const systems of [2, 3, 4]) {
    const { witness } = planLinearProgram(problem, { systems });
    assert.deepEqual(witness, { kind: 'infeasible', dual: ['-1', '1'] });
    assert(verifyLinearProgram(problem, witness));
  }
});
