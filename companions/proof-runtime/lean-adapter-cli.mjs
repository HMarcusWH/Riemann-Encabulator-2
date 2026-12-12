import { closeSync, fstatSync, mkdirSync, openSync, readSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { generateLeanConsumer, generateLeanSpectralCheckerConsumer } from './lean-adapter.mjs';
import { MAX_WIRE_BYTES, ProofError } from './verify.mjs';

function readBounded(path) {
  const descriptor = openSync(path, 'r');
  try {
    const stat = fstatSync(descriptor);
    if (!stat.isFile() || stat.size > MAX_WIRE_BYTES) {
      throw new ProofError('RESOURCE_LIMIT', 'expected a bounded regular file');
    }
    const bytes = Buffer.alloc(MAX_WIRE_BYTES + 1);
    let used = 0;
    while (used < bytes.length) {
      const count = readSync(descriptor, bytes, used, bytes.length - used, null);
      if (count === 0) break;
      used += count;
    }
    if (used > MAX_WIRE_BYTES) throw new ProofError('RESOURCE_LIMIT', 'input exceeds the wire size budget');
    return bytes.subarray(0, used);
  } finally {
    closeSync(descriptor);
  }
}

function main(args) {
  const withChecker = args[0] === '--spectral-checker';
  const operands = withChecker ? args.slice(1) : args;
  if (operands.length !== 3) {
    throw new ProofError('USAGE', 'expected: lean-adapter-cli.mjs [--spectral-checker] <proof.json> <canonical-goal.json> <new-output-dir>');
  }
  const [proofPath, goalPath, output] = operands;
  const generate = withChecker ? generateLeanSpectralCheckerConsumer : generateLeanConsumer;
  const generated = generate(readBounded(proofPath), readBounded(goalPath));
  mkdirSync(output);
  writeFileSync(join(output, 'EncabulatorExpected.lean'), generated.expected, { flag: 'wx' });
  writeFileSync(join(output, 'EncabulatorConsumer.lean'), generated.consumer, { flag: 'wx' });
  writeFileSync(join(output, 'manifest.json'), JSON.stringify(generated.manifest, null, 2) + '\n', { flag: 'wx' });
  process.stdout.write('Generated Lean consumer and expected statement.\n');
}

try {
  main(process.argv.slice(2));
} catch (error) {
  const message = error instanceof ProofError ? `${error.code}: ${error.message}` : `IO_ERROR: ${error.message}`;
  process.stderr.write(message + '\n');
  process.exitCode = 1;
}
