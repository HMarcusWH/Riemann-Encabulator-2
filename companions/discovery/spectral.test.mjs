import test from 'node:test';
import assert from 'node:assert/strict';
import { mkdtempSync, rmSync, rmdirSync, writeFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import { spawnSync } from 'node:child_process';
import { tmpdir } from 'node:os';
import { analyzeSpectral } from './spectral.mjs';

const runtimePath = process.env.ENCABULATOR_PROOF_RUNTIME;
const options = runtimePath === undefined ? {} : { runtimePath };

const matrix = rows => rows.map(row => row.map(String));
const input = (rows, epsilon = '0') => ({ matrix: matrix(rows), epsilon });
const analyze = (problem, more = {}) => analyzeSpectral(problem, { ...options, ...more });

function checkMatch(result, status, rank) {
  assert.equal(result.routes.direct.status, status);
  assert.equal(result.routes.p22c.status, 'established');
  assert.equal(result.routes.p22c.discoveredRank, rank);
  assert.equal(result.routes.p22c.receipt.goalSha256, result.goalSha256);
}

test('constructs the exact core from original columns of an undisclosed low-rank form', async () => {
  const H = [[45, 24, -27], [24, 20, 0], [-27, 0, 45]];
  const result = await analyze(input(H));  // U diag(1,4) Uᵀ, U=[[3,3],[4,1],[3,-3]]
  checkMatch(result, 'established', 2);
  assert.deepEqual(result.routes.p22c.indices, [0, 2]);
  assert.equal(result.routes.p22c.trace.at(-1).residualSquared, '0');
  assert.equal(JSON.parse(result.goal).lowerBound, '0');
});

test('accepts a positive tail when its whole residual fits the exact bound', async () => {
  const problem = input([[4, 4, '0'], [4, 4, '0'], ['0', '0', '1/8']], '1');
  const result = await analyze(problem);
  checkMatch(result, 'established', 1);
  assert.equal(result.routes.p22c.trace.at(-1).residualSquared, '1/64');
});

test('handles legal empty cores, nonempty zero matrices, and full rank cores', async () => {
  checkMatch(await analyze(input([[0, 0], [0, 0]])), 'established', 0);
  checkMatch(await analyze(input([['-1/4']], '1')), 'established', 0);
  checkMatch(await analyze(input([[2, 1], [1, 2]])), 'established', 2);
});

test('sufficient bound can remain open even though the direct target is true', async () => {
  const result = await analyze(input([[-1]], '1'));
  assert.equal(result.routes.direct.status, 'established'); // H + I is exactly zero.
  assert.equal(result.routes.p22c.status, 'open_obligation');
  assert.equal(result.routes.p22c.discoveredRank, 1);
  assert.equal(result.routes.p22c.stage, 'construction');
  assert.ok(!Object.hasOwn(result.routes.p22c, 'proof'));
});

test('first mode stops only after an admitted compressed answer', async () => {
  const cheap = input([[2, 1], [1, 2]]);
  const first = await analyze(cheap, { mode: 'first' });
  assert.equal(first.routes.p22c.status, 'established');
  assert.equal(first.routes.p22c.receipt.goalSha256, first.goalSha256);
  assert.ok(!Object.hasOwn(first.routes, 'direct'));
  const full = await analyze(cheap, { mode: 'both' });
  assert.equal(first.routes.p22c.proof, full.routes.p22c.proof);

  const fallback = await analyze(input([[-1]], '1'), { mode: 'first' });
  assert.equal(fallback.routes.p22c.status, 'open_obligation');
  assert.equal(fallback.routes.direct.status, 'established');
});

test('never ignores adverse discarded components, even with zero cross block', async () => {
  const problem = input([[5, 0], [0, -3]], '1');
  const result = await analyze(problem, { maxCoreRank: 1 });
  assert.equal(result.routes.p22c.code, 'CORE_RANK_LIMIT');
  assert.equal(result.routes.p22c.status, 'resource_limit');
  assert.equal(result.routes.p22c.trace.at(-1).residualSquared, '9');
  assert.equal(result.routes.direct.status, 'refuted');
  assert.deepEqual(result.routes.direct.certificate.witness, ['0', '1']);
  assert.equal(result.routes.direct.quadraticValue, '-2');
});

test('direct LDL refutes a coupled zero pivot and verifies the lifted witness', async () => {
  const result = await analyze(input([[2, 4, 0], [4, 8, 3], [0, 3, 5]]), { mode: 'direct' });
  assert.equal(result.routes.direct.status, 'refuted');
  assert.deepEqual(result.routes.direct.certificate.witness, ['2', '-1', '1']);
  assert.equal(result.routes.direct.quadraticValue, '-1');
});

test('operation limits, malformed dimensions, invalid fields, and noncanonical rationals', async () => {
  const capped = await analyze(input([[2]]), { maxOperations: 1 });
  assert.equal(capped.routes.p22c.status, 'resource_limit');
  assert.equal(capped.routes.p22c.operations, 1);
  for (const bad of [input([[1, 2], [3, 4]]), input([[]]), input([[1]], '-1'), input([['2/4']]), input([['4/1']]),
    { matrix: [['1']], epsilon: '0', goal: { type: 'matrixLowerBound' } }]) {
    assert.equal((await analyze(bad)).status, 'invalid_input');
  }
  assert.equal((await analyze(input(Array.from({ length: 25 }, () => Array(25).fill(0))))).status, 'resource_limit');
  assert.equal((await analyze(input([['1' + '0'.repeat(256)]]))).status, 'resource_limit');
});

// Different exact criterion from the LDL algorithm under test. Sizes stay
// small so the verification can enumerate every principal minor.
function determinant(a) {
  if (a.length === 0) return 1n;
  return a[0].reduce((total, entry, j) => {
    const remaining = a.slice(1).map(row => row.filter((_, k) => k !== j));
    const signed = j % 2 === 0 ? entry : -entry;
    return total + signed * determinant(remaining);
  }, 0n);
}

function isPsdByMinors(shifted) {
  const indices = shifted.map((_, i) => i);
  for (let mask = 1; mask < (1 << indices.length); mask += 1) {
    const keep = indices.filter(i => (mask & (1 << i)) !== 0);
    if (determinant(keep.map(i => keep.map(j => shifted[i][j]))) < 0n) return false;
  }
  return true;
}

test('matches independent exact principal-minor results on 24 generated inputs', async context => {
  let seed = 0xa173b625;
  function draw() {
    seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
    return BigInt((seed >>> 16) % 17 - 8);
  }
  const counts = { established: 0, refuted: 0, compressed: 0, open: 0 };
  for (let sample = 0; sample < 24; sample += 1) {
    const n = 2 + sample % 3;
    const H = Array.from({ length: n }, () => Array(n).fill(0n));
    const width = 1 + sample % (n - 1);
    const U = H.map(() => Array.from({ length: width }, draw));
    const shift = BigInt(sample % 4);
    for (let i = 0; i < n; i += 1) {
      for (let j = 0; j <= i; j += 1) {
        H[i][j] = sample % 2 === 0
          ? U[i].reduce((sum, entry, k) => sum + entry * U[j][k], 0n) : draw();
        H[j][i] = H[i][j];
      }
    }
    const shifted = H.map((row, i) => row.map((entry, j) => i === j ? entry + shift : entry));
    const truth = isPsdByMinors(shifted);
    const report = await analyze(input(H, String(shift)));
    const { p22c, direct } = report.routes;
    assert.equal(direct.status, truth ? 'established' : 'refuted');
    counts[direct.status] += 1;
    if (p22c.status === 'established') {
      assert.equal(truth, true);
      assert.equal(p22c.receipt.goalSha256, report.goalSha256);
      if (p22c.discoveredRank < n) counts.compressed += 1;
    } else {
      assert.equal(p22c.status, 'open_obligation');
      counts.open += 1;
    }
  }
  assert.ok(counts.established > 0 && counts.refuted > 0 && counts.compressed > 0 && counts.open > 0);
  context.diagnostic(JSON.stringify(counts));
});

test('unchanged admission rejects a forged target, residual, and core identity', async () => {
  const result = await analyze(input([[7, 7], [7, 7]], '1'));
  const admissionPath = runtimePath === undefined
    ? new URL('../proof-runtime/admission.mjs', import.meta.url)
    : pathToFileURL(resolve(runtimePath, 'admission.mjs'));
  const { admitProof, encodeCanonicalGoal } = await import(admissionPath.href);
  const proof = result.routes.p22c.proof;
  const goal = Buffer.from(result.goal);
  const wrongGoal = encodeCanonicalGoal({ ...JSON.parse(result.goal), lowerBound: '1' });
  assert.equal(admitProof(Buffer.from(proof), Buffer.from(wrongGoal)).code, 'TARGET_MISMATCH');
  const verifyPath = new URL('./verify.mjs', admissionPath);
  const { encodeProof } = await import(verifyPath.href);
  for (const mutate of [
    p => { p.steps.find(s => s.rule === 'wholeComplementLeakage').witness.eta = '1/2'; },
    p => { p.steps.find(s => s.rule === 'orthogonalCore').witness.projector[0][1] = '0'; },
    p => { p.steps.find(s => s.rule === 'shiftedCorePsd').witness.diagonal[0] = '-1'; },
  ]) {
    const bad = JSON.parse(proof);
    mutate(bad);
    assert.equal(admitProof(Buffer.from(encodeProof(bad)), goal).status, 'rejected');
  }
});

test('existing independent Python verifier accepts canonical proof and rejects wrong target', {
  skip: process.env.ENCABULATOR_SPECTRAL_PYTHON === undefined,
}, async () => {
  const root = runtimePath === undefined ? new URL('../../verification/check_proof_v1.py', import.meta.url)
    : pathToFileURL(resolve(runtimePath, '../../verification/check_proof_v1.py'));
  const { fileURLToPath } = await import('node:url');
  const checker = fileURLToPath(root);
  const temp = mkdtempSync(join(tmpdir(), 'spectral-proof-'));
  try {
    const problem = input([[2, 2, 0], [2, 2, 0], [0, 0, '1/8']], '1');
    const result = await analyze(problem);
    const proofPath = join(temp, 'proof.json');
    const goalPath = join(temp, 'goal.json');
    writeFileSync(proofPath, result.routes.p22c.proof);
    writeFileSync(goalPath, result.goal);
    const python = process.env.ENCABULATOR_SPECTRAL_PYTHON;
    const run = () => spawnSync(python, ['-B', checker, proofPath, goalPath], { encoding: 'utf8' });
    const good = run();
    assert.equal(good.status, 0, good.stderr);
    assert.equal(good.stdout.replaceAll('\r\n', '\n'), result.goal);
    writeFileSync(goalPath, result.goal.replace('"lowerBound": "-1"', '"lowerBound": "0"'));
    const bad = run();
    assert.equal(bad.status, 1, bad.stdout + bad.stderr);
  } finally {
    rmSync(join(temp, 'proof.json'), { force: true });
    rmSync(join(temp, 'goal.json'), { force: true });
    rmdirSync(temp);
  }
});
