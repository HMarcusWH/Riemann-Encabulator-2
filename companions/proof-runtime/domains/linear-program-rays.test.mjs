import test from 'node:test';
import assert from 'node:assert/strict';
import { planLinearProgram } from './linear-program.mjs';
import { verifyLinearProgram } from './certificates.mjs';
import { certifyLinearProgram } from '../planner.mjs';

// Each of r independent directions gets four positive multiples. The
// lower-triangular row transform is invertible. In the original coordinates
// feasibility is immediate unless the first coordinate is negative.
function fixture(r, seed, kind) {
  let state = seed;
  function draw(bound) {
    state = (Math.imul(state, 1664525) + 1013904223) >>> 0;
    return (state >>> 8) % bound;
  }
  const matrix = Array.from({ length: r }, (_, i) =>
    Array.from({ length: r }, (_, j) => i === j ? 1 : i < j ? 0 : draw(7) - 3));
  const columns = [];
  for (let j = 0; j < r; j++) {
    const unit = draw(7) - 3;
    for (let k = 0; k < 4; k++) {
      const scale = 1 + draw(13);
      columns.push({ entries: matrix.map(row => scale * row[j]), cost: scale * (unit + k) });
    }
    if (j === 0 && kind === 'opposite') columns.push({ entries: matrix.map(row => -row[j]), cost: -unit - 1 });
  }
  if (kind === 'zero') columns.push({ entries: Array(r).fill(0), cost: -1 });
  for (let j = columns.length - 1; j > 0; j--) {
    const k = draw(j + 1);
    [columns[k], columns[j]] = [columns[j], columns[k]];
  }
  const point = Array.from({ length: r }, (_, i) => i === 0 && kind === 'infeasible' ? -1 : draw(4) + 1);
  const rhs = matrix.map(row => row.reduce((sum, x, j) => sum + x * point[j], 0));
  const constraints = matrix.map((_, i) => columns.map(column => column.entries[i]));
  if (seed % 2 === 0) {
    constraints.push(constraints[0].map((x, i) => 2 * x - constraints[1][i]));
    rhs.push(2 * rhs[0] - rhs[1]);
  }
  return { objective: columns.map(column => String(column.cost)), constraints: constraints.map(row => row.map(String)), rhs: rhs.map(String) };
}

function check(problem, options, expected) {
  const result = planLinearProgram(problem, options);
  if (result.status === 'unproved') {
    assert.equal(result.reason, 'solve-budget');
    return false;
  }
  const { witness } = result;
  assert.equal(witness.kind, expected);
  assert(verifyLinearProgram(problem, witness));
  certifyLinearProgram(problem, witness);
  const key = { optimal: 'primal', infeasible: 'dual', unbounded: 'ray' }[expected];
  assert.equal(verifyLinearProgram(problem, { ...witness, [key]: witness[key].map(() => '0') }), false);
  return true;
}

test('96 duplicate-rich LPs preserve checked coverage across four shared solve budgets', t => {
  for (const [systems, minimum] of [[2, 26], [8, 90], [32, 96], [256, 96]]) {
    let before = 0, after = 0;
    for (const rank of [2, 3]) for (let seed = 1; seed <= 12; seed++) {
      for (const kind of ['optimal', 'infeasible', 'opposite', 'zero']) {
        const problem = fixture(rank, seed, kind);
        const expected = kind === 'opposite' || kind === 'zero' ? 'unbounded' : kind;
        const direct = check(problem, { systems, reduceColumns: false }, expected);
        const reduced = check(problem, { systems }, expected);
        assert(!direct || reduced, JSON.stringify({ systems, rank, seed, kind }));
        before += Number(direct);
        after += Number(reduced);
      }
    }
    t.diagnostic(`Cap ${systems}, verified ${before} / 96 direct and ${after} / 96 with reduction`);
    assert(after >= minimum);
  }
});
