import test from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { encodeCanonicalGoal } from '../admission.mjs';
import { planProof } from '../planner.mjs';
import { encodeProof } from '../verify.mjs';

test('admission CLI checks the exact caller-owned goal file and reports rejection', t => {
  const root = mkdtempSync(join(tmpdir(), 'encabulator-admission-'));
  t.after(() => rmSync(root, { recursive: true, force: true }));
  const cli = fileURLToPath(new URL('../cli.mjs', import.meta.url));
  const readExample = name => JSON.parse(readFileSync(new URL('../examples/' + name, import.meta.url), 'utf8'));
  const input = readExample('signed-gram.input.json');
  const goal = readExample('signed-gram.goal.json');
  const proofPath = join(root, 'proof.json');
  const goalPath = join(root, 'goal.json');
  writeFileSync(proofPath, encodeProof(planProof('signed-gram', input)));
  writeFileSync(goalPath, encodeCanonicalGoal(goal));

  const accept = spawnSync(process.execPath, [cli, 'admit', proofPath, goalPath], { encoding: 'utf8' });
  assert.equal(accept.status, 0, accept.stderr);
  assert.equal(JSON.parse(accept.stdout).status, 'established');

  writeFileSync(goalPath, encodeCanonicalGoal(readExample('positive-definite.goal.json')));
  const reject = spawnSync(process.execPath, [cli, 'admit', proofPath, goalPath], { encoding: 'utf8' });
  assert.equal(reject.status, 1, reject.stderr);
  assert.equal(JSON.parse(reject.stdout).status, 'rejected');
});
