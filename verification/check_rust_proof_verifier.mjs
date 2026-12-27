import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { mkdtempSync, readFileSync, renameSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { encodeCanonicalGoal } from '../companions/proof-runtime/admission.mjs';
import { planProof } from '../companions/proof-runtime/planner.mjs';
import { encodeProof } from '../companions/proof-runtime/verify.mjs';
import { observeArtifact, saveReplayedArtifact } from '../companions/proof-verifier/artifact.mjs';

const [target, module] = process.argv.slice(2);
assert.ok(target, 'expected the standalone verifier binary');
const binary = target === '--wasi' ? process.execPath : target;
const launcher = target === '--wasi' ? [fileURLToPath(new URL('../companions/proof-verifier/wasm.mjs', import.meta.url)), module] : [];
assert.ok(launcher.every(Boolean), 'expected the exact WebAssembly module');
const artifactPath = target === '--wasi' ? module : target;
const launcherPath = launcher[0];
const evidence = process.env.ENCABULATOR_VERIFIER_EVIDENCE;
const artifactBefore = evidence && await observeArtifact(artifactPath, launcherPath);
const oracle = fileURLToPath(new URL('check_proof_v1.py', import.meta.url));
const batchOracle = fileURLToPath(new URL('check_proof_v1_batch.py', import.meta.url));
const python = process.platform === 'win32' ? 'python' : 'python3';
const fixture = file => JSON.parse(readFileSync(new URL(`../companions/proof-runtime/examples/${file}.json`, import.meta.url), 'utf8'));
const run = args => {
  const result = spawnSync(binary, [...launcher, ...args], { encoding: 'utf8', timeout: 60_000 });
  if (result.error) throw result.error;
  assert.ok(result.stdout, result.stderr);
  return { code: result.status, value: JSON.parse(result.stdout) };
};
const hash = value => createHash('sha256').update(value).digest('hex');
const temporary = mkdtempSync(join(tmpdir(), 'encabulator-rust-proof-'));
const paths = ['proof', 'goal', 'policy'].map(name => join(temporary, `${name}.json`));
function verify(proof, goal, policy) {
  const values = [proof, goal, policy];
  paths.forEach((path, i) => writeFileSync(path, values[i]));
  return run(['verify', ...paths]);
}

try {
  const { code, value: policy } = run(['policy']);
  assert.equal(code, 0);
  const fullPolicy = encodeProof(policy);
  let verifierIdentity;
  let registryIdentity;
  let accepted = 0;
  let rejected = 0;
  const expectedResults = [];
  const smokeTested = new Set();

  function runOracle(args, expected, check) {
    for (const mode of [[], ['-O']]) {
      const result = spawnSync(python, ['-B', ...mode, ...args],
        { encoding: 'utf8', timeout: 60_000 });
      if (result.error) throw result.error;
      assert.equal(result.status, expected, result.stderr);
      check(result);
    }
  }

  function queueOracle(expected, goal) {
    if (target === '--wasi') return;
    // Keep positive and wrong-goal checks of the public one-shot CLI in both modes.
    if (!smokeTested.has(expected)) {
      runOracle([oracle, ...paths.slice(0, 2)], expected, result => {
        if (expected === 0) assert.equal(result.stdout, goal);
        else assert.match(result.stderr, /^proof-v1 replay failed: independently supplied goal differs/);
      });
      smokeTested.add(expected);
    }
    // Preserve the actual bytes read by Rust, including malformed JSON and trailing LF controls.
    const index = expectedResults.length;
    renameSync(paths[0], join(temporary, `${index}.proof`));
    renameSync(paths[1], join(temporary, `${index}.goal`));
    expectedResults.push(expected === 0 ? goal : null);
  }

  function established(proof, goal, appliedPolicy = fullPolicy) {
    const proofSource = encodeProof(proof);
    const goalSource = encodeProof(goal);
    const { code, value } = verify(proofSource, goalSource, appliedPolicy);
    assert.equal(code, 0, JSON.stringify(value));
    assert.equal(value.status, 'established');
    assert.deepEqual(value.statement, goal);
    assert.deepEqual(value.usedAssumptions, []);
    assert.equal(value.proofSha256, hash(proofSource));
    assert.equal(value.goalSha256, hash(goalSource));
    assert.equal(value.policySha256, hash(appliedPolicy));
    assert.match(value.registrySha256, /^[a-f0-9]{64}$/);
    assert.match(value.verifierSourceSha256, /^[a-f0-9]{64}$/);
    assert.ok(value.work > 0);
    verifierIdentity ??= value.verifierSourceSha256;
    registryIdentity ??= value.registrySha256;
    assert.equal(value.verifierSourceSha256, verifierIdentity);
    assert.equal(value.registrySha256, registryIdentity);
    queueOracle(0, goalSource);
    accepted++;
    return value;
  }

  for (const kind of ['affine-quadratic', 'signed-gram', 'positive-definite', 'spectral-core-shift', 'linear-program',
    'linear-inconsistency', 'sum-of-squares']) {
    established(planProof(kind, fixture(`${kind}.input`)), fixture(`${kind}.goal`));
  }
  const positive = fixture('positive-definite.input');
  established(planProof('positive-definite', { matrix: positive.matrix }), fixture('positive-definite.goal'));

  const manual = (problem, certificate, type) => {
    const statement = { type, problem };
    return [{
      format: 'riemann-encabulator/proof-v1', conclusion: 'result', statement,
      steps: [
        { id: 'problem', rule: 'linearProgramProblem', premises: [], witness: problem },
        { id: 'result', rule: 'linearProgramCertificate', premises: ['problem'], witness: certificate },
      ],
    }, statement];
  };
  established(...manual({ objective: ['0'], constraints: [['1']], rhs: ['-1'] },
    { kind: 'infeasible', dual: ['1'] }, 'linearProgramInfeasible'));
  established(...manual({ objective: ['-1'], constraints: [], rhs: [] },
    { kind: 'unbounded', primal: ['0'], ray: ['1'] }, 'linearProgramUnbounded'));

  const n = '9'.repeat(256);
  const problem = { hessian: [[n]], linear: ['0'], constraints: [['1']], rhs: [n] };
  const numerator = String(BigInt(n) ** 3n);
  established(planProof('affine-quadratic', problem),
    { type: 'uniqueGlobalMinimum', problem, point: [n], value: `${numerator}/2` });

  const certificate = (factRule, fact, resultRule, witness, statement) => ({
    format: 'riemann-encabulator/proof-v1', conclusion: 'result', statement,
    steps: [
      { id: 'input', rule: factRule, premises: [], witness: fact },
      { id: 'result', rule: resultRule, premises: ['input'], witness },
    ],
  });
  const system = { variables: 1, matrix: [['1'], ['1']], rhs: ['1', '2'] };
  const inconsistent = { type: 'linearSystemInconsistent', system };
  const leftWitness = certificate('rationalLinearSystem', system, 'linearInconsistency', { left: ['1', '-1'] }, inconsistent);
  established(leftWitness, inconsistent);
  established(planProof('linear-inconsistency', { system }), inconsistent);
  const polynomial = { type: 'polynomialNonnegative', coefficients: ['1', '-2', '5'] };
  const sos = certificate('rationalPolynomial', polynomial.coefficients, 'sumOfSquares',
    { squares: [['-1', '1'], ['0', '2']] }, polynomial);
  established(sos, polynomial);
  const noVariables = { variables: 0, matrix: [[]], rhs: ['-1'] };
  const vacuous = { type: 'linearSystemInconsistent', system: noVariables };
  established(certificate('rationalLinearSystem', noVariables, 'linearInconsistency', { left: ['1'] }, vacuous), vacuous);
  const shell = [['0', '1'], ['1', '0']];
  const shellGoal = { type: 'notPositiveSemidefinite', matrix: shell, witness: ['-1', '1'], quadraticValue: '-2' };
  const schur = certificate('rationalSymmetricMatrix', shell, 'singularSchurWitness',
    { predecessorLdl: { lower: [['1']], diagonal: ['0'] }, kernel: ['1'], scale: '-1' }, shellGoal);
  established(schur, shellGoal);
  established(planProof('singular-schur', { matrix: shell, witness: schur.steps[1].witness }), shellGoal);
  established(planProof('singular-schur', { matrix: shell }),
    { ...shellGoal, witness: ['-1/2', '1'], quadraticValue: '-1' });
  const scaled = -(BigInt(n) ** 2n);
  const wideShellGoal = { ...shellGoal, witness: [String(scaled), '1'], quadraticValue: String(2n * scaled) };
  established(certificate('rationalSymmetricMatrix', shell, 'singularSchurWitness',
    { predecessorLdl: { lower: [['1']], diagonal: ['0'] }, kernel: [n], scale: '-' + n }, wideShellGoal), wideShellGoal);

  const nodes = [{ kind: 'fork', cost: '5', left: 1, right: 2 }, { kind: 'leaf', cost: '2' }, { kind: 'leaf', cost: '3' }];
  const coverProblem = { nodes, delay: 1, limit: '3' };
  const coverGoal = { type: 'stoppingCoverExists', problem: coverProblem };
  const cover = certificate('stoppingTreeProblem', coverProblem, 'stoppingCover', { cover: [1, 2] }, coverGoal);
  established(cover, coverGoal);
  established(planProof('stopping-cover', { problem: coverProblem, witness: { cover: [1, 2] } }), coverGoal);
  established(planProof('stopping-cover', { problem: coverProblem }), coverGoal);
  const pathProblem = { nodes, delay: 1, limit: '2' };
  const pathGoal = { type: 'strictHighPathExists', problem: pathProblem };
  const path = certificate('stoppingTreeProblem', pathProblem, 'strictHighPath', { path: [0, 2] }, pathGoal);
  established(path, pathGoal);
  established(planProof('strict-high-path', { problem: pathProblem, witness: { path: [0, 2] } }), pathGoal);
  established(planProof('strict-high-path', { problem: pathProblem }), pathGoal);

  const signed = planProof('signed-gram', fixture('signed-gram.input'));
  const goal = encodeCanonicalGoal(fixture('signed-gram.goal'));
  const proof = encodeProof(signed);
  const inspect = (source, policySource = fullPolicy) => {
    writeFileSync(paths[0], source);
    writeFileSync(paths[2], policySource);
    return run(['inspect', paths[0], paths[2]]);
  };
  const inspected = inspect(proof);
  assert.equal(inspected.code, 0);
  assert.deepEqual(inspected.value, {
    format: 'riemann-encabulator/proof-inspection-v1', status: 'inspected',
    proofSha256: hash(proof), policySha256: hash(fullPolicy),
    graph: {
      conclusion: signed.conclusion, declaredStatement: signed.statement,
      steps: signed.steps.map(({ id, rule, premises }) => ({ id, rule, premises })),
    },
  });
  const badTopology = structuredClone(signed);
  badTopology.steps.at(-1).premises[0] = badTopology.conclusion;
  assert.equal(inspect(encodeProof(badTopology)).value.status, 'invalid_input');
  assert.equal(inspect(proof + '\n').value.status, 'invalid_input');
  assert.equal(inspect(proof, encodeProof({ ...policy, allowedRules: [] })).value.status, 'rejected');
  const shortPolicy = encodeProof({ ...policy, limits: { ...policy.limits, maxSteps: 1 } });
  assert.equal(inspect(proof, shortPolicy).value.status, 'resource_limit');
  const reject = (candidate, goalSource, limits, status, oracleCheck = limits === fullPolicy) => {
    const result = verify(candidate, goalSource, limits);
    assert.equal(result.code, 1, JSON.stringify(result.value));
    assert.equal(result.value.status, status, JSON.stringify(result.value));
    if (oracleCheck) queueOracle(1, goalSource);
    rejected++;
  };
  const wrongGoal = fixture('signed-gram.goal');
  wrongGoal.quadraticValue = '-1';
  reject(proof, encodeCanonicalGoal(wrongGoal), fullPolicy, 'rejected');
  reject(proof.replace('"conclusion":', '"conclusion": "replaced",\n  "conclusion":'), goal, fullPolicy, 'invalid_input');
  reject(proof + '\n', goal, fullPolicy, 'invalid_input');
  reject(encodeProof({ ...signed, format: 'other-proof' }), goal, fullPolicy, 'unsupported');
  reject(proof, goal, encodeProof({ ...policy, allowedRules: policy.allowedRules.filter(rule => rule !== 'negativeQuadraticForm') }), 'rejected');
  reject(proof, goal, encodeProof({ ...policy, limits: { ...policy.limits, maxWork: 1 } }), 'resource_limit');
  reject(proof, goal, encodeProof({ ...policy, limits: { ...policy.limits, maxSteps: 1 } }), 'resource_limit');

  // Count wire values independently. Object keys and UTF-8 bytes have separate budgets.
  const shape = (value, depth = 0) => {
    const result = { nodes: 1, depth };
    for (const child of Object.values(value !== null && typeof value === 'object' ? value : {})) {
      const nested = shape(child, depth + 1);
      result.nodes += nested.nodes;
      result.depth = Math.max(result.depth, nested.depth);
    }
    return result;
  };
  const geometry = [shape(signed), shape(JSON.parse(goal))];
  const exactLimits = {
    maxNodes: Math.max(...geometry.map(x => x.nodes)),
    maxDepth: Math.max(...geometry.map(x => x.depth)),
    maxWireBytes: Math.max(Buffer.byteLength(proof), Buffer.byteLength(goal)),
  };
  const bounded = limits => encodeProof({ ...policy, limits: { ...policy.limits, ...limits } });
  assert.equal(verify(proof, goal, bounded(exactLimits)).code, 0);
  for (const [name, value] of Object.entries(exactLimits)) {
    reject(proof, goal, bounded({ [name]: value - 1 }), 'resource_limit');
  }
  // Crossing the policy depth stops decoding before the generic parser recursion ceiling.
  const nested = '['.repeat(150) + 'null' + ']'.repeat(150);
  const deep = verify(nested, goal, fullPolicy);
  assert.equal(deep.code, 1);
  assert.equal(deep.value.status, 'resource_limit');
  assert.equal(deep.value.phase, 'proof');
  const oversized = ' '.repeat(policy.limits.maxWireBytes + 1);
  for (const [index, phase] of ['proof', 'goal', 'policy'].entries()) {
    const inputs = [proof, goal, fullPolicy];
    inputs[index] = oversized;
    const result = verify(...inputs);
    assert.equal(result.code, 1);
    assert.equal(result.value.status, 'resource_limit');
    assert.equal(result.value.phase, phase);
  }

  const coordinate = planProof('signed-gram', { left: ['0', '1'], right: ['0', '-2'], coefficient: '3' });
  const retained = { type: 'notPositiveSemidefinite', matrix: [['0', '0'], ['0', '-9']],
    witness: ['0', '1'], quadraticValue: '-9' };
  established(coordinate, retained);
  reject(encodeProof(coordinate), encodeProof({ ...retained, witness: ['1', '0'] }), fullPolicy, 'rejected');
  const disabled = { ...policy, allowedRules: policy.allowedRules.filter(r => r !== 'negativeGramCoordinate') };
  assert.equal(verify(encodeProof(coordinate), encodeProof(retained), encodeProof(disabled)).value.status, 'rejected');
  const zeroEnergy = structuredClone(coordinate);
  zeroEnergy.steps.find(x => x.id === 'right').witness = ['0', '1'];
  zeroEnergy.steps.find(x => x.id === 'block').witness.matrix[1][1] = '0';
  reject(encodeProof(zeroEnergy), encodeProof(retained), fullPolicy, 'rejected');
  const tampered = structuredClone(signed);
  tampered.steps.find(step => step.rule === 'explicitGramWitness').witness.gramDeterminant = '0';
  assert.equal(inspect(encodeProof(tampered)).value.status, 'inspected');
  reject(encodeProof(tampered), goal, fullPolicy, 'rejected');
  const incompleteKernel = planProof('affine-quadratic', fixture('affine-quadratic.input'));
  incompleteKernel.steps.find(step => step.rule === 'kernelBasis').witness = {
    columns: [], constraintRows: [0, 1], constraintColumns: [0, 1], basisRows: [],
  };
  reject(encodeProof(incompleteKernel), encodeProof(fixture('affine-quadratic.goal')),
    fullPolicy, 'rejected');
  const unrelated = structuredClone(signed);
  unrelated.steps.unshift({ id: 'unused', rule: 'rationalScalar', premises: [], witness: '1' });
  reject(encodeProof(unrelated), goal, fullPolicy, 'rejected');
  const invalidLeft = structuredClone(leftWitness);
  invalidLeft.steps[1].witness.left = ['1', '1'];
  reject(encodeProof(invalidLeft), encodeProof(inconsistent), fullPolicy, 'rejected');
  const incompleteSos = structuredClone(sos);
  incompleteSos.steps[1].witness.squares.pop();
  reject(encodeProof(incompleteSos), encodeProof(polynomial), fullPolicy, 'rejected');
  reject(encodeProof(sos), encodeProof({ ...polynomial, coefficients: ['1', '-2', '5', '0'] }),
    fullPolicy, 'invalid_input');
  const forgedSchur = structuredClone(schur);
  forgedSchur.steps[1].witness.predecessorLdl.diagonal = ['1'];
  reject(encodeProof(forgedSchur), encodeProof(shellGoal), fullPolicy, 'rejected');
  const missingLeaf = structuredClone(cover);
  missingLeaf.steps[1].witness.cover = [1];
  reject(encodeProof(missingLeaf), encodeProof(coverGoal), fullPolicy, 'rejected');
  const thresholdEquality = structuredClone(path);
  thresholdEquality.steps[1].witness.path = [0, 1];
  reject(encodeProof(thresholdEquality), encodeProof(pathGoal), fullPolicy, 'rejected');
  // Filters require explicit caller authorization. Policy refusals and reduced
  // budgets are distinct from a mathematically false proof in the Fraction oracle.
  const allowedRules = ['positiveRealFilterOptimum', 'positiveRealFilterProblem'];
  const filterPolicy = encodeProof({ ...policy, allowedRules });
  assert.equal(policy.allowedRules.length, 29);
  assert(!policy.allowedRules.some(rule => allowedRules.includes(rule)));
  const withLimit = limits => encodeProof({ ...policy, allowedRules, limits: { ...policy.limits, ...limits } });
  function filterCase(problem, value, witness) {
    // Bind a goal to the caller's problem, before packaging the proposed certificate.
    const expected = { type: 'positiveRealFilterOptimum', problemSha256: hash(encodeProof(problem)), value };
    const proposed = {
      format: 'riemann-encabulator/proof-v1', conclusion: 'Q', statement: expected, steps: [
        { id: 'P', rule: 'positiveRealFilterProblem', premises: [], witness: problem },
        { id: 'Q', rule: 'positiveRealFilterOptimum', premises: ['P'], witness: { ...witness, value } },
      ],
    };
    return { expected, proposed };
  }

  // At degree d-1 the two corner terms of the shifted Toeplitz matrix
  // form one singular block. A single polynomial attains the common bound.
  function endpoint(rows, columns, width) {
    const rowMajor = Array(rows * columns).fill('0');
    const plus = [], minus = [];
    for (let i = 0; i < width; i++) {
      const j = rows - width + i;
      rowMajor[i * columns] = '2';
      rowMajor[j * columns] = '-2';
      rowMajor[(i + 1) * columns - 1] = '1';
      rowMajor[(j + 1) * columns - 1] = '1';
      plus.push([i, '1']);
      minus.push([j, '1']);
    }
    const a = Array(columns).fill('0');
    a[0] = '1';
    a[columns - 1] = '-1';
    return filterCase({ kind: 'positiveRealHingeV1', rows, columns, signs: ['-1', '1'], rowMajor },
      String(width), { sign: '1', boundary: 'l1', a, lower: [{ sign: '-1', box: minus }, { sign: '1', box: plus }] });
  }
  const tie = endpoint(2, 2, 1);
  const tieSource = encodeProof(tie.proposed), tieGoal = encodeProof(tie.expected);
  assert.equal(tie.expected.problemSha256, '47cd74f5023c28b8b23cc49a2b638c63d58c5cf6ba00239d5e3b49a5e3d76143');
  const filterReceipt = established(tie.proposed, tie.expected, filterPolicy);
  assert.equal(filterReceipt.registrySha256, '99552a12358002287934ab1f3f1abfcaf88c82997f639ee4251e4adda40c3856');
  assert.equal(filterReceipt.work, 47);
  assert.equal(inspect(tieSource, filterPolicy).value.status, 'inspected');
  reject(tieSource, tieGoal, fullPolicy, 'rejected', false);
  for (const rule of allowedRules) {
    reject(tieSource, tieGoal, encodeProof({ ...policy, allowedRules: [rule] }), 'rejected');
  }
  reject(tieSource, encodeProof({ ...tie.expected, value: '2' }), filterPolicy, 'rejected', true);
  reject(tieSource, withGoalHash('0'.repeat(64)), filterPolicy, 'rejected', true);
  function withGoalHash(problemSha256) {
    return encodeProof({ ...tie.expected, problemSha256 });
  }
  const damage = (edit, status = 'rejected') => {
    const packet = structuredClone(tie.proposed);
    edit(packet.steps[0].witness, packet.steps[1].witness);
    reject(encodeProof(packet), tieGoal, filterPolicy, status, true);
  };
  damage(p => { p.signs[0] = -1; }, 'invalid_input');
  damage(p => { p.rowMajor.reverse(); });
  damage((_, q) => q.lower.pop());
  damage((_, q) => { q.lower[1].box = [[0, '1/2']]; });
  damage((_, q) => { q.lower[0].box.push([1, '1']); }, 'invalid_input');
  damage((_, q) => { q.a[1] = '-2'; });
  const strict = filterCase({
    kind: 'positiveRealHingeV1', rows: 1, columns: 3, signs: ['-1'], rowMajor: ['-1', '0', '0'],
  }, '1', { a: ['1', '1', '1/2'], sign: '-1', boundary: 'chebyshev', lower: [{ sign: '-1', box: [[0, '1']] }] });
  established(strict.proposed, strict.expected, filterPolicy);

  // Deterministic public fixture. It has 45,056 coordinates, with the last
  // row participating in the lower bound. No private research input needed.
  const large = endpoint(4096, 11, 64);
  const largeReceipt = established(large.proposed, large.expected, filterPolicy);
  const largeSource = encodeProof(large.proposed), largeGoal = encodeProof(large.expected);
  const ceiling = withLimit({ maxWork: largeReceipt.work, maxDimension: 11 });
  assert.equal(verify(largeSource, largeGoal, ceiling).value.status, 'established');
  reject(largeSource, largeGoal, withLimit({ maxWork: largeReceipt.work - 1 }), 'resource_limit');
  reject(largeSource, largeGoal, withLimit({ maxDimension: 10 }), 'resource_limit');
  large.proposed.steps[1].witness.lower[0].box.pop();
  reject(encodeProof(large.proposed), largeGoal, filterPolicy, 'rejected', true);
  // Policy version 2 (issue #52, U4): the native and WASI commands emit the same bytes,
  // which equal the stored packet policy; the wide packet is established under it and
  // refused under version 1.
  const linear = spawnSync(binary, [...launcher, 'linear-policy'], { encoding: 'utf8', timeout: 60_000 });
  assert.equal(linear.status, 0, linear.stderr);
  const packet = name => readFileSync(new URL(`../qa/integration/beilinson-soule/obstruction-d5/${name}.json`, import.meta.url), 'utf8');
  assert.equal(linear.stdout, packet('policy'), 'linear-policy differs from the stored version 2 policy bytes');
  assert.equal(verify(packet('proof'), packet('goal'), linear.stdout).value.status, 'established');
  assert.equal(verify(packet('proof'), packet('goal'), fullPolicy).value.status, 'resource_limit');
  const independent = expectedResults.length;
  if (target !== '--wasi') {
    assert.equal(smokeTested.size, 2);
    runOracle([batchOracle, temporary, String(independent), '--allow-filter'], 0, result => {
      assert.deepEqual(JSON.parse(result.stdout), expectedResults);
    });
  }
  process.stdout.write(`Rust replay verified ${accepted} portable proofs and rejected ${rejected} negative controls.\n`);
  if (independent) process.stdout.write(`Independent Fraction replay agreed on ${independent} cases in both Python modes.\n`);
  if (evidence) {
    await saveReplayedArtifact(evidence, artifactPath, launcherPath, artifactBefore, verifierIdentity, registryIdentity);
  }
} finally {
  rmSync(temporary, { recursive: true, force: true });
}
