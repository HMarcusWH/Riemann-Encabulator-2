import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { isDeepStrictEqual } from 'node:util';
import { planProof } from '../companions/proof-runtime/planner.mjs';
import { PROVIDER_FORMAT, replayProviders } from '../companions/proof-runtime/providers.mjs';
import { encodeProof } from '../companions/proof-runtime/verify.mjs';

const script = fileURLToPath(import.meta.url);
const digest = value => createHash('sha256').update(value).digest('hex');
const wire = value => Buffer.from(encodeProof(value), 'utf8');
const statementFormat = 'riemann-encabulator/proof-v1';
const limits = { maxWireBytes: 16_384, maxDepth: 12, maxNodes: 1_024, maxSteps: 8,
  maxDimension: 2, maxInputDigits: 4, maxComponentBits: 128, maxWork: 10_000 };
const allowedRules = ['affineFeasibility', 'explicitGramWitness', 'kernelBasis',
  'negativeGramCoordinate', 'negativeQuadraticForm', 'positiveOnKernel', 'quadraticProblem', 'rationalScalar',
  'rationalVector', 'signedGramBlock', 'stationaryOnKernel', 'uniqueGlobalMinimum'];
const policy = { format: 'riemann-encabulator/rust-proof-policy-v1', allowedAssumptions: [],
  allowedRules, limits };
const timeoutMs = 10_000;
const routes = ['direct', 'manual', 'planner', 'provider'];

// These targets are externally supplied to every route. No constructor generates them.
const gram = { left: ['1', '1'], right: ['2', '0'], coefficient: '3' };
const gramGoal = { type: 'notPositiveSemidefinite', matrix: [['-9', '3'], ['3', '3']],
  witness: ['2', '-2'], quadraticValue: '-48' };
const affine = { hessian: [['4', '2'], ['2', '2']], linear: ['0', '-2'],
  constraints: [['1', '1'], ['2', '2']], rhs: ['3', '6'] };
const affineGoal = { type: 'uniqueGlobalMinimum', problem: affine, point: ['-1', '4'], value: '2' };
const parallel = { left: ['1', '1'], right: ['2', '2'], coefficient: '3' };
const parallelGoal = { type: 'notPositiveSemidefinite', matrix: [['-9', '-9'], ['-9', '-9']],
  witness: ['1', '0'], quadraticValue: '-9' };

// Route verdicts are fixed in the corpus before any timings are collected.
const common = expected => Object.fromEntries(routes.map(route => [route, expected]));
const corpus = [
  { id: 'independent-gram', kind: 'signed-gram', input: gram, goal: gramGoal, expected: common('established') },
  { id: 'redundant-affine', kind: 'affine-quadratic', input: affine, goal: affineGoal, expected: common('established') },
  { id: 'wrong-gram-value', kind: 'signed-gram', input: gram,
    goal: { ...gramGoal, quadraticValue: '-47' }, expected: common('rejected') },
  { id: 'wrong-affine-value', kind: 'affine-quadratic', input: affine,
    goal: { ...affineGoal, value: '3' }, expected: common('rejected') },
  { id: 'parallel-gram-frontier', kind: 'signed-gram', input: parallel, goal: parallelGoal,
    expected: common('established') },
  { id: 'one-unit-replay-budget', kind: 'affine-quadratic', input: affine, goal: affineGoal, maxWork: 1,
    expected: { ...common('resource_limit'), direct: 'established' } },
];

const ints = vector => vector.map(BigInt);
const dot = (a, b) => a.reduce((total, entry, i) => total + entry * b[i], 0n);
function checkDirect({ kind, input, goal }) {
  if (kind === 'signed-gram') {
    const u = ints(input.left), v = ints(input.right), c = BigInt(input.coefficient);
    const matrix = u.map((x, i) => u.map((y, j) => c * (x * y - v[i] * v[j])));
    const w = ints(goal.witness);
    const energy = dot(w, matrix.map(row => dot(row, w)));
    return goal.type === 'notPositiveSemidefinite' && isDeepStrictEqual(matrix.map(row => row.map(String)), goal.matrix)
      && energy < 0n && String(energy) === goal.quadraticValue;
  }
  // The benchmark's 2D feasible set is a line. Test feasibility, curvature
  // and first derivative along its full tangent, and the original objective.
  const [a, b] = ints(input.constraints[0]);
  const rows = input.constraints.map(ints), hessian = input.hessian.map(ints);
  const x = ints(goal.point), c = ints(input.linear), tangent = [b, -a];
  const hx = hessian.map(row => dot(row, x));
  return goal.type === 'uniqueGlobalMinimum' && isDeepStrictEqual(input, goal.problem)
    && (a !== 0n || b !== 0n) && rows.every((row, i) => dot(row, x) === BigInt(input.rhs[i]) && dot(row, tangent) === 0n)
    && hessian[0][1] === hessian[1][0] && dot(tangent, hessian.map(row => dot(row, tangent))) > 0n
    && dot(tangent, hx) + dot(tangent, c) === 0n && dot(x, hx) + 2n * dot(c, x) === 2n * BigInt(goal.value);
}

const step = (id, rule, witness, ...premises) => ({ id, rule, witness, premises });
function manualProof(input) {
  let steps, statement;
  if (isDeepStrictEqual(input, gram)) {
    const matrix = [['-9', '3'], ['3', '3']], witness = ['2', '-2'];
    steps = [
      step('u', 'rationalVector', ['1', '1']), step('v', 'rationalVector', ['2', '0']),
      step('c', 'rationalScalar', '3'), step('form', 'signedGramBlock', { matrix }, 'u', 'v', 'c'),
      step('orthogonal', 'explicitGramWitness', { gramDeterminant: '4', vector: witness }, 'form'),
      step('root', 'negativeQuadraticForm', null, 'form', 'orthogonal'),
    ];
    statement = { type: 'notPositiveSemidefinite', matrix, witness, quadraticValue: '-48' };
  } else if (isDeepStrictEqual(input, parallel)) {
    const matrix = [['-9', '-9'], ['-9', '-9']];
    steps = [
      step('u', 'rationalVector', ['1', '1']), step('v', 'rationalVector', ['2', '2']),
      step('c', 'rationalScalar', '3'), step('form', 'signedGramBlock', { matrix }, 'u', 'v', 'c'),
      step('root', 'negativeGramCoordinate', null, 'form'),
    ];
    statement = { type: 'notPositiveSemidefinite', matrix, witness: ['1', '0'], quadraticValue: '-9' };
  } else if (isDeepStrictEqual(input, affine)) {
    const point = ['-1', '4'];
    steps = [
      step('data', 'quadraticProblem', input), step('point', 'affineFeasibility', { point }, 'data'),
      step('tangent', 'kernelBasis', { columns: [['2', '-2']], constraintRows: [1],
        constraintColumns: [1], basisRows: [0] }, 'data'),
      step('curvature', 'positiveOnKernel', { lower: [['1']], diagonal: ['8'] }, 'tangent'),
      step('critical', 'stationaryOnKernel', null, 'point', 'tangent'),
      step('root', 'uniqueGlobalMinimum', null, 'point', 'curvature', 'critical'),
    ];
    statement = { type: 'uniqueGlobalMinimum', problem: input, point, value: '2' };
  } else {
    return null;
  }
  return { format: statementFormat, steps, conclusion: 'root', statement };
}

// Pre-existing producer artifacts are indexed by their original input. The
// consumer must replay them against the external target, including wrong targets.
const bank = new Map([gram, affine, parallel].map(input => {
  const proof = manualProof(input);
  const proofBytes = wire(proof), goalBytes = wire(proof.statement);
  const id = 'cached';
  return [digest(wire(input)), { proof,
    manifest: { format: PROVIDER_FORMAT, root: id,
      providers: [{ id, proofSha256: digest(proofBytes), goalSha256: digest(goalBytes), requires: [] }] },
    artifacts: [{ id, proofBytes, goalBytes }] }];
}));

function build(route, item) {
  if (route === 'direct') return { status: checkDirect(item) ? 'established' : 'rejected' };
  if (route === 'provider') {
    const cached = bank.get(digest(wire(item.input)));
    if (!cached) return { status: 'unresolved', reason: 'no pinned provider for input' };
    const checked = replayProviders(wire(item.goal), cached.manifest, cached.artifacts,
      { maxReplays: 1, maxWireBytes: 3 * limits.maxWireBytes });
    if (checked.status !== 'established') return { status: checked.status, reason: checked.code };
    return { proof: cached.proof };
  }
  if (route === 'manual') {
    const proof = manualProof(item.input);
    return proof ? { proof } : { status: 'unresolved', reason: 'no hand-authored DAG' };
  }
  assert.equal(route, 'planner');
  try {
    return { proof: planProof(item.kind, item.input) };
  } catch (error) {
    if (error.code !== 'NO_CERTIFICATE') throw error;
    return { status: 'unresolved', reason: error.code };
  }
}

function execute(command, args) {
  const result = spawnSync(command, args, { timeout: timeoutMs, maxBuffer: 256 * 1024, encoding: 'utf8' });
  if (result.error) {
    if (result.error.code === 'ETIMEDOUT') return { status: 'resource_limit', reason: 'wall clock timeout' };
    throw result.error;
  }
  assert.ok(result.status === 0 || result.status === 1, result.stderr || String(result.status));
  return { code: result.status, ...JSON.parse(result.stdout) };
}

function graphSize(proof) {
  const sizes = new Map();
  for (const { id, premises } of proof.steps) {
    sizes.set(id, 1 + premises.reduce((sum, parent) => sum + sizes.get(parent), 0));
  }
  return { steps: sizes.size, premiseEdges: proof.steps.reduce((sum, s) => sum + s.premises.length, 0),
    expandedSteps: sizes.get(proof.conclusion) };
}

function benchmark(binary) {
  const rows = [], directory = mkdtempSync(join(tmpdir(), 'encab-compare-'));
  const target = join(directory, 'goal.json'), settings = join(directory, 'policy.json'), candidate = join(directory, 'proof.json');
  try {
    for (const item of corpus) {
      const goalBytes = wire(item.goal);
      const frozenPolicy = { ...policy, limits: { ...limits, maxWork: item.maxWork ?? limits.maxWork } };
      const policyBytes = wire(frozenPolicy);
      writeFileSync(target, goalBytes);
      writeFileSync(settings, policyBytes);
      for (const route of routes) {
        const row = { case: item.id, route, inputSha256: digest(wire(item.input)),
          goalSha256: digest(goalBytes), policySha256: digest(policyBytes), maxVerifierWork: frozenPolicy.limits.maxWork };
        const built = execute(process.execPath, [script, '--worker', route, item.id]);
        row.constructionMs = built.elapsedMs ?? null;
        row.workerPeakKiB = built.peakKiB ?? null;
        if (built.proof) {
          const bytes = wire(built.proof);
          Object.assign(row, graphSize(built.proof), { proofBytes: bytes.length, proofSha256: digest(bytes) });
          writeFileSync(candidate, bytes);
          const start = performance.now();
          const receipt = execute(binary, ['verify', candidate, target, settings]);
          row.verificationMs = performance.now() - start;
          row.status = receipt.status;
          row.phase = 'native-replay';
          if (receipt.status === 'established') {
            assert.equal(receipt.code, 0);
            assert.equal(receipt.goalSha256, row.goalSha256);
            assert.equal(receipt.policySha256, row.policySha256);
            assert.equal(receipt.proofSha256, row.proofSha256);
            assert.deepEqual(receipt.statement, item.goal);
            assert.deepEqual(receipt.usedAssumptions, []);
            row.verifierWork = receipt.work;
            row.registrySha256 = receipt.registrySha256;
            row.verifierSourceSha256 = receipt.verifierSourceSha256;
          } else {
            row.reason = receipt.message ?? receipt.reason;
            if (item.id === 'one-unit-replay-budget') {
              assert.equal(receipt.code, 1, 'expected verifier work exhaustion');
              assert.equal(receipt.status, 'resource_limit');
              assert.match(row.reason, /aggregate verification budget|work/i);
            }
          }
        } else {
          row.status = built.status;
          row.phase = route === 'direct' ? 'direct-check' : 'construction';
          assert.ok(route === 'direct' || row.status !== 'established', 'a portable route must supply a proof');
          if (built.reason) row.reason = built.reason;
        }
        row.expected = item.expected[route];
        rows.push(row);
      }
    }
  } finally {
    rmSync(directory, { recursive: true, force: true });
  }
  const byRoute = Object.fromEntries(routes.map(route => {
    const selected = rows.filter(row => row.route === route);
    const count = status => selected.filter(row => row.status === status).length;
    return [route, { attempted: selected.length, established: count('established'), rejected: count('rejected'),
      unresolved: count('unresolved'), resourceLimited: count('resource_limit'),
      wrongAccepts: selected.filter(row => row.status === 'established' && row.expected === 'rejected').length,
      unexpectedFailures: selected.filter(row => row.expected === 'established' && row.status !== 'established').length }];
  }));
  const report = { format: 'encabulator-pc06-comparison-v1', cases: corpus.length, attempts: rows.length, byRoute,
    construction: { maxAttempts: 1, timeoutMs }, verification: { policy, timeoutMs }, rows };
  process.stdout.write(JSON.stringify(report, null, 2) + '\n');
  assert.equal(rows.length, corpus.length * routes.length);
  for (const row of rows) assert.equal(row.status, row.expected, row.case + '/' + row.route);
}

const [, , command, route, id] = process.argv;
if (command === '--worker') {
  const item = corpus.find(row => row.id === id);
  assert.ok(item && routes.includes(route));
  const start = performance.now();
  const result = build(route, item);
  process.stdout.write(JSON.stringify({ ...result, elapsedMs: performance.now() - start,
    peakKiB: process.resourceUsage().maxRSS }));
} else {
  assert.ok(command && !route, 'usage: node verification/compare_proof_construction.mjs <native-verifier-binary>');
  benchmark(resolve(command));
}
