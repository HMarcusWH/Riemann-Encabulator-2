import assert from 'node:assert/strict';
import { access, mkdtemp, readFile, rm, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import test from 'node:test';
import { checkArtifact, observeArtifact, saveReplayedArtifact } from './artifact.mjs';

const source = '1'.repeat(64);
const registry = '2'.repeat(64);

test('native artifact evidence binds length and SHA-256 to the replayed bytes', async t => {
  const dir = await mkdtemp(join(tmpdir(), 'encab-artifact-'));
  t.after(() => rm(dir, { recursive: true, force: true }));
  const executable = join(dir, 'verifier');
  await writeFile(executable, 'abc');
  const before = await observeArtifact(executable);
  assert.deepEqual(before.verifier, {
    bytes: 3, sha256: 'ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad',
  });
  const out = join(dir, 'output');
  await saveReplayedArtifact(out, executable, undefined, before, source, registry);
  const report = JSON.parse(await readFile(join(out, 'artifact.json'), 'utf8'));
  assert.equal(report.verifierSourceSha256, source);
  assert.equal(report.registrySha256, registry);
  await checkArtifact(report, join(out, 'verifier'));
  await writeFile(executable, 'abd');
  await assert.rejects(checkArtifact(report, executable), /differ/);
  const changed = join(dir, 'changed');
  await assert.rejects(saveReplayedArtifact(changed, executable, undefined, before, source, registry), /differ/);
  await assert.rejects(access(join(changed, 'artifact.json')), { code: 'ENOENT' });
});

test('WASI evidence requires both the matched module and launcher', async t => {
  const dir = await mkdtemp(join(tmpdir(), 'encab-wasi-artifact-'));
  t.after(() => rm(dir, { recursive: true, force: true }));
  const executable = join(dir, 'verifier.wasm');
  const launcher = join(dir, 'wasm.mjs');
  await writeFile(executable, 'abc');
  await writeFile(launcher, '123');
  const before = await observeArtifact(executable, launcher);
  const out = join(dir, 'output');
  await saveReplayedArtifact(out, executable, launcher, before, source, registry);
  const report = JSON.parse(await readFile(join(out, 'artifact.json'), 'utf8'));
  await checkArtifact(report, join(out, 'verifier.wasm'), join(out, 'wasm.mjs'));
  await assert.rejects(checkArtifact(report, executable), /incompatible/);
  await assert.rejects(checkArtifact({ ...report, verifierSourceSha256: '' }, executable, launcher), /incompatible/);
  await writeFile(launcher, '124');
  await assert.rejects(checkArtifact(report, executable, launcher), /differ/);
});
