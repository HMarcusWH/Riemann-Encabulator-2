import assert from 'node:assert/strict';
import { test } from 'node:test';
import { admitProof, encodeCanonicalGoal } from '../admission.mjs';
import { certifySingularSchur, certifyStoppingCover, certifyStrictHighPath, planProof } from '../planner.mjs';
import { ProofError, decodeProof, encodeProof, verifyProof } from '../verify.mjs';

const matrix = [['1', '1', '1'], ['1', '1', '0'], ['1', '0', '3']];
const predecessorLdl = { lower: [['1', '0'], ['1', '1']], diagonal: ['1', '0'] };
const schur = { predecessorLdl, kernel: ['1', '-1'], scale: '-2' };
const negative = { type: 'notPositiveSemidefinite', matrix, witness: ['-2', '2', '1'], quadraticValue: '-1' };

const nodes = [
  { kind: 'fork', cost: '1/2', left: 1, right: 2 },
  { kind: 'leaf', cost: '3' },
  { kind: 'fork', cost: '2', left: 3, right: 4 },
  { kind: 'leaf', cost: '5' },
  { kind: 'leaf', cost: '6' },
];
const coverProblem = { nodes, delay: 1, limit: '3' };
const highProblem = { nodes, delay: 1, limit: '1' };
const coverWitness = { cover: [2, 1] };
const highWitness = { path: [0, 2, 3] };
const coverGoal = { type: 'stoppingCoverExists', problem: coverProblem };
const highGoal = { type: 'strictHighPathExists', problem: highProblem };
const admit = (proof, goal) => admitProof(Buffer.from(encodeProof(proof)), Buffer.from(encodeCanonicalGoal(goal)));

test('singular Schur replay protects the predecessor, exact direction, and original matrix goal', () => {
  const proof = certifySingularSchur(matrix, schur);
  assert.deepEqual(proof.steps.map(step => step.rule), ['rationalSymmetricMatrix', 'singularSchurWitness']);
  assert.deepEqual(verifyProof(decodeProof(encodeProof(proof)), negative), negative);
  assert.deepEqual(planProof('singular-schur', { matrix, witness: schur }), proof);
  assert.equal(admit(proof, negative).status, 'established');
  const direction = negative.witness.map(BigInt);
  const energy = matrix.reduce((sum, row, i) => row.reduce((partial, entry, j) =>
    partial + direction[i] * BigInt(entry) * direction[j], sum), 0n);
  assert.equal(energy, -1n);
  assert.equal(admit(proof, { ...negative, quadraticValue: '-2' }).code, 'TARGET_MISMATCH');
});

test('reject a false Schur predecessor, kernel vector, coupling, and nonnegative energy', () => {
  assert.throws(() => certifySingularSchur(matrix, { ...schur, predecessorLdl: { ...predecessorLdl, diagonal: ['1', '-1'] } }),
    /negative pivot/);
  assert.throws(() => certifySingularSchur(matrix, { ...schur, predecessorLdl: { ...predecessorLdl, diagonal: ['1', '1'] } }),
    /does not reconstruct/);
  assert.throws(() => certifySingularSchur(matrix, { ...schur, kernel: ['1', '0'] }), /outside the predecessor kernel/);
  assert.throws(() => certifySingularSchur([['1', '1', '1'], ['1', '1', '1'], ['1', '1', '-1']], schur),
    /coupling vanishes/);
  for (const scale of ['1', '-3/2']) {
    assert.throws(() => certifySingularSchur(matrix, { ...schur, scale }), /strictly negative energy/);
  }
  const wide = '1' + '0'.repeat(255);
  const shell = [['0', '1'], ['1', '0']];
  const coordinate = -(BigInt(wide) ** 2n);
  const proof = certifySingularSchur(shell, {
    predecessorLdl: { lower: [['1']], diagonal: ['0'] }, kernel: [wide], scale: `-${wide}`,
  });
  assert.equal(admit(proof, { type: 'notPositiveSemidefinite', matrix: shell,
    witness: [String(coordinate), '1'], quadraticValue: String(2n * coordinate) }).status, 'established');
});

test('stopping proofs bind the original tree, delay, limit and the distinct disposition', () => {
  const cover = certifyStoppingCover(coverProblem, coverWitness);
  const path = certifyStrictHighPath(highProblem, highWitness);
  assert.deepEqual(planProof('stopping-cover', { problem: coverProblem, witness: coverWitness }), cover);
  assert.deepEqual(planProof('strict-high-path', { problem: highProblem, witness: highWitness }), path);
  assert.equal(admit(cover, coverGoal).status, 'established');
  assert.equal(admit(path, highGoal).status, 'established');
  assert.equal(admit(path, { ...highGoal, problem: { ...highProblem, delay: 2 } }).code, 'TARGET_MISMATCH');
  assert.equal(admit(cover, { ...coverGoal, type: 'strictHighPathExists' }).code, 'TARGET_MISMATCH');
  const lastDelay = { nodes: [{ kind: 'leaf', cost: '-1/2' }], delay: 0xffff_ffff, limit: '-1/2' };
  const finalCover = certifyStoppingCover(lastDelay, { cover: [0] });
  assert.equal(admit(finalCover, { type: 'stoppingCoverExists', problem: lastDelay }).status, 'established');
});

test('reject invalid stopping graphs, node selections, and strict paths', () => {
  for (const cover of [[0], [1, 1, 2], [2], [1, 2, 25]]) {
    assert.throws(() => certifyStoppingCover(coverProblem, { cover }));
  }
  assert.throws(() => certifyStoppingCover({ ...coverProblem, limit: '6' }, { cover: [1, 2, 3] }),
    /more than one node/);
  for (const path of [[0, 3], [0, 2], [2, 3], [0, 2, 0, 3]]) {
    assert.throws(() => certifyStrictHighPath(highProblem, { path }));
  }
  assert.throws(() => certifyStrictHighPath({ ...highProblem, limit: '2' }, highWitness), /at or below/);
  assert.throws(() => certifyStrictHighPath({ ...highProblem, delay: 0 }, highWitness), /at or below/);
  const doubleParent = [{ ...nodes[0], right: 1 }, ...nodes.slice(1)];
  const backward = [...nodes.slice(0, 2), { ...nodes[2], left: 0 }, ...nodes.slice(3)];
  for (const malformed of [doubleParent, backward, [...nodes, { kind: 'leaf', cost: '4' }], []]) {
    assert.throws(() => certifyStoppingCover({ ...coverProblem, nodes: malformed }, coverWitness));
  }
  assert.throws(() => certifyStoppingCover({ ...coverProblem, delay: 0x1_0000_0000 }, coverWitness), /unsigned 32-bit/);
});

test('independent finite controls enumerate every candidate subset and path across delay and threshold boundaries', () => {
  const rootPaths = [[0, 1], [0, 2, 3], [0, 2, 4]];
  const depths = [0, 1, 1, 2, 2];
  const doubledCosts = [1, 6, 4, 10, 12];
  const subsets = Array.from({ length: 1 << nodes.length }, (_, mask) =>
    nodes.flatMap((_, i) => mask & (1 << i) ? [i] : []));
  const accepted = build => {
    try {
      build();
      return true;
    } catch (error) {
      assert(error instanceof ProofError);
      return false;
    }
  };
  for (const delay of [0, 1, 2, 0xffff_ffff]) {
    const eligible = i => depths[i] >= delay || [1, 3, 4].includes(i);
    for (const limit of [-1, 0, 1, 2, 3, 4, 5, 6]) {
      const problem = { nodes, delay, limit: String(limit) };
      const covers = subsets.map(cover => {
        const expected = cover.every(i => eligible(i) && doubledCosts[i] <= 2 * limit)
          && rootPaths.every(path => path.filter(i => cover.includes(i)).length === 1);
        assert.equal(accepted(() => certifyStoppingCover(problem, { cover })), expected);
        return expected;
      });
      const highPaths = rootPaths.map(path => {
        const expected = path.every(i => !eligible(i) || doubledCosts[i] > 2 * limit);
        assert.equal(accepted(() => certifyStrictHighPath(problem, { path })), expected);
        return expected;
      });
      assert.notEqual(covers.includes(true), highPaths.includes(true));
      for (const [family, type, exists] of [
        ['stopping-cover', 'stoppingCoverExists', covers.includes(true)],
        ['strict-high-path', 'strictHighPathExists', highPaths.includes(true)],
      ]) {
        const build = () => planProof(family, { problem });
        if (exists) assert.equal(admit(build(), { type, problem }).status, 'established');
        else assert.throws(build, { code: 'NO_CERTIFICATE' });
      }
    }
  }
});

test('Schur construction discovers a coupled null direction and rejects nonresonant cases', () => {
  const proof = planProof('singular-schur', { matrix });
  assert.equal(admit(proof, negative).status, 'established');
  for (const matrix of [[['-1', '1'], ['1', '0']], [['0', '0'], ['0', '1']], [['1']]]) {
    assert.throws(() => planProof('singular-schur', { matrix }), { code: 'NO_CERTIFICATE' });
  }
  assert.throws(() => planProof('singular-schur', { matrix, witness: null }));
});
