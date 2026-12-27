import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { copyFileSync, mkdirSync, mkdtempSync, rmdirSync, unlinkSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { test } from 'node:test';
import { ONE, ZERO, add, divide, dot, multiply } from '../exact.mjs';
import { planGram, planProof, planQuadratic } from '../planner.mjs';
import { decodeProof, encodeProof, verifyProof } from '../verify.mjs';

const affine = {
  hessian: [['-1', '0'], ['0', '2']],
  linear: ['0', '-4'],
  constraints: [['1', '0'], ['2', '0']],
  rhs: ['1', '2'],
};
const signed = { left: ['1', '0'], right: ['1', '1'], coefficient: '2' };
const find = (proof, id) => proof.steps.find(step => step.id === id);
const rejected = code => error => error.code === code;

test('portable affine proof verifies strict optimality with redundant constraints and an indefinite ambient Hessian', () => {
  const proof = planProof('affine-quadratic', affine);
  const expected = { type: 'uniqueGlobalMinimum', problem: affine, point: ['1', '2'], value: '-9/2' };
  assert.deepEqual(verifyProof(decodeProof(encodeProof(proof)), expected), expected);
});

test('affine planner handles unconstrained fractions and a singleton with an empty direction space', () => {
  const unconstrained = planQuadratic({ hessian: [['4', '2'], ['2', '4']], linear: ['-3', '-4'], constraints: [], rhs: [] });
  assert.deepEqual(unconstrained.statement.point, ['1/3', '5/6']);
  assert.equal(unconstrained.statement.value, '-13/6');
  const singleton = planQuadratic({ hessian: [['-4']], linear: ['0'], constraints: [['2']], rhs: ['1'] });
  assert.deepEqual(singleton.statement.point, ['1/2']);
  assert.equal(singleton.statement.value, '-1/2');
  assert.deepEqual(find(singleton, 'basis').witness.columns, []);
});

test('rank witnesses survive row swaps and nonpivot columns', () => {
  const proof = planQuadratic({
    hessian: [['2', '0', '0'], ['0', '2', '0'], ['0', '0', '2']],
    linear: ['0', '0', '-4'],
    constraints: [['0', '1', '1'], ['1', '2', '1'], ['1', '3', '2']],
    rhs: ['1', '3', '4'],
  });
  assert.deepEqual(find(proof, 'basis').witness.constraintRows, [1, 0]);
  assert.deepEqual(verifyProof(proof).point, ['5/3', '1/3', '2/3']);
});

test('planner reports a missing supported certificate for infeasibility or unsuitable curvature', () => {
  assert.throws(() => planQuadratic({ ...affine, rhs: ['1', '3'] }), rejected('NO_CERTIFICATE'));
  assert.throws(() => planQuadratic({ ...affine, hessian: [['1', '0'], ['0', '0']] }), rejected('NO_CERTIFICATE'));
  assert.throws(() => planQuadratic({ ...affine, hessian: [['1', '0'], ['0', '-1']] }), rejected('NO_CERTIFICATE'));
  assert.throws(() => planProof('unsupported', affine), rejected('NO_CERTIFICATE'));
});

test('verification rejects false feasibility, an incomplete kernel, nonstationarity and a damaged LDL factor', () => {
  const invalidPoint = planQuadratic(affine);
  find(invalidPoint, 'feasible').witness.point = ['0', '2'];
  assert.throws(() => verifyProof(invalidPoint), /original constraints/);
  const incompleteKernel = planQuadratic(affine);
  find(incompleteKernel, 'basis').witness = { columns: [], constraintRows: [0, 1], constraintColumns: [0, 1], basisRows: [] };
  assert.throws(() => verifyProof(incompleteKernel), /rank minor is singular/);
  const invalidStationary = planQuadratic(affine);
  find(invalidStationary, 'feasible').witness.point = ['1', '3'];
  assert.throws(() => verifyProof(invalidStationary), /not stationary/);
  const invalidFactor = planQuadratic(affine);
  find(invalidFactor, 'positive').witness.diagonal[0] = '3';
  assert.throws(() => verifyProof(invalidFactor), /does not reconstruct/);
});

test('verification binds object identity across instances with compatible types', () => {
  const proof = structuredClone(planQuadratic(affine));
  proof.steps.splice(1, 0, { ...find(proof, 'problem'), id: 'otherProblem' });
  find(proof, 'basis').premises = ['otherProblem'];
  assert.throws(() => verifyProof(proof), /refer to different problems/);
  const wrongTarget = planQuadratic(affine);
  assert.throws(() => verifyProof(wrongTarget, { ...wrongTarget.statement, value: '1' }), /independently supplied statement/);
  wrongTarget.statement.value = '1';
  assert.throws(() => verifyProof(wrongTarget), /declared statement differs/);
});

test('affine replay retains row swaps, dense elimination and singular minor checks', () => {
  const problem = {
    hessian: Array.from({ length: 3 }, () => ['0', '0', '0']),
    linear: ['0', '0', '0'], rhs: ['0', '0', '0'],
  };
  for (const constraints of [
    [['0','1','0'], ['1','0','0'], ['0','0','1']],
    [['1','2','3'], ['2','5','1'], ['3','1','4']],
  ]) {
    const proof = planQuadratic({ ...problem, constraints });
    const minor = find(proof, 'basis').witness;
    minor.constraintRows = [0, 1, 2];
    minor.constraintColumns = [0, 1, 2];
    assert.deepEqual(verifyProof(proof).point, ['0','0','0']);
    const rows = find(proof, 'problem').witness.constraints;
    rows[2] = rows[0];
    assert.throws(() => verifyProof(proof), /rank minor is singular/);
  }
});

test('Gram proof checks determinant, signed block and the exact negative direction', () => {
  const proof = planProof('signed-gram', signed);
  assert.deepEqual(verifyProof(decodeProof(encodeProof(proof))), {
    type: 'notPositiveSemidefinite', matrix: [['0', '-2'], ['-2', '-2']], witness: ['0', '1'], quadraticValue: '-2',
  });
  const masked = planGram(signed);
  find(masked, 'block').witness.matrix = [['5', '-2'], ['-2', '3']];
  assert.throws(() => verifyProof(masked), /not the signed Gram block/);
  const wrongDeterminant = planGram(signed);
  find(wrongDeterminant, 'witness').witness.gramDeterminant = '2';
  assert.throws(() => verifyProof(wrongDeterminant), /Gram determinant is incorrect/);
  assert.throws(() => planGram({ ...signed, right: ['-1', '0'] }), rejected('NO_CERTIFICATE'));
});

test('collinear signed Gram uses the first strictly negative diagonal, including a zero left input', () => {
  for (const [left, right, witness, quadraticValue] of [
    [['1', '1'], ['2', '2'], ['1', '0'], '-6'],
    [['0', '1'], ['0', '-3/2'], ['0', '1'], '-5/2'],
    [['0'], ['2'], ['1'], '-8'],
  ]) {
    const proof = planGram({ left, right, coefficient: '2' });
    const statement = verifyProof(decodeProof(encodeProof(proof)));
    assert.deepEqual(statement.witness, witness);
    assert.equal(statement.quadraticValue, quadraticValue);
    assert.equal(find(proof, 'negative').rule, 'negativeGramCoordinate');
    assert.throws(() => verifyProof(proof, { ...statement, quadraticValue: '0' }));
    find(proof, 'negative').witness = {};
    assert.throws(() => verifyProof(proof), /no separate witness/);
  }
  const masked = planGram({ left: ['1'], right: ['2'], coefficient: '1' });
  find(masked, 'right').witness = ['1'];
  find(masked, 'block').witness.matrix = [['0']];
  assert.throws(() => verifyProof(masked), /no negative diagonal/);
  for (const right of [['0'], ['1'], ['-1/2']]) {
    assert.throws(() => planGram({ left: ['1'], right, coefficient: '2' }), rejected('NO_CERTIFICATE'));
  }
});

test('arithmetic is exact beyond machine-sized integers', () => {
  const coefficient = '9223372036854775808123456789/2';
  const proof = planGram({ ...signed, coefficient });
  assert.equal(verifyProof(proof).quadraticValue, `-${coefficient}`);
});

test('sparse exact reductions retain raw product and partial-sum limits before cancellation', () => {
  const max = (1n << 16_384n) - 1n;
  assert.deepEqual(dot([ZERO, [2n, 3n], ZERO, ONE], [ONE, [-3n, 4n], ONE, [5n, 7n]]), [3n, 14n]);
  assert.deepEqual(dot([[max, 1n], ZERO], [ONE, [1n, max]]), [max, 1n]);
  assert.deepEqual(multiply(ZERO, [1n, max]), ZERO);
  assert.throws(() => divide(ZERO, ZERO), rejected('INVALID_PROOF'));
  assert.throws(() => add([1n, max], [-1n, max]), rejected('RESOURCE_LIMIT'));
  assert.throws(() => dot([[max, 1n], ONE, [-1n, 1n]], [ONE, ONE, ONE]), rejected('RESOURCE_LIMIT'));
  assert.throws(() => dot([[max, 1n]], [[2n, max]]), rejected('RESOURCE_LIMIT'));
});

test('positive-definite planner supports either exact LDL or a supplied shifted-factor certificate', () => {
  const matrix = [['9/4', '1'], ['1', '2']];
  const ldl = planProof('positive-definite', { matrix });
  assert.equal(find(ldl, 'positive').rule, 'positiveByLdl');
  const shifted = planProof('positive-definite', { matrix, shiftedFactor: { shift: '1', factor: [['1'], ['1']] } });
  assert.equal(find(shifted, 'positive').rule, 'positiveByShiftedFactor');
  assert.deepEqual(verifyProof(shifted), verifyProof(ldl));
  assert.throws(() => planProof('positive-definite', { matrix: [['0']], shiftedFactor: { shift: '1', factor: [[]] } }), /outside the strict bound/);
  assert.throws(() => planProof('positive-definite', { matrix, shiftedFactor: { shift: '-1', factor: [['1'], ['1']] } }), /positive shift/);
});

test('direct and triangular shifted factors both count every off-diagonal residual', () => {
  for (const [size, width] of [[4, 1], [8, 3], [8, 4], [12, 12], [24, 24]]) {
    const factor = Array.from({ length:size }, (_, i) =>
      Array.from({ length:width }, (_, k) => String((i + 2 * k) % 7 - 3)));
    const matrix = factor.map((row, i) => factor.map((other, j) =>
      String(row.reduce((total, x, k) => total + Number(x) * Number(other[k]), i === j ? 4 : 0))));
    const proof = planProof('positive-definite', { matrix, shiftedFactor:{ shift:'4', factor } });
    assert.deepEqual(verifyProof(proof).matrix, matrix);
    const invalid = structuredClone(proof);
    find(invalid, 'positive').witness.factor.at(-1).pop();
    assert.throws(() => verifyProof(invalid), rejected('INVALID_PROOF'));
    // One copy contributes 9 < 16, both contribute 18 > 16.
    const changed = proof.steps[0].witness;
    changed[0][1] = changed[1][0] = String(Number(changed[0][1]) + 3);
    assert.throws(() => verifyProof(proof), /outside the strict bound/);
  }
});

test('portable decoder rejects duplicate keys, alternate layout and oversized payloads', () => {
  const proof = planGram(signed);
  const text = encodeProof(proof);
  assert.throws(() => decodeProof(text.replace('  "conclusion":', '  "conclusion": "negative",\n  "conclusion":')), /canonical JSON/);
  assert.throws(() => decodeProof(JSON.stringify(proof)), /canonical JSON/);
  assert.throws(() => decodeProof(' '.repeat(1_048_577)), rejected('RESOURCE_LIMIT'));
  assert.throws(() => planGram({ ...signed, coefficient: '2/2' }), /not reduced/);
  assert.throws(() => planGram({ ...signed, coefficient: '1'.repeat(257) }), rejected('RESOURCE_LIMIT'));
});

test('verification rejects forward edges and unrelated steps', () => {
  const forward = planGram(signed);
  forward.steps.unshift(forward.steps.pop());
  assert.throws(() => verifyProof(forward), /missing, forward, or of the wrong type/);
  const unused = planGram(signed);
  unused.steps.unshift({ id: 'unused', rule: 'rationalScalar', premises: [], witness: '1' });
  assert.throws(() => verifyProof(unused), /unrelated/);
});

test('CLI replays a portable proof in a process with no planner files', t => {
  const dir = mkdtempSync(join(tmpdir(), 'encabulator-verifier-'));
  const runtime = [
    'exact.mjs', 'verify.mjs', 'cli.mjs', 'spectral-core.mjs', 'ldl-verifier.mjs', 'linear-program-rules.mjs',
    'finite-certificate-rules.mjs', 'stopping-tree-rules.mjs', 'positive-real-rules.mjs',
    'domains/positive-real.mjs', 'domains/filter-bernstein.mjs', 'domains/algebra.mjs', 'domains/certificates.mjs',
  ];
  mkdirSync(join(dir, 'domains'));
  t.after(() => {
    for (const name of [...runtime, 'proof.json', 'expected.json']) unlinkSync(join(dir, name));
    rmdirSync(join(dir, 'domains'));
    rmdirSync(dir);
  });
  for (const name of runtime) copyFileSync(new URL(`../${name}`, import.meta.url), join(dir, name));
  const proof = planGram(signed);
  writeFileSync(join(dir, 'proof.json'), encodeProof(proof));
  writeFileSync(join(dir, 'expected.json'), JSON.stringify(proof.statement));
  const result = spawnSync(process.execPath, ['cli.mjs', 'verify', 'proof.json', 'expected.json'], { cwd: dir, encoding: 'utf8' });
  assert.equal(result.status, 0, result.stderr);
  assert.deepEqual(JSON.parse(result.stdout), proof.statement);
  writeFileSync(join(dir, 'expected.json'), JSON.stringify({ ...proof.statement, quadraticValue: '-4' }));
  const wrong = spawnSync(process.execPath, ['cli.mjs', 'verify', 'proof.json', 'expected.json'], { cwd: dir, encoding: 'utf8' });
  assert.equal(wrong.status, 1);
  assert.match(wrong.stderr, /independently supplied statement/);
});
