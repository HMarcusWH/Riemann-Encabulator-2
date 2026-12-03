import { spawnSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { delimiter, dirname, join, resolve, sep } from 'node:path';
import { fileURLToPath } from 'node:url';

const [sourceArg, outputArg, lean = 'lean'] = process.argv.slice(2);
if (!sourceArg || !outputArg || process.argv.length > 5) {
  throw new Error('expected: replay_lean_adapter.mjs <pinned-zeta-source-dir> <new-output-dir> [lean-executable]');
}
if (!process.env.LEAN_PATH) throw new Error('prepare the pinned Mathlib package environment and set LEAN_PATH');
const src = resolve(sourceArg);
const out = resolve(outputArg);
const zeta = join(out, 'zeta');
const fixtures = join(out, 'instances');
const grammar = JSON.parse(readFileSync(new URL('./source_audits/p17a/source-inputs.json', import.meta.url), 'utf8'));
const shiftedFactor = 'Zeta23.OPICARound4.ArithmeticFrontier.FiniteCertificateSoundness';
const sourceBlobs = { ...grammar.blobs, [shiftedFactor]: '85ff4116044517fa16079b2eb07c25f130f3fbc5' };
const allowedAxioms = new Set(['propext', 'Classical.choice', 'Quot.sound']);
const sha256 = value => createHash('sha256').update(value).digest('hex');
const leanCommit = 'd8b18978322de05a8f3dba51ef03cf5461676c17';

function invoke(executable, args, options = {}) {
  const operation = spawnSync(executable, args, {
    encoding: 'utf8',
    timeout: 240_000,
    maxBuffer: 8 * 1024 * 1024,
    ...options,
  });
  if (operation.error) throw operation.error;
  if (operation.status !== 0) {
    throw new Error(`${executable} ${args[0]} failed: ${operation.stdout}\n${operation.stderr}`);
  }
  return operation.stdout;
}

function leanEnv(...prefix) {
  return { ...process.env, LEAN_PATH: [...prefix, process.env.LEAN_PATH].join(delimiter) };
}

const compilerVersion = invoke(lean, ['--version']).trim();
if (!compilerVersion.includes('version 4.33.0-rc2,') || !compilerVersion.includes(`commit ${leanCommit}`)) {
  throw new Error('the pinned official Lean 4.33.0-rc2 compiler is required');
}

const sourceFiles = Object.entries(sourceBlobs).map(([name, blob]) => {
  const path = name.split('.').join(sep) + '.lean';
  const contents = readFileSync(join(src, path));
  const actual = createHash('sha1').update(`blob ${contents.length}\0`).update(contents).digest('hex');
  if (actual !== blob) throw new Error(`source blob mismatch: ${name}`);
  return [name, { path, contents }];
});

mkdirSync(out);
for (const [, { path, contents }] of sourceFiles) {
  const destination = join(zeta, path);
  mkdirSync(dirname(destination), { recursive: true });
  writeFileSync(destination, contents, { flag: 'wx' });
}
const paths = new Map(sourceFiles.map(([name, { path }]) => [name, path]));
const compiled = new Set();
const remaining = new Set(paths.keys());
while (remaining.size > 0) {
  const next = [...remaining].find(name => (grammar.local[name] ?? []).every(dep => compiled.has(dep)));
  if (!next) throw new Error('local source closure has a cycle or missing dependency');
  const path = paths.get(next);
  invoke(lean, [
    '-Dpp.unicode.fun=true', '-DrelaxedAutoImplicit=false', '-DmaxHeartbeats=800000',
    `--root=${zeta}`, '-o', path.replace(/\.lean$/, '.olean'), path,
  ], { cwd: zeta, env: leanEnv(zeta) });
  process.stdout.write(`Compiled pinned source ${next}.\n`);
  remaining.delete(next);
  compiled.add(next);
}

invoke(process.execPath, [fileURLToPath(new URL('./lean_adapter_fixtures.mjs', import.meta.url)), fixtures]);
const instances = ['signed-gram', 'shifted-factor'].map(id => {
  const cwd = join(fixtures, id);
  const manifest = JSON.parse(readFileSync(join(cwd, 'manifest.json'), 'utf8'));
  const opts = { cwd, env: leanEnv(cwd, zeta) };
  invoke(lean, [`--root=${cwd}`, '-o', 'EncabulatorExpected.olean', 'EncabulatorExpected.lean'], opts);
  invoke(lean, [`--root=${cwd}`, 'EncabulatorConsumer.lean'], opts);
  const output = invoke(lean, ['--trust=0', `--root=${cwd}`, 'EncabulatorConsumer.lean'], opts);
  const line = /'EncabulatorConsumer\.checked' depends on axioms: \[([^\]]*)\]/.exec(output);
  if (!line) throw new Error(`missing axiom receipt for ${id}: ${output}`);
  const axioms = line[1].split(',').map(value => value.trim()).filter(Boolean).sort();
  if (axioms.some(value => !allowedAxioms.has(value))) throw new Error(`unexpected axioms for ${id}: ${axioms}`);
  // The trusted evidence identity excludes line-ending differences in the compiler report.
  const normalizedOutput = output.replace(/\r\n/g, '\n');
  writeFileSync(join(cwd, 'kernel.log'), normalizedOutput, { flag: 'wx' });
  return {
    id,
    rule: manifest.rule,
    source: manifest.source,
    declaration: manifest.declaration,
    expectedType: manifest.expectedType,
    proofSha256: manifest.proofSha256,
    goalSha256: manifest.goalSha256,
    expectedSourceSha256: sha256(readFileSync(join(cwd, 'EncabulatorExpected.lean'))),
    consumerSourceSha256: sha256(readFileSync(join(cwd, 'EncabulatorConsumer.lean'))),
    kernelOutputSha256: sha256(normalizedOutput),
    axioms,
  };
});

const receipt = {
  schemaVersion: 1,
  evidenceKind: 'local_lean_instance_replay',
  compilerVersion,
  leanCompilerCommit: leanCommit,
  mathlibExpectedCommit: '51e6992efd06126df61a496bebf8f49482a4e129',
  zetaCommit: grammar.revision,
  trust: 0,
  instances,
};
writeFileSync(join(out, 'lean_instance_receipts.json'), JSON.stringify(receipt, null, 2) + '\n', { flag: 'wx' });
process.stdout.write(`Kernel replay passed for ${instances.length} proof instances.\n`);
