import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { admitProof, checkScalarImport, encodeCanonicalGoal } from '../admission.mjs';
import { certifyLinearProgram, planLinearProgramProof, planProof } from '../planner.mjs';
import { decodeProof, encodeProof, verifyProof } from '../verify.mjs';

const example = kind => JSON.parse(readFileSync(new URL(`../examples/linear-program.${kind}.json`, import.meta.url), 'utf8'));
const optimal = example('input');
const optimum = example('goal');
const infeasible = { objective: ['1'], constraints: [['1']], rhs: ['-1'] };
const unbounded = { objective: ['1', '-1'], constraints: [['1', '0']], rhs: ['2'] };
const admit = (proof, goal) =>
  admitProof(Buffer.from(encodeProof(proof)), Buffer.from(encodeCanonicalGoal(goal)));
const replay = (proof, goal) => verifyProof(decodeProof(encodeProof(proof)), goal);

test('LP planner emits an exact primal-dual optimum for the independently authored goal', () => {
  const proof = planProof('linear-program', optimal);
  assert.deepEqual(replay(proof, optimum), optimum);
  assert.deepEqual(proof.steps[1].witness, { kind: 'optimal', primal: ['1', '0'], dual: ['1'] });
  assert.equal(admit(proof, optimum).status, 'established');
});

test('supplied Farkas multiplier establishes only infeasibility of the exact bound problem', () => {
  const proof = certifyLinearProgram(infeasible, { kind: 'infeasible', dual: ['1'] });
  const goal = { type: 'linearProgramInfeasible', problem: infeasible };
  assert.deepEqual(replay(proof, goal), goal);
  assert.equal(admit(proof, goal).status, 'established');

  proof.steps[1].witness.dual = ['-1'];
  assert.equal(admit(proof, goal).status, 'rejected');
});

test('verified feasible base point and strict improving ray establish unboundedness below', () => {
  const proof = planLinearProgramProof(unbounded);
  const goal = { type: 'linearProgramUnbounded', problem: unbounded };
  assert.deepEqual(replay(proof, goal), goal);
  assert.deepEqual(proof.steps[1].witness, { kind: 'unbounded', primal: ['2', '0'], ray: ['0', '1'] });
  assert.equal(admit(proof, goal).status, 'established');

  for (const bad of [
    { kind: 'unbounded', primal: ['0', '0'], ray: ['0', '1'] },
    { kind: 'unbounded', primal: ['2', '0'], ray: ['0', '0'] },
    { kind: 'unbounded', primal: ['2', '0'], ray: ['1', '2'] },
  ]) {
    assert.throws(() => certifyLinearProgram(unbounded, bad), /fails the exact certificate check/);
  }
});

test('optimality replay rejects a false dual objective and a surplus certificate field', () => {
  assert.throws(() => certifyLinearProgram(optimal, { kind: 'optimal', primal: ['1', '0'], dual: ['0'] }),
    /fails the exact certificate check/);
  const proof = planLinearProgramProof(optimal);
  proof.steps[1].witness.ray = ['0', '1'];
  assert.equal(admit(proof, optimum).status, 'rejected');
});

test('same-shape problem substitution fails even when the original witness works on both inputs', () => {
  const another = { ...optimal, objective: ['1', '3'] };
  const otherGoal = { ...optimum, problem: another };
  const proof = planLinearProgramProof(optimal);
  const other = certifyLinearProgram(another, proof.steps[1].witness);
  assert.deepEqual(replay(other, otherGoal), otherGoal);
  assert.equal(admit(proof, otherGoal).code, 'TARGET_MISMATCH');

  proof.steps[0].witness = another;
  assert.throws(() => replay(proof, optimum), /declared statement differs/);
});

test('bounded construction emits a recheckable Farkas proof and exhaustion stays inconclusive', () => {
  assert.throws(() => planLinearProgramProof(optimal, { systems: 1 }), { code: 'RESOURCE_LIMIT' });
  assert.throws(() => planLinearProgramProof(infeasible, { systems: 1 }), { code: 'RESOURCE_LIMIT' });
  const proof = planProof('linear-program', infeasible);
  assert.equal(proof.steps[1].witness.kind, 'infeasible');
  assert.equal(admit(proof, { type: 'linearProgramInfeasible', problem: infeasible }).status, 'established');
});

test('a wider checked optimum remains admissible and cannot be reused as a narrow literal', () => {
  const n = '9'.repeat(256);
  const problem = { objective: [n], constraints: [['1']], rhs: [n] };
  const expected = { type: 'linearProgramOptimal', problem, point: [n], value: String(BigInt(n) ** 2n) };
  const proof = planLinearProgramProof(problem);
  assert.deepEqual(replay(proof, expected), expected);
  assert.equal(admit(proof, expected).status, 'established');
  assert.equal(checkScalarImport(expected.value).code, 'SCALAR_IMPORT_LIMIT');
});

test('compressed LP search packages the original point and all dual inequalities', () => {
  const problem = { objective: ['2', '3'], constraints: [['1', '2']], rhs: ['2'] };
  const expected = { type: 'linearProgramOptimal', problem, point: ['0', '1'], value: '3' };
  const proof = planLinearProgramProof(problem, { systems: 2 });
  assert.deepEqual(replay(proof, expected), expected);
  assert.equal(admit(proof, expected).status, 'established');
  assert.throws(() => planLinearProgramProof(problem, { systems: 2, reduceColumns: false }), { code: 'RESOURCE_LIMIT' });
  // Make a discarded column cheaper. The proposed primal still costs 3 but
  // the original dual constraint on that column now fails.
  const altered = { ...problem, objective: ['1', '3'] };
  assert.throws(() => certifyLinearProgram(altered, proof.steps[1].witness), /fails the exact certificate check/);
  const reduced = { objective: ['3'], constraints: [['2']], rhs: ['2'] };
  const smaller = planLinearProgramProof(reduced);
  assert.equal(admit(smaller, expected).code, 'TARGET_MISMATCH');
});
