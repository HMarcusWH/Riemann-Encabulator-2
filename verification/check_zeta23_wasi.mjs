// Replay the records from replay_zeta23.py --native ... --out <records> in one Node host.
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { closeSync, mkdtempSync, openSync, readdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { runWasiVerifier } from '../companions/proof-verifier/wasm.mjs';

const [module, records, ...extra] = process.argv.slice(2);
assert.ok(module && records && !extra.length, 'usage: node verification/check_zeta23_wasi.mjs <module> <records>');
const directories = path => readdirSync(path, { withFileTypes: true }).filter(d => d.isDirectory()).map(d => d.name).sort();
const blocks = Array.from({ length: 86 }, (_, i) => String(i * 24).padStart(4, '0'));
assert.deepEqual(directories(records), ['long', 'schur', 'wide']);
assert.deepEqual(directories(join(records, 'schur')), blocks);
const cases = ['wide', 'long', ...blocks.map(name => join('schur', name))];
const policy = join(records, 'policy.json');
const hash = data => createHash('sha256').update(data).digest('hex');
const policyHash = hash(readFileSync(policy));
const scratch = mkdtempSync(join(tmpdir(), 'encabulator-zeta23-wasi-'));
const output = join(scratch, 'stdout.json');

async function replay(proof, goal, expectedExit) {
  const stdout = openSync(output, 'w');
  try {
    const exit = await runWasiVerifier([module, 'verify', proof, goal, policy], { stdout });
    assert.equal(exit, expectedExit, goal);
  } finally {
    closeSync(stdout);
  }
  return readFileSync(output);
}

try {
  const goals = createHash('sha256');
  const proofs = createHash('sha256');
  for (const name of cases) {
    const dir = join(records, name);
    const proof = join(dir, 'lp.proof.json');
    const goal = join(dir, 'lp.goal.json');
    const input = readFileSync(goal);
    const wire = readFileSync(proof);
    goals.update(input);
    proofs.update(wire);
    const bytes = await replay(proof, goal, 0);
    assert.ok(bytes.equals(readFileSync(join(dir, 'rust.json'))), name + ' differs from the native receipt');
    const receipt = JSON.parse(bytes);
    assert.equal(receipt.status, 'established', name);
    assert.deepEqual(receipt.statement, JSON.parse(input), name);
    assert.deepEqual(receipt.usedAssumptions, [], name);
    assert.equal(receipt.proofSha256, hash(wire), name);
    assert.equal(receipt.goalSha256, hash(input), name);
    assert.equal(receipt.policySha256, policyHash, name);
    const wrong = await replay(proof, join(dir, 'lp.changed.json'), 1);
    assert.deepEqual(JSON.parse(wrong), {
      status: 'rejected', phase: 'replay', message: 'independent target mismatch',
    }, name);
  }
  const summary = JSON.parse(readFileSync(join(records, 'summary.json')));
  assert.equal(goals.digest('hex'), summary.goalsSha256);
  assert.equal(proofs.digest('hex'), summary.proofsSha256);

  const proof = join(records, 'wide', 'lp.proof.json');
  const invalid = join(scratch, 'goal.json');
  await assert.rejects(replay(proof, invalid), { code: 'ENOENT' });
  writeFileSync(invalid, Buffer.alloc(1_048_577));
  await assert.rejects(replay(proof, invalid), { phase: 'goal', message: 'wire byte budget exceeded' });
  console.log(`Zeta-23 WASI matched ${cases.length} native receipts, rejected ${cases.length} altered goals and propagated both host errors.`);
} finally {
  rmSync(scratch, { recursive: true, force: true });
}
