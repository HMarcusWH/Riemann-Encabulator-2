import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { mkdtempSync, readFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';

const receipt = JSON.parse(readFileSync(new URL('./lean_instance_receipts.json', import.meta.url), 'utf8'));
const sha256 = bytes => createHash('sha256').update(bytes).digest('hex');
const ids = ['signed-gram', 'shifted-factor'];
const allowedAxioms = new Set(['Classical.choice', 'Quot.sound', 'propext']);
const compiler = /^Lean \(version ([^,]+), [^,]+, commit ([a-f0-9]{40}), Release\)$/.exec(receipt.compilerVersion);
assert.equal(receipt.schemaVersion, 1);
assert.equal(receipt.evidenceKind, 'local_lean_instance_replay');
assert.equal(receipt.trust, 0);
assert.ok(compiler, 'expected a recorded official Lean release compiler');
assert.equal(compiler[2], receipt.leanCompilerCommit);
assert.deepEqual(receipt.instances.map(row => row.id), ids);

const scratch = mkdtempSync(join(tmpdir(), 'encab-lean-instances-'));
try {
  const fixtures = join(scratch, 'instances');
  const script = fileURLToPath(new URL('./lean_adapter_fixtures.mjs', import.meta.url));
  execFileSync(process.execPath, [script, fixtures], { stdio: 'inherit' });
  for (const row of receipt.instances) {
    const read = filename => readFileSync(join(fixtures, row.id, filename));
    const manifest = JSON.parse(read('manifest.json'));
    assert.equal(manifest.lean.toolchain, `leanprover/lean4:v${compiler[1]}`);
    assert.equal(manifest.lean.commit, receipt.leanCompilerCommit);
    assert.equal(manifest.mathlibCommit, receipt.mathlibExpectedCommit);
    assert.equal(manifest.zetaCommit, receipt.zetaCommit);
    for (const key of ['rule', 'source', 'declaration', 'expectedType', 'proofSha256', 'goalSha256']) {
      assert.deepEqual(row[key], manifest[key], `${row.id}: stale ${key}`);
    }
    const hashes = {
      proofSha256: 'proof.json',
      goalSha256: 'goal.json',
      expectedSourceSha256: 'EncabulatorExpected.lean',
      consumerSourceSha256: 'EncabulatorConsumer.lean',
    };
    for (const [key, file] of Object.entries(hashes)) {
      assert.equal(row[key], sha256(read(file)), `${row.id}: changed ${file}`);
    }

    const report = readFileSync(new URL(`./lean_instance_reports/${row.id}-receipt.txt`, import.meta.url));
    assert.equal(row.kernelOutputSha256, sha256(report), `${row.id}: changed kernel report`);
    const match = /^'EncabulatorConsumer\.checked' depends on axioms: \[(.*)\]$/m.exec(report.toString('utf8'));
    assert.ok(match, `${row.id}: missing kernel axiom report`);
    const axioms = match[1].split(',').map(value => value.trim()).filter(Boolean).sort();
    assert.ok(axioms.every(value => allowedAxioms.has(value)), `${row.id}: unexpected kernel axiom`);
    assert.deepEqual(row.axioms, axioms, `${row.id}: axiom report mismatch`);
  }
} finally {
  rmSync(scratch, { recursive: true, force: true });
}
console.log(`Checked ${ids.length} recorded Lean instance receipts against regenerated inputs and archived reports.`);
