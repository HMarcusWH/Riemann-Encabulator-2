import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { encodeCanonicalGoal } from '../admission.mjs';
import { generateLeanConsumer } from '../lean-adapter.mjs';
import { planProof } from '../planner.mjs';
import { encodeProof } from '../verify.mjs';

const fixture = (name, suffix) => JSON.parse(readFileSync(new URL(`../examples/${name}.${suffix}.json`, import.meta.url)));
const generate = (proof, goal) => generateLeanConsumer(Buffer.from(encodeProof(proof)), Buffer.from(encodeCanonicalGoal(goal)));

test('stopping goals bind topology, eligibility, costs, and the strict threshold', () => {
  for (const mode of ['stopping-cover', 'strict-high-path']) {
    const goal = fixture(mode, 'goal');
    const input = fixture(mode, 'input');
    const proof = planProof(mode, input);
    const result = generate(proof, goal);
    const cover = mode === 'stopping-cover';
    const theorem = cover ? 'value_le_iff_cover' : 'lt_value_iff_highPath';
    assert.ok(result.consumer.includes(`(Observations.${theorem} node0 limit delay).2 h0`));
    assert.deepEqual(result.manifest.source.declarations, [`${result.manifest.source.module}.Observations.${theorem}`]);
    const changed = [
      { ...goal.problem, delay: 0 },
      { ...goal.problem, limit: '-1' },
      { ...goal.problem, nodes: goal.problem.nodes.map((node, i) => i === 6 ? { ...node, cost: '0' } : node) },
      { ...goal.problem, nodes: goal.problem.nodes.map((node, i) => i === 0 ? { ...node, left: node.right, right: node.left } : node) },
    ];
    for (const problem of changed) {
      assert.throws(() => generate(proof, { ...goal, problem }), { code: 'TARGET_MISMATCH' });
    }
    const badProof = structuredClone(proof);
    badProof.steps.at(-1).witness = cover ? { cover: [2] } : { path: [0, 1, 4] };
    assert.throws(() => generate(badProof, goal), { code: 'INVALID_PROOF' });
  }
});

test('two distinct strict paths produce independent evidence for the same target', () => {
  const mode = 'strict-high-path';
  const input = fixture(mode, 'input');
  const goal = fixture(mode, 'goal');
  const first = generate(planProof(mode, input), goal);
  const second = generate(planProof(mode, { ...input, witness: { path: [0, 2, 5] } }), goal);
  assert.equal(first.expected, second.expected);
  assert.notEqual(first.consumer, second.consumer);
  assert.notEqual(first.manifest.proofSha256, second.manifest.proofSha256);
  assert.equal(first.manifest.goalSha256, second.manifest.goalSha256);
});
