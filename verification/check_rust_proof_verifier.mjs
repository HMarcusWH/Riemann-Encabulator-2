import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { encodeCanonicalGoal } from '../companions/proof-runtime/admission.mjs';
import { planProof } from '../companions/proof-runtime/planner.mjs';
import { encodeProof } from '../companions/proof-runtime/verify.mjs';

const binary = process.argv[2];
assert.ok(binary, 'expected the standalone verifier binary');
const fixture = file => JSON.parse(readFileSync(new URL(`../companions/proof-runtime/examples/${file}.json`, import.meta.url), 'utf8'));
const run = args => {
  const result = spawnSync(binary, args, { encoding: 'utf8', timeout: 60_000 });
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

  function established(proof, goal) {
    const proofSource = encodeProof(proof);
    const goalSource = encodeCanonicalGoal(goal);
    const { code, value } = verify(proofSource, goalSource, fullPolicy);
    assert.equal(code, 0, JSON.stringify(value));
    assert.equal(value.status, 'established');
    assert.deepEqual(value.statement, goal);
    assert.deepEqual(value.usedAssumptions, []);
    assert.equal(value.proofSha256, hash(proofSource));
    assert.equal(value.goalSha256, hash(goalSource));
    assert.equal(value.policySha256, hash(fullPolicy));
    assert.match(value.registrySha256, /^[a-f0-9]{64}$/);
    assert.match(value.verifierSourceSha256, /^[a-f0-9]{64}$/);
    assert.ok(value.work > 0);
    verifierIdentity ??= value.verifierSourceSha256;
    registryIdentity ??= value.registrySha256;
    assert.equal(value.verifierSourceSha256, verifierIdentity);
    assert.equal(value.registrySha256, registryIdentity);
  }

  for (const kind of ['affine-quadratic', 'signed-gram', 'positive-definite', 'spectral-core-shift', 'linear-program']) {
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

  const signed = planProof('signed-gram', fixture('signed-gram.input'));
  const goal = encodeCanonicalGoal(fixture('signed-gram.goal'));
  const proof = encodeProof(signed);
  const reject = (candidate, target, limits, status) => {
    const result = verify(candidate, target, limits);
    assert.equal(result.code, 1, JSON.stringify(result.value));
    assert.equal(result.value.status, status, JSON.stringify(result.value));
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

  const tampered = structuredClone(signed);
  tampered.steps.find(step => step.rule === 'explicitGramWitness').witness.gramDeterminant = '0';
  reject(encodeProof(tampered), goal, fullPolicy, 'rejected');
  const unrelated = structuredClone(signed);
  unrelated.steps.unshift({ id: 'unused', rule: 'rationalScalar', premises: [], witness: '1' });
  reject(encodeProof(unrelated), goal, fullPolicy, 'rejected');
  process.stdout.write('Rust replay verified 9 portable proofs and rejected 9 negative controls.\n');
} finally {
  rmSync(temporary, { recursive: true, force: true });
}
