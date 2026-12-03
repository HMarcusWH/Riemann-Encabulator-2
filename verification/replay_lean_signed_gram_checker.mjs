import { spawnSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { delimiter, join, resolve, sep } from 'node:path';
import { generateLeanSignedGramCheckerConsumer } from '../companions/proof-runtime/lean-adapter.mjs';

const [priorArg, outputArg, lean = 'lean'] = process.argv.slice(2);
if (!priorArg || !outputArg || process.argv.length > 5 || !process.env.LEAN_PATH) {
  throw new Error('expected: replay_lean_signed_gram_checker.mjs <prior-lean-replay-dir> <new-output-dir> [lean], with pinned Mathlib on LEAN_PATH');
}
const prior = resolve(priorArg);
const priorCase = join(prior, 'instances', 'signed-gram');
const zeta = join(prior, 'zeta');
const cwd = resolve(outputArg);
const existingReceipt = JSON.parse(readFileSync(new URL('./lean_instance_receipts.json', import.meta.url), 'utf8'));
const previousInstance = existingReceipt.instances.find(instance => instance.id === 'signed-gram');
const sha256 = value => createHash('sha256').update(value).digest('hex');
const allowedAxioms = new Set(['propext', 'Classical.choice', 'Quot.sound']);

function invoke(args) {
  const run = spawnSync(lean, args, {
    cwd,
    env: { ...process.env, LEAN_PATH: [cwd, zeta, process.env.LEAN_PATH].join(delimiter) },
    timeout: 240_000,
    maxBuffer: 8 * 1024 * 1024,
    encoding: 'utf8',
  });
  if (run.error) throw run.error;
  if (run.status !== 0) throw new Error(`${lean} ${args[0]} failed: ${run.stdout}\n${run.stderr}`);
  return run.stdout.replace(/\r\n/g, '\n');
}

function axioms(report, name) {
  const prefix = `'${name}' `;
  const lines = report.split('\n').filter(line => line.startsWith(prefix));
  if (lines.length !== 1) throw new Error(`expected one axiom report for ${name}`);
  const rest = lines[0].slice(prefix.length);
  if (rest === 'does not depend on any axioms') return [];
  const listed = /^depends on axioms: \[(.*)\]$/.exec(rest);
  if (!listed) throw new Error(`unrecognized axiom report for ${name}: ${rest}`);
  const found = listed[1].split(',').map(value => value.trim()).filter(Boolean).sort();
  if (found.some(value => !allowedAxioms.has(value))) throw new Error(`unexpected axioms for ${name}: ${found}`);
  return found;
}

const proof = readFileSync(join(priorCase, 'proof.json'));
const goal = readFileSync(join(priorCase, 'goal.json'));
const { expected, consumer, manifest } = generateLeanSignedGramCheckerConsumer(proof, goal);
const { refinement, source } = manifest;
if (manifest.proofSha256 !== previousInstance.proofSha256 || manifest.goalSha256 !== previousInstance.goalSha256 ||
    sha256(expected) !== previousInstance.expectedSourceSha256 || source.blob !== previousInstance.source.blob ||
    manifest.zetaCommit !== existingReceipt.zetaCommit || manifest.mathlibCommit !== existingReceipt.mathlibExpectedCommit) {
  throw new Error('prior replay does not contain the pinned signed Gram fixture and source');
}
const pinnedSource = readFileSync(join(zeta, source.module.split('.').join(sep) + '.lean'));
const pinnedBlob = createHash('sha1').update(`blob ${pinnedSource.length}\0`).update(pinnedSource).digest('hex');
if (pinnedBlob !== source.blob) throw new Error('source blob mismatch for the pinned Gram theorem');

const checkerFilename = `${refinement.module}.lean`;
const checkerSource = readFileSync(new URL(`./lean/${checkerFilename}`, import.meta.url));
mkdirSync(cwd);
const compilerVersion = invoke(['--version']).trim();
if (!compilerVersion.includes('version 4.33.0-rc2,') || !compilerVersion.includes(`commit ${manifest.lean.commit}`)) {
  throw new Error('the pinned official Lean 4.33.0-rc2 compiler is required');
}
for (const [file, contents] of Object.entries({
  [checkerFilename]: checkerSource,
  'EncabulatorExpected.lean': expected,
  'EncabulatorConsumer.lean': consumer,
  'manifest.json': JSON.stringify(manifest, null, 2) + '\n',
})) {
  writeFileSync(join(cwd, file), contents, { flag: 'wx' });
}

const root = `--root=${cwd}`;
const theoremReport = invoke([root, '-o', `${refinement.module}.olean`, checkerFilename]);
const theoremAxioms = axioms(theoremReport, refinement.theorem);
process.stdout.write('Compiled the generic signed Gram checker and soundness theorem.\n');
invoke([root, '-o', 'EncabulatorExpected.olean', 'EncabulatorExpected.lean']);
const kernelReport = invoke(['--trust=0', root, 'EncabulatorConsumer.lean']);
const acceptanceAxioms = axioms(kernelReport, refinement.acceptance);
const conclusionAxioms = axioms(kernelReport, manifest.declaration);

const receipt = {
  schemaVersion: 1,
  evidenceKind: 'local_lean_checker_refinement',
  rule: manifest.rule,
  compilerVersion,
  leanCompilerCommit: manifest.lean.commit,
  mathlibExpectedCommit: manifest.mathlibCommit,
  zetaCommit: manifest.zetaCommit,
  trust: 0,
  source,
  checker: {
    module: refinement.module,
    predicate: refinement.predicate,
    soundness: refinement.theorem,
    sourceSha256: sha256(checkerSource),
    theoremReportSha256: sha256(theoremReport),
    axioms: theoremAxioms,
  },
  instance: {
    id: 'signed-gram',
    declaration: manifest.declaration,
    expectedType: manifest.expectedType,
    acceptance: refinement.acceptance,
    acceptanceMethod: 'lean_kernel_decide',
    proofSha256: manifest.proofSha256,
    goalSha256: manifest.goalSha256,
    expectedSourceSha256: sha256(expected),
    consumerSourceSha256: sha256(consumer),
    kernelOutputSha256: sha256(kernelReport),
    acceptanceAxioms,
    conclusionAxioms,
  },
};
for (const [file, contents] of Object.entries({
  'signed-gram-checker-soundness.txt': theoremReport,
  'signed-gram-checker-kernel.txt': kernelReport,
  'lean_checker_refinement_receipt.json': JSON.stringify(receipt, null, 2) + '\n',
})) {
  writeFileSync(join(cwd, file), contents, { flag: 'wx' });
}
process.stdout.write('Kernel replay passed for the executable signed Gram premise checker.\n');
