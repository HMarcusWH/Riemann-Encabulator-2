import { createHash } from 'node:crypto';
import { createReadStream, constants } from 'node:fs';
import { copyFile, mkdir, readFile, writeFile } from 'node:fs/promises';
import { basename, join } from 'node:path';
import { pathToFileURL } from 'node:url';
import { isDeepStrictEqual } from 'node:util';

const FORMAT = 'riemann-encabulator/verified-artifact-v1';
const digest = value => typeof value === 'string' && /^[a-f0-9]{64}$/.test(value);

async function fileIdentity(path) {
  const hash = createHash('sha256');
  let bytes = 0;
  for await (const chunk of createReadStream(path)) {
    hash.update(chunk);
    bytes += chunk.length;
  }
  return { bytes, sha256: hash.digest('hex') };
}

export async function observeArtifact(executable, launcher) {
  const files = { verifier: await fileIdentity(executable) };
  if (launcher) files.wasiLauncher = await fileIdentity(launcher);
  return files;
}

export async function checkArtifact(report, executable, launcher) {
  if (report?.format !== FORMAT || report.target !== (launcher ? 'wasm32-wasip1' : 'native')
      || !digest(report.verifierSourceSha256) || !digest(report.registrySha256)) {
    throw new Error('incompatible verifier artifact report');
  }
  const observed = await observeArtifact(executable, launcher);
  if (!isDeepStrictEqual(observed, report.files)) {
    throw new Error('artifact bytes differ from the replay report');
  }
}

export async function saveReplayedArtifact(directory, executable, launcher, before, source, registry) {
  const report = {
    format: FORMAT, target: launcher ? 'wasm32-wasip1' : 'native',
    files: before, verifierSourceSha256: source, registrySha256: registry,
  };
  await mkdir(directory, { recursive: true });
  const saved = join(directory, basename(executable));
  await copyFile(executable, saved, constants.COPYFILE_EXCL);
  const savedLauncher = launcher && join(directory, 'wasm.mjs');
  if (launcher) await copyFile(launcher, savedLauncher, constants.COPYFILE_EXCL);
  // Hash the delivered files again after replay. Emit a report only on agreement.
  await checkArtifact(report, saved, savedLauncher);
  await writeFile(join(directory, 'artifact.json'), JSON.stringify(report, null, 2) + '\n', { flag: 'wx' });
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  try {
    const [report, executable, launcher, ...extra] = process.argv.slice(2);
    if (!report || !executable || extra.length) throw new Error('usage: node artifact.mjs <trusted-report.json> <verifier> [wasm.mjs]');
    await checkArtifact(JSON.parse(await readFile(report, 'utf8')), executable, launcher);
    process.stdout.write('Verifier artifact identity matched.\n');
  } catch (error) {
    process.stderr.write(error.message + '\n');
    process.exitCode = 1;
  }
}
