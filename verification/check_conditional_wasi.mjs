import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { planProof } from '../companions/proof-runtime/planner.mjs';
import { encodeProof } from '../companions/proof-runtime/verify.mjs';
import { observeArtifact } from '../companions/proof-verifier/artifact.mjs';

const [native, module, ...extra] = process.argv.slice(2);
assert.ok(native && module && !extra.length, 'usage: node check_conditional_wasi.mjs <native-verifier> <verifier.wasm>');
const launcher = fileURLToPath(new URL('../companions/proof-verifier/wasm.mjs', import.meta.url));
const file = path => readFileSync(new URL('../companions/' + path, import.meta.url));
const hash = bytes => createHash('sha256').update(bytes).digest('hex');
const suite = [];
const scratch = mkdtempSync(join(tmpdir(), 'encabulator-conditional-wasi-'));
const paths = ['proof', 'sequent', 'policy'].map(name => join(scratch, name + '.json'));
const prefix = 'riemann-encabulator/';

function invoke(program, args) {
  const result = spawnSync(program, args, { timeout: 60_000 });
  if (result.error) throw result.error;
  assert.ok(result.status !== null, String(result.stderr));
  return result;
}

function compare(name, args, exit, hostLimit = false) {
  const left = invoke(native, args);
  const right = invoke(process.execPath, [launcher, module, ...args]);
  assert.equal(left.status, exit, name + ' (native): ' + left.stdout + left.stderr);
  assert.equal(right.status, exit, name + ' (WASI): ' + right.stdout + right.stderr);
  const value = JSON.parse(left.stdout);
  // The host can reject an oversized file before loading the module. Its JSON
  // uses compact whitespace; verification results emitted by Rust match byte for byte.
  if (hostLimit) assert.deepEqual(JSON.parse(right.stdout), value, name);
  else assert.ok(left.stdout.equals(right.stdout), name + ': native and WASI stdout differ');
  suite.push({ name, exit, status: value.status ?? 'policy', stdoutSha256: hash(right.stdout) });
  return value;
}

function inputs(proof, goal, policy) {
  [proof, goal, policy].forEach((value, i) => writeFileSync(paths[i], value));
}

function reject(name, proof, goal, policy, phase, message) {
  inputs(proof, goal, policy);
  const value = compare(name, ['verify-conditional', ...paths], 1);
  assert.deepEqual(value, { status: 'rejected', phase, message }, name);
}

try {
  const identities = async () => ({ native: await observeArtifact(native), wasi: await observeArtifact(module, launcher) });
  const before = await identities();
  const base = compare('default conditional policy', ['conditional-policy'], 0);
  assert.equal(base.format, prefix + 'conditional-policy-v1');
  assert.deepEqual(base.allowedAssumptions, []);
  assert.deepEqual(base.closedPolicy, compare('default closed policy', ['policy'], 0));
  const proof = file('proof-verifier/examples/conditional-proof.json');
  const goal = file('proof-verifier/examples/conditional-goal.json');
  const sequent = JSON.parse(goal);
  const bound = (entry, lowerBound) => ({ type: 'matrixLowerBound', matrix: [[entry]], lowerBound });
  const allowed = [bound('4', '2'), bound('-1', '-1')];
  const policy = encodeProof({ ...base, allowedAssumptions: allowed });
  let verifierSourceSha256;
  let registrySha256;

  function accepted(name, proofBytes, goalBytes, policyBytes, indices, atoms) {
    inputs(proofBytes, goalBytes, policyBytes);
    const receipt = compare(name, ['verify-conditional', ...paths], 0);
    assert.equal(receipt.format, prefix + 'conditional-receipt-v1');
    assert.equal(receipt.status, indices.length ? 'conditional' : 'established');
    assert.deepEqual(receipt.statement, JSON.parse(goalBytes).consequent);
    assert.deepEqual(receipt.usedAntecedentIndices, indices);
    assert.deepEqual(receipt.usedAssumptions, atoms);
    assert.equal(receipt.proofSha256, hash(proofBytes));
    assert.equal(receipt.goalSha256, hash(goalBytes));
    assert.equal(receipt.policySha256, hash(policyBytes));
    assert.ok(Number.isSafeInteger(receipt.work) && receipt.work > 0);
    assert.match(receipt.verifierSourceSha256, /^[0-9a-f]{64}$/);
    assert.match(receipt.registrySha256, /^[0-9a-f]{64}$/);
    verifierSourceSha256 ??= receipt.verifierSourceSha256;
    registrySha256 ??= receipt.registrySha256;
    assert.equal(receipt.verifierSourceSha256, verifierSourceSha256);
    assert.equal(receipt.registrySha256, registrySha256);
  }

  accepted('shipped conditional proof', proof, goal, policy, [0, 1], allowed);
  const unused = bound('8', '7');
  accepted('unused authorized antecedent', proof, encodeProof({ ...sequent, antecedents: [...allowed, unused] }),
    encodeProof({ ...base, allowedAssumptions: [unused, ...allowed] }), [0, 1], allowed);
  reject('wrong external matrix', proof,
    encodeProof({ ...sequent, consequent: { type: 'positiveDefinite', matrix: [['4']] } }),
    policy, 'replay', 'independent consequent mismatch');
  reject('missing authorized atom', proof, goal, encodeProof({ ...base, allowedAssumptions: allowed.slice(1) }),
    'goal', 'sequent contains unauthorized hypotheses');
  const replaced = [bound('4', '1'), allowed[1]];
  reject('changed external hypothesis', proof, encodeProof({ ...sequent, antecedents: replaced }),
    policy, 'goal', 'sequent contains unauthorized hypotheses');
  reject('exactly zero total lower bound', proof, encodeProof({ ...sequent, antecedents: replaced }),
    encodeProof({ ...base, allowedAssumptions: replaced }), 'replay', 'strictly positive lower bound required');

  const family = 'positive-definite';
  const inner = file('proof-runtime/examples/' + family + '.input.json');
  const closedGoal = JSON.parse(file('proof-runtime/examples/' + family + '.goal.json'));
  const wrapped = encodeProof({ format: prefix + 'conditional-proof-v1',
    steps: [{ rule: 'closedReplay', proof: encodeProof(planProof(family, JSON.parse(inner))) }] });
  accepted('closed replay in the conditional envelope', wrapped, encodeProof({ ...sequent, consequent: closedGoal }),
    policy, [], []);

  const oversized = Buffer.alloc(1_048_577, 32);
  for (const [i, phase] of ['proof', 'goal', 'policy'].entries()) {
    inputs(proof, goal, policy);
    writeFileSync(paths[i], oversized);
    assert.deepEqual(compare('oversized ' + phase, ['verify-conditional', ...paths], 1, true),
      { status: 'resource_limit', phase, message: 'wire byte budget exceeded' });
  }
  assert.deepEqual(await identities(), before, 'verifier or launcher bytes changed during replay');
  const evidence = process.env.ENCABULATOR_VERIFIER_EVIDENCE;
  if (evidence) {
    mkdirSync(evidence, { recursive: true });
    writeFileSync(join(evidence, 'conditional-wasi-parity.json'), encodeProof({
      files: before, registrySha256, verifierSourceSha256, cases: suite,
    }), { flag: 'wx' });
  }
  console.log('Conditional native/WASI replay passed ' + suite.length + ' cases.');
} finally {
  rmSync(scratch, { recursive: true, force: true });
}
