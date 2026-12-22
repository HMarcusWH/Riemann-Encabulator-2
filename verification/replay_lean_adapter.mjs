import { spawnSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { delimiter, dirname, join, resolve, sep } from 'node:path';
import { fileURLToPath } from 'node:url';

const args = process.argv.slice(2);
const modes = new Map([
  ['--spectral', {
    id: 'spectral-core-shift',
    module: 'Zeta23.OPICARound4.ArithmeticFrontier.SourceColumnCore',
    blob: '6b475df818c67d8f094cbda3dc6c7d129dfda282',
    receipt: 'lean_spectral_instance_receipt.json',
    directory: 'zeta',
  }],
  ['--lp-infeasible', {
    id: 'linear-program-infeasible',
    module: 'Mathlib.Data.Matrix.Mul',
    blob: '35e734e219e8e417d3d3569323aacfe9b2cd160f',
    receipt: 'lean_lp_infeasible_instance_receipt.json',
    directory: 'mathlib',
    usePreparedLibrary: true,
  }],
  ...['optimal', 'unbounded'].map(kind => [`--lp-${kind}`, {
    id: `linear-program-${kind}`,
    module: 'Mathlib.Data.Matrix.Mul',
    blob: '35e734e219e8e417d3d3569323aacfe9b2cd160f',
    receipt: `lean_lp_${kind}_instance_receipt.json`,
    directory: 'mathlib',
    usePreparedLibrary: true,
  }]),
  ['--singular-schur', {
    id: 'singular-schur',
    module: 'Mathlib.Data.Matrix.Mul',
    blob: '35e734e219e8e417d3d3569323aacfe9b2cd160f',
    receipt: 'lean_singular_schur_instance_receipt.json',
    directory: 'mathlib',
    usePreparedLibrary: true,
  }],
  ['--linear-inconsistency', {
    id: 'linear-inconsistency',
    module: 'Mathlib.Data.Matrix.Mul',
    blob: '35e734e219e8e417d3d3569323aacfe9b2cd160f',
    receipt: 'lean_linear_inconsistency_instance_receipt.json',
    directory: 'mathlib',
    usePreparedLibrary: true,
  }],
  ['--linear-inconsistency-wide', {
    id: 'linear-inconsistency-wide',
    module: 'Mathlib.Data.Matrix.Mul',
    blob: '35e734e219e8e417d3d3569323aacfe9b2cd160f',
    receipt: 'lean_linear_inconsistency_wide_instance_receipt.json',
    directory: 'mathlib',
    usePreparedLibrary: true,
  }],
  ['--affine-quadratic', {
    id: 'affine-quadratic',
    module: 'Mathlib.Data.Matrix.Mul',
    blob: '35e734e219e8e417d3d3569323aacfe9b2cd160f',
    receipt: 'lean_affine_quadratic_instance_receipt.json',
    directory: 'mathlib',
    usePreparedLibrary: true,
  }],
  ...['stopping-cover', 'strict-high-path'].map(id => [`--${id}`, {
    id,
    module: 'Zeta23.OPICARound6.PrimeFactorPaths.StoppingAlgebra',
    blob: '8cdd39daf327bf7b7e1f04df09d9c5e0c59710d2',
    receipt: `lean_${id.replaceAll('-', '_')}_instance_receipt.json`,
    directory: 'zeta',
  }]),
  ...['positive-ldl', 'sum-of-squares'].map(id => [`--${id}`, {
    id,
    module: 'Zeta23.OPICARound4.ArithmeticFrontier.FiniteCertificateSoundness',
    blob: '85ff4116044517fa16079b2eb07c25f130f3fbc5',
    receipt: `lean_${id.replaceAll('-', '_')}_instance_receipt.json`,
    directory: 'zeta',
  }]),
]);
const selected = modes.get(args[0]);
if (selected) args.shift();
const [sourceArg, outputArg, lean = 'lean'] = args;
if (!sourceArg || !outputArg || args.length > 3) {
  throw new Error(`expected: replay_lean_adapter.mjs [${[...modes.keys()].join('|')}] <pinned-source-dir> <new-output-dir> [lean-executable]`);
}
if (!process.env.LEAN_PATH) throw new Error('prepare the pinned Mathlib package environment and set LEAN_PATH');
const src = resolve(sourceArg);
const out = resolve(outputArg);
const dependencies = join(out, selected?.directory ?? 'zeta');
// Lean resolves a top-level module namespace as one package root. The isolated
// Mathlib source audit must not shadow the caller's full pinned Mathlib package.
const imports = selected?.usePreparedLibrary ? [] : [dependencies];
const fixtures = join(out, 'instances');
const grammar = JSON.parse(readFileSync(new URL('./source_audits/p17a/source-inputs.json', import.meta.url), 'utf8'));
const shiftedFactor = 'Zeta23.OPICARound4.ArithmeticFrontier.FiniteCertificateSoundness';
const sourceBlobs = selected
  ? { [selected.module]: selected.blob }
  : { ...grammar.blobs, [shiftedFactor]: '85ff4116044517fa16079b2eb07c25f130f3fbc5' };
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

function readAxioms(output, name) {
  const prefix = `'${name}' depends on axioms: [`;
  const lines = output.split(/\r?\n/).filter(line => line.startsWith(prefix) && line.endsWith(']'));
  if (lines.length !== 1) throw new Error(`expected one axiom receipt for ${name}: ${output}`);
  const axioms = lines[0].slice(prefix.length, -1).split(',').map(value => value.trim()).filter(Boolean).sort();
  if (axioms.some(value => !allowedAxioms.has(value))) throw new Error(`unexpected axioms for ${name}: ${axioms}`);
  return axioms;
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
  const destination = join(dependencies, path);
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
    `--root=${dependencies}`, '-o', path.replace(/\.lean$/, '.olean'), path,
  ], { cwd: dependencies, env: leanEnv(...imports) });
  process.stdout.write(`Compiled pinned source ${next}.\n`);
  remaining.delete(next);
  compiled.add(next);
}

const fixtureArgs = selected ? [fixtures, selected.id] : [fixtures];
invoke(process.execPath, [fileURLToPath(new URL('./lean_adapter_fixtures.mjs', import.meta.url)), ...fixtureArgs]);
const ids = selected ? [selected.id] : ['signed-gram', 'shifted-factor'];
const instances = ids.map(id => {
  const cwd = join(fixtures, id);
  const manifest = JSON.parse(readFileSync(join(cwd, 'manifest.json'), 'utf8'));
  const opts = { cwd, env: leanEnv(cwd, ...imports) };
  let bridge;
  if (selected && (manifest.source.module !== selected.module || manifest.source.blob !== selected.blob)) {
    throw new Error('fixture and source pins disagree');
  }
  if (selected && manifest.bridge) {
    const bridgePath = `companions/proof-runtime/lean/${manifest.bridge.module}.lean`;
    const bytes = readFileSync(new URL(`../${bridgePath}`, import.meta.url));
    writeFileSync(join(cwd, `${manifest.bridge.module}.lean`), bytes, { flag: 'wx' });
    invoke(lean, [`--root=${cwd}`, '-o', `${manifest.bridge.module}.olean`, `${manifest.bridge.module}.lean`], opts);
    bridge = { ...manifest.bridge, path: bridgePath, sourceSha256: sha256(bytes) };
  }
  invoke(lean, [`--root=${cwd}`, '-o', 'EncabulatorExpected.olean', 'EncabulatorExpected.lean'], opts);
  if (!selected) invoke(lean, [`--root=${cwd}`, 'EncabulatorConsumer.lean'], opts);
  const output = invoke(lean, ['--trust=0', `--root=${cwd}`, 'EncabulatorConsumer.lean'], opts);
  const axioms = readAxioms(output, manifest.declaration);
  if (bridge) bridge.axioms = readAxioms(output, bridge.theorem);
  // The trusted evidence identity excludes line-ending differences in the compiler report.
  const normalizedOutput = output.replace(/\r\n/g, '\n');
  writeFileSync(join(cwd, 'kernel.log'), normalizedOutput, { flag: 'wx' });
  return {
    id,
    rule: manifest.rule,
    source: manifest.source,
    ...(bridge && { bridge }),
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
const receiptFilename = selected?.receipt ?? 'lean_instance_receipts.json';
writeFileSync(join(out, receiptFilename), JSON.stringify(receipt, null, 2) + '\n', { flag: 'wx' });
process.stdout.write(`Kernel replay passed for ${instances.length} proof instances.\n`);
