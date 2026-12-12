import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { test } from 'node:test';
import { planProof, planSpectralComplementBudget, planSpectralCoreShift } from '../planner.mjs';
import { coreGram } from '../spectral-core.mjs';
import { decodeProof, encodeProof, verifyProof } from '../verify.mjs';

const find = (proof, id) => proof.steps.find(step => step.id === id);
const example = name => JSON.parse(readFileSync(new URL(`../examples/spectral-core-shift.${name}.json`, import.meta.url), 'utf8'));

test('symmetric Gram products preserve mixed rational entries without aliasing', () => {
  const gram = coreGram([[[1n, 2n], [-2n, 3n]], [[3n, 5n], [1n, 2n]]]);
  assert.deepEqual(gram, [[[25n, 36n], [-1n, 30n]], [[-1n, 30n], [61n, 100n]]]);
  gram[0][1][0] = 0n;
  assert.deepEqual(gram[1][0], [-1n, 30n]);
});

test('whole-complement spectral proof accepts exact leakage equality and a singular positive core with a nonorthogonal basis', () => {
  const proof = planProof('spectral-core-shift', example('input'));
  const wireProof = decodeProof(encodeProof(proof));
  assert.deepEqual(verifyProof(wireProof, example('goal')), example('goal'));
  assert.deepEqual(find(wireProof, 'core').witness.coordinates, [['1/2', '-1/2', '0'], ['0', '1', '0']]);
  assert.deepEqual(find(wireProof, 'core').witness.projector, [['1', '0', '0'], ['0', '1', '0'], ['0', '0', '0']]);
  assert.deepEqual(find(wireProof, 'corePsd').witness.diagonal, ['0', '1']);
  // Independent full-matrix oracle for the diagonal fixture: H + 12I has diagonal 1, 2, 9.
  assert.deepEqual(example('input').matrix.map((row, i) => BigInt(row[i]) + 12n), [1n, 2n, 9n]);
});

test('spectral proof pays off-diagonal leakage in addition to the complement energy', () => {
  const input = {
    matrix: [['-11', '1', '0'], ['1', '-2', '0'], ['0', '0', '0']],
    columns: [['1', '0', '0']],
    epsilon: '12',
  };
  const proof = planSpectralCoreShift(input);
  assert.equal(verifyProof(proof).lowerBound, '-12');
  assert.equal(find(proof, 'leakage').witness.eta, '3');
  assert.throws(() => planSpectralCoreShift({ ...input, eta: '2' }), /whole-complement leakage/);
});

test('zero cross block does not license a negative discarded sector', () => {
  const input = { matrix: [['0', '0'], ['0', '-2']], columns: [['1', '0']], epsilon: '1', eta: '0' };
  assert.throws(() => planSpectralCoreShift(input), /whole-complement leakage/);
  // e2 witnesses failure of the desired shift independently: e2^T(H + I)e2 = -1.
  assert.equal(BigInt(input.matrix[1][1]) + BigInt(input.epsilon), -1n);
});

test('physical core metric, full range and semidefinite witness binding cannot be changed', () => {
  const badMetric = planSpectralCoreShift(example('input'));
  // A diagonal-only replacement would miss the fact that the first core column is scaled by two.
  find(badMetric, 'matrix').witness[0][0] = '-12';
  assert.throws(() => verifyProof(badMetric), /does not reconstruct/);

  const wrongRange = planSpectralCoreShift(example('input'));
  find(wrongRange, 'core').witness.projector[2][2] = '1';
  assert.throws(() => verifyProof(wrongRange), /whole projector range/);

  const wrongProjection = planSpectralCoreShift(example('input'));
  find(wrongProjection, 'core').witness.projector[2][2] = '1/2';
  assert.throws(() => verifyProof(wrongProjection), /do not span the whole projector range/);

  const dependent = { ...example('input'), columns: [['2', '0', '0'], ['1', '0', '0']] };
  assert.throws(() => planSpectralCoreShift(dependent), /positive definiteness/);
});

test('exact boundary at epsilon zero checks full complement even when the core is empty', () => {
  const empty = { matrix: [['0']], columns: [], epsilon: '0', eta: '0' };
  assert.equal(verifyProof(planSpectralCoreShift(empty)).lowerBound, '0');
  assert.throws(() => planSpectralCoreShift({ ...empty, matrix: [['1']] }), /whole-complement leakage/);
  assert.throws(() => planSpectralCoreShift({ ...empty, eta: '1' }), /epsilon\/4/);

  const full = { matrix: [['0', '0'], ['0', '1']], columns: [['1', '0'], ['0', '1']], epsilon: '0' };
  assert.equal(verifyProof(planSpectralCoreShift(full)).lowerBound, '0');
  assert.throws(() => planSpectralCoreShift({ ...full, matrix: [['0', '1'], ['1', '0']] }), /zero LDL pivot/);
});

test('leakage and core PSD proofs must share the exact shift reference', () => {
  const proof = planSpectralCoreShift(example('input'));
  proof.steps.splice(2, 0, { ...find(proof, 'shift'), id: 'alternateShift' });
  find(proof, 'corePsd').premises[1] = 'alternateShift';
  assert.throws(() => verifyProof(proof), /different projections or shifts/);
});

test('CLI planning produces a portable spectral proof', () => {
  const cli = fileURLToPath(new URL('../cli.mjs', import.meta.url));
  const input = fileURLToPath(new URL('../examples/spectral-core-shift.input.json', import.meta.url));
  const result = spawnSync(process.execPath, [cli, 'plan', 'spectral-core-shift', input], { encoding: 'utf8' });
  assert.equal(result.status, 0, result.stderr);
  assert.deepEqual(verifyProof(decodeProof(result.stdout), example('goal')), example('goal'));
});

test('whole-complement budget proves a strictly stronger lower bound on the same matrix', () => {
  const matrix = [['-19/20', '1/5'], ['1/5', '0']];
  const columns = [['1', '0']];
  assert.throws(() => planSpectralCoreShift({ matrix, columns, epsilon: '1' }), /negative LDL pivot/);
  const input = { matrix, columns, epsilon: '199/200', gamma: '9/200' };
  const proof = planSpectralComplementBudget(input);
  const goal = { type: 'matrixLowerBound', matrix, lowerBound: '-199/200' };
  assert.deepEqual(verifyProof(proof, goal), goal);
  const { witness } = find(proof, 'lowerBound');
  assert.deepEqual(witness.complementBudget.diagonal, ['683/160000']);
  assert.throws(() => verifyProof(proof, { ...goal, lowerBound: '-99/100' }));
  witness.complement[0] = ['1', '1'];
  assert.throws(() => verifyProof(proof), /not orthogonal/);
  const hostile = [['-19/20', '1/5'], ['1/5', '-2']];
  assert.throws(() => planSpectralComplementBudget({ ...input, matrix: hostile }), /negative LDL pivot/);
});
