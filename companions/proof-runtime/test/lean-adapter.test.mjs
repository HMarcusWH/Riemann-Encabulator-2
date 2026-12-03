import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { mkdtempSync, readFileSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { fileURLToPath } from 'node:url';
import { join } from 'node:path';
import { spawnSync } from 'node:child_process';
import test from 'node:test';
import { encodeCanonicalGoal } from '../admission.mjs';
import { generateLeanConsumer, generateLeanSignedGramCheckerConsumer } from '../lean-adapter.mjs';
import { planProof } from '../planner.mjs';
import { encodeProof } from '../verify.mjs';

const examples = value => JSON.parse(readFileSync(new URL(`../examples/${value}.json`, import.meta.url), 'utf8'));
const bytes = value => Buffer.from(value, 'utf8');
const sha256 = value => createHash('sha256').update(value).digest('hex');
const gram = () => bytes(encodeProof(planProof('signed-gram', examples('signed-gram.input'))));
const gramGoal = () => bytes(encodeCanonicalGoal(examples('signed-gram.goal')));
const shiftedInput = { matrix: [['3', '0'], ['0', '2']], shiftedFactor: { shift: '2', factor: [['1'], ['0']] } };
const shiftedGoal = { type: 'positiveDefinite', matrix: [['3', '0'], ['0', '2']] };

test('signed Gram export attaches an exact independent statement to the pinned finite witness rule', () => {
  const proofBytes = gram();
  const goalBytes = gramGoal();
  const output = generateLeanConsumer(proofBytes, goalBytes);
  assert.equal(output.manifest.status, 'generated');
  assert.equal(output.manifest.proofSha256, sha256(proofBytes));
  assert.equal(output.manifest.goalSha256, sha256(goalBytes));
  assert.equal(output.manifest.lean.toolchain, 'leanprover/lean4:v4.33.0-rc2');
  assert.equal(output.manifest.source.blob, 'ecc4b574a657c3e90331440a18cbfdefe32faa70');
  assert.match(output.expected, /targetValue : ℝ := \(-2 : ℝ\)/);
  assert.match(output.expected, /energy targetWitness = targetValue ∧ ¬/);
  assert.doesNotMatch(output.expected, /leftVector|rightVector|ProbeGramNegativity/);
  assert.match(output.consumer, /theorem checked : EncabulatorExpected.Statement/);
  assert.match(output.consumer, /dotProduct_pairBlock_orthoWitness_neg/);
  assert.match(output.consumer, /exact \(not_lt_of_ge h\) hneg/);
});

test('shifted-factor export binds the exact target matrix and strictly bounded residual', () => {
  const proof = bytes(encodeProof(planProof('positive-definite', shiftedInput)));
  const goal = bytes(encodeCanonicalGoal(shiftedGoal));
  const output = generateLeanConsumer(proof, goal);
  assert.equal(output.manifest.source.blob, '85ff4116044517fa16079b2eb07c25f130f3fbc5');
  assert.match(output.expected, /targetMatrixᵀ = targetMatrix/);
  assert.doesNotMatch(output.expected, /private def factor|private def shift/);
  assert.match(output.consumer, /factor : Matrix \(Fin 2\) \(Fin 1\) ℝ/);
  assert.match(output.consumer, /froSq \(targetMatrix - shift/);
  assert.match(output.consumer, /posDef_of_shifted_factor targetMatrix factor hτ hfro hx/);
});

test('LDL and shifted factor produce the same independent positive-definiteness target', () => {
  const matrix = examples('positive-definite.input').matrix;
  const goal = bytes(encodeCanonicalGoal(examples('positive-definite.goal')));
  const proof = planProof('positive-definite', { matrix });
  const ldl = generateLeanConsumer(bytes(encodeProof(proof)), goal);
  const shifted = generateLeanConsumer(bytes(encodeProof(planProof('positive-definite', examples('positive-definite.input')))), goal);
  assert.equal(ldl.expected, shifted.expected);
  assert.equal(ldl.manifest.goalSha256, shifted.manifest.goalSha256);
  assert.equal(ldl.manifest.rule, 'positiveByLdl');
  assert.equal(ldl.manifest.bridge.theorem, 'Encabulator.AffineQuadratic.positive_of_ldl');
  assert.notEqual(ldl.manifest.proofSha256, shifted.manifest.proofSha256);
  const changed = bytes(encodeCanonicalGoal({ type: 'positiveDefinite', matrix: [['2', '1'], ['1', '2']] }));
  assert.throws(() => generateLeanConsumer(bytes(encodeProof(proof)), changed), { code: 'TARGET_MISMATCH' });
  proof.steps.at(-1).witness.diagonal[0] = '0';
  assert.throws(() => generateLeanConsumer(bytes(encodeProof(proof)), goal), { code: 'INVALID_PROOF' });
});

test('Lean export rejects changed goals, malformed bytes, and unsupported checker refinements', () => {
  assert.throws(() => generateLeanConsumer(gram(), undefined), { code: 'INVALID_PROOF' });
  assert.throws(() => generateLeanConsumer(gram(), bytes(encodeCanonicalGoal({
    ...examples('signed-gram.goal'), quadraticValue: '-3',
  }))), { code: 'TARGET_MISMATCH' });
  assert.throws(() => generateLeanConsumer(bytes('{"foo":"bad"}'), gramGoal()), { code: 'INVALID_PROOF' });
  const ldl = bytes(encodeProof(planProof('positive-definite', { matrix: examples('positive-definite.input').matrix })));
  assert.throws(() => generateLeanSignedGramCheckerConsumer(ldl, bytes(encodeCanonicalGoal(examples('positive-definite.goal')))),
    { code: 'UNSUPPORTED_LEAN_RULE' });
});

test('CLI writes separate target, consumer, and provenance manifest files', () => {
  const folder = mkdtempSync(join(tmpdir(), 'encab-lean-adapter-test-'));
  const proof = join(folder, 'proof.json');
  const goal = join(folder, 'goal.json');
  const output = join(folder, 'new-instance');
  writeFileSync(proof, gram());
  writeFileSync(goal, gramGoal());
  const app = fileURLToPath(new URL('../lean-adapter-cli.mjs', import.meta.url));
  const run = spawnSync(process.execPath, [app, proof, goal, output], { encoding: 'utf8' });
  assert.equal(run.status, 0, run.stderr);
  assert.match(readFileSync(join(output, 'EncabulatorExpected.lean'), 'utf8'), /def Statement/);
  assert.match(readFileSync(join(output, 'EncabulatorConsumer.lean'), 'utf8'), /theorem checked/);
  assert.equal(JSON.parse(readFileSync(join(output, 'manifest.json'), 'utf8')).status, 'generated');
});
