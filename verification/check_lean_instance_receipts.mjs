import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { copyFileSync, cpSync, mkdirSync, mkdtempSync, readdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { generateLeanSignedGramCheckerConsumer } from '../companions/proof-runtime/lean-adapter.mjs';

const receipt = JSON.parse(readFileSync(new URL('./lean_instance_receipts.json', import.meta.url), 'utf8'));
const sha256 = bytes => createHash('sha256').update(bytes).digest('hex');
const ids = ['signed-gram', 'shifted-factor'];
const directInstanceIds = ['stopping-cover', 'strict-high-path', 'sum-of-squares'];
const bridgeReceipts = [
  ['lean_positive_ldl_instance_receipt.json', 'positive-ldl'],
  ['lean_spectral_instance_receipt.json', 'spectral-core-shift'],
  ['lean_lp_infeasible_instance_receipt.json', 'linear-program-infeasible'],
  ['lean_lp_optimal_instance_receipt.json', 'linear-program-optimal'],
  ['lean_lp_unbounded_instance_receipt.json', 'linear-program-unbounded'],
  ['lean_singular_schur_instance_receipt.json', 'singular-schur'],
  ['lean_linear_inconsistency_instance_receipt.json', 'linear-inconsistency'],
  ['lean_linear_inconsistency_wide_instance_receipt.json', 'linear-inconsistency-wide'],
  ['lean_affine_quadratic_instance_receipt.json', 'affine-quadratic'],
];
const allowedAxioms = new Set(['Classical.choice', 'Quot.sound', 'propext']);
const compiler = /^Lean \(version ([^,]+), [^,]+, commit ([a-f0-9]{40}), Release\)$/.exec(receipt.compilerVersion);
assert.equal(receipt.schemaVersion, 1);
assert.equal(receipt.evidenceKind, 'local_lean_instance_replay');
assert.equal(receipt.trust, 0);
assert.ok(compiler, 'expected a recorded official Lean release compiler');
assert.equal(compiler[2], receipt.leanCompilerCommit);
assert.deepEqual(receipt.instances.map(row => row.id), ids);

function readReport(name, digest) {
  const raw = readFileSync(new URL(`./lean_instance_reports/${name}-receipt.txt`, import.meta.url));
  assert.equal(sha256(raw), digest, `${name}: changed kernel report`);
  return raw.toString('utf8');
}

function checkAxioms(report, declaration, expected) {
  const prefix = `'${declaration}' depends on axioms: [`;
  const lines = report.split('\n').filter(line => line.startsWith(prefix) && line.endsWith(']'));
  assert.equal(lines.length, 1, `${declaration}: expected one axiom report`);
  const axioms = lines[0].slice(prefix.length, -1).split(',').map(value => value.trim()).filter(Boolean).sort();
  assert.ok(axioms.every(value => allowedAxioms.has(value)), `${declaration}: unexpected kernel axiom`);
  assert.deepEqual(axioms, expected, `${declaration}: axiom report mismatch`);
}

function checkRefinement(fixtures) {
  const document = JSON.parse(readFileSync(new URL('./lean_checker_refinement_receipt.json', import.meta.url), 'utf8'));
  assert.equal(document.schemaVersion, 1);
  assert.equal(document.evidenceKind, 'local_lean_checker_refinement');
  for (const key of ['trust', 'compilerVersion', 'leanCompilerCommit', 'mathlibExpectedCommit', 'zetaCommit']) {
    assert.equal(document[key], receipt[key], `refinement: stale ${key}`);
  }
  const { instance, checker } = document;
  assert.equal(instance.id, 'signed-gram');
  const original = receipt.instances.find(row => row.id === instance.id);
  const bytes = filename => readFileSync(join(fixtures, instance.id, filename));
  const { manifest, expected, consumer } = generateLeanSignedGramCheckerConsumer(bytes('proof.json'), bytes('goal.json'));
  assert.equal(document.rule, manifest.rule);
  assert.deepEqual(document.source, original.source);
  for (const key of ['declaration', 'expectedType', 'proofSha256', 'goalSha256']) {
    assert.equal(instance[key], manifest[key], `refinement: stale ${key}`);
  }
  assert.deepEqual([checker.module, checker.predicate, checker.soundness, instance.acceptance],
    [manifest.refinement.module, manifest.refinement.predicate, manifest.refinement.theorem, manifest.refinement.acceptance]);
  assert.equal(instance.acceptanceMethod, 'lean_kernel_decide');
  assert.equal(instance.expectedSourceSha256, sha256(expected));
  assert.equal(instance.consumerSourceSha256, sha256(consumer));
  const source = readFileSync(new URL('./lean/EncabulatorSignedGram.lean', import.meta.url));
  assert.equal(checker.sourceSha256, sha256(source));
  const theorem = readReport('signed-gram-checker-soundness', checker.theoremReportSha256);
  const kernel = readReport('signed-gram-checker-kernel', instance.kernelOutputSha256);
  checkAxioms(theorem, checker.soundness, checker.axioms);
  checkAxioms(kernel, instance.acceptance, instance.acceptanceAxioms);
  checkAxioms(kernel, instance.declaration, instance.conclusionAxioms);
}

function checkInstance(row, fixtures) {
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
  const report = readReport(row.id, row.kernelOutputSha256);
  checkAxioms(report, row.declaration, row.axioms);
  if (manifest.bridge) {
    const { module, theorem } = manifest.bridge;
    const path = `companions/proof-runtime/lean/${module}.lean`;
    assert.deepEqual([row.bridge.module, row.bridge.theorem, row.bridge.path], [module, theorem, path]);
    const source = readFileSync(new URL(`../${path}`, import.meta.url));
    assert.equal(row.bridge.sourceSha256, sha256(source), `${row.id}: changed bridge source`);
    checkAxioms(report, theorem, row.bridge.axioms);
  } else {
    assert.equal(row.bridge, undefined);
  }
}

function checkSingleReceipt(filename, id, fixtures, requireBridge) {
  const document = JSON.parse(readFileSync(new URL(`./${filename}`, import.meta.url), 'utf8'));
  for (const key of ['schemaVersion', 'evidenceKind', 'trust',
    'leanCompilerCommit', 'mathlibExpectedCommit', 'zetaCommit']) {
    assert.equal(document[key], receipt[key], `${id}: stale ${key}`);
  }
  // A receipt may be recorded on another host; the release and commit must match.
  const recorded = /^Lean \(version ([^,]+), [^,]+, commit ([a-f0-9]{40}), Release\)$/.exec(document.compilerVersion);
  assert.ok(recorded, `${id}: expected a recorded official Lean release compiler`);
  assert.deepEqual([recorded[1], recorded[2]], [compiler[1], compiler[2]], `${id}: stale compilerVersion`);
  assert.deepEqual(document.instances.map(instance => instance.id), [id]);
  assert.equal(Boolean(document.instances[0].bridge), requireBridge, `${id}: unexpected bridge disposition`);
  checkInstance(document.instances[0], fixtures);
}

const scratch = mkdtempSync(join(tmpdir(), 'encab-lean-instances-'));
try {
  const args = process.argv.slice(2);
  assert.ok(!args.length || (args.length === 2 && args[0] === '--bundle'), 'expected [--bundle NEW_DIRECTORY]');
  const fixtures = join(scratch, 'instances');
  const script = fileURLToPath(new URL('./lean_adapter_fixtures.mjs', import.meta.url));
  execFileSync(process.execPath, [script, fixtures], { stdio: 'inherit' });
  for (const row of receipt.instances) checkInstance(row, fixtures);
  for (const [filename, id] of bridgeReceipts) checkSingleReceipt(filename, id, fixtures, true);
  for (const id of directInstanceIds) {
    checkSingleReceipt(`lean_${id.replaceAll('-', '_')}_instance_receipt.json`, id, fixtures, false);
  }
  checkRefinement(fixtures);
  const expectedIds = [...ids, ...directInstanceIds, ...bridgeReceipts.map(([, id]) => id), 'signed-gram-checker'];
  assert.deepEqual(readdirSync(fixtures).sort(), expectedIds.sort(), 'fixture and receipt membership differ');
  if (args.length) {
    const here = fileURLToPath(new URL('.', import.meta.url));
    const reports = join(scratch, 'lean_instance_reports');
    mkdirSync(reports);
    for (const id of expectedIds) {
      const directory = join(fixtures, id);
      const manifest = JSON.parse(readFileSync(join(directory, 'manifest.json')));
      if (manifest.bridge || manifest.refinement) {
        const module = (manifest.bridge ?? manifest.refinement).module + '.lean';
        const source = manifest.bridge ? join(here, '../companions/proof-runtime/lean') : join(here, 'lean');
        copyFileSync(join(source, module), join(directory, module));
      }
      const names = id === 'signed-gram-checker' ? [id + '-soundness', id + '-kernel'] : [id];
      for (const name of names) {
        const file = name + '-receipt.txt';
        copyFileSync(join(here, 'lean_instance_reports', file), join(reports, file));
      }
    }
    const files = ['lean_instance_receipts.json', ...bridgeReceipts.map(([file]) => file),
      ...directInstanceIds.map(id => `lean_${id.replaceAll('-', '_')}_instance_receipt.json`)];
    const instances = [];
    for (const file of files) {
      copyFileSync(join(here, file), join(scratch, file));
      const { instances: rows } = JSON.parse(readFileSync(join(scratch, file)));
      for (const row of rows) {
        const goal = JSON.parse(readFileSync(join(fixtures, row.id, 'goal.json')));
        instances.push({ id: row.id, rule: row.rule, proposition: goal.type, receipt: file,
          proofSha256: row.proofSha256, goalSha256: row.goalSha256,
          kernelReport: `lean_instance_reports/${row.id}-receipt.txt` });
      }
    }
    const refinement = 'lean_checker_refinement_receipt.json';
    copyFileSync(join(here, refinement), join(scratch, refinement));
    const index = { format: 'encabulator.lean-evidence-index.v1', compilerCommit: receipt.leanCompilerCommit,
      instances, checkerRefinement: { id: 'signed-gram-checker', receipt: refinement } };
    writeFileSync(join(scratch, 'index.json'), JSON.stringify(index, null, 2) + '\n');
    mkdirSync(args[1]);
    // Reserve a new destination once. Node 24 also applies errorOnExist
    // to the copy root, so copy its children into the reserved directory.
    for (const name of readdirSync(scratch)) {
      cpSync(join(scratch, name), join(args[1], name), { recursive: true, errorOnExist: true, force: false });
    }
  }
} finally {
  rmSync(scratch, { recursive: true, force: true });
}
console.log(`Checked ${ids.length + bridgeReceipts.length + directInstanceIds.length} Lean instance receipts and the executable signed Gram checker receipt.`);
