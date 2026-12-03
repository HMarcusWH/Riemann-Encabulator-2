import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';
import { encodeCanonicalGoal } from '../admission.mjs';
import { generateLeanConsumer } from '../lean-adapter.mjs';
import { certifyLinearProgram, planLinearProgramProof } from '../planner.mjs';
import { encodeProof } from '../verify.mjs';

const example = name => JSON.parse(readFileSync(new URL(`../examples/${name}.json`, import.meta.url), 'utf8'));
const generate = (proof, goal) => generateLeanConsumer(
  Buffer.from(encodeProof(proof)), Buffer.from(encodeCanonicalGoal(goal)));

test('LP optimum binds the original point and value while permitting ties', () => {
  const goal = example('linear-program.goal');
  const proof = planLinearProgramProof(goal.problem);
  const result = generate(proof, goal);
  assert.equal(result.manifest.bridge.theorem, 'Encabulator.LinearProgramBounds.dual_bound');
  assert.match(result.expected, /targetValue ≤ objective ⬝ᵥ q/);
  for (const change of [{ point: ['0','1'] }, { value: '2' }]) {
    assert.throws(() => generate(proof, { ...goal, ...change }), { code: 'TARGET_MISMATCH' });
  }
  const ties = { objective: ['0','0'], constraints: [], rhs: [] };
  const empty = generate(certifyLinearProgram(ties, { kind:'optimal', primal:['1','0'], dual:[] }),
    { type:'linearProgramOptimal', problem:ties, point:['1','0'], value:'0' });
  assert.match(empty.expected, /Matrix \(Fin 0\) \(Fin 2\)/);
});

test('LP unboundedness quantifies every lower bound from an exact feasible improving ray', () => {
  const { problem, witness } = example('linear-program-unbounded.input');
  const goal = example('linear-program-unbounded.goal');
  const original = generate(certifyLinearProgram(problem, witness), goal);
  const rescaled = generate(certifyLinearProgram(problem, { ...witness, ray:['1','2'] }), goal);
  assert.equal(original.manifest.bridge.theorem, 'Encabulator.LinearProgramBounds.unbounded_below');
  assert.match(original.expected, /∀ B : ℝ, ∃ q/);
  assert.equal(original.expected, rescaled.expected);
  assert.notEqual(original.consumer, rescaled.consumer);
  assert.throws(() => generate(certifyLinearProgram(problem, witness),
    { ...goal, problem:{ ...problem, rhs:['3'] } }), { code:'TARGET_MISMATCH' });
});
