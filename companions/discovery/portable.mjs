// Optional proof-v1 adapter for the established linear inconsistency rule.
// node portable.mjs ORIGINAL EVIDENCE NEW_PROOF_FILE [PATH_TO_PROOF_RUNTIME]
import { openSync, readSync, closeSync, writeFileSync } from 'node:fs';
import { resolve, join } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { performance } from 'node:perf_hooks';

function readBounded(path, limit) {
  const descriptor = openSync(path, 'r');
  try {
    const bytes = Buffer.alloc(limit + 1);
    let offset = 0;
    while (offset < bytes.length) {
      const length = readSync(descriptor, bytes, offset, bytes.length - offset, null);
      if (length === 0) break;
      offset += length;
    }
    if (offset > limit) throw new RangeError('input byte limit');
    return JSON.parse(new TextDecoder('utf-8', { fatal: true }).decode(bytes.subarray(0, offset)));
  } finally {
    closeSync(descriptor);
  }
}

async function main(args) {
  if (args.length < 3 || args.length > 4) {
    throw new Error('usage: node portable.mjs ORIGINAL EVIDENCE NEW_PROOF_FILE [PROOF_RUNTIME]');
  }
  const [original, evidencePath, output, runtime] = args;
  const root = runtime ? resolve(runtime) : fileURLToPath(new URL('../proof-runtime/', import.meta.url));
  const moduleUrl = (file) => pathToFileURL(join(root, file)).href;
  const { certifyLinearInconsistency } = await import(moduleUrl('planner.mjs'));
  const { encodeCanonicalGoal, admitProof } = await import(moduleUrl('admission.mjs'));
  const { encodeProof } = await import(moduleUrl('verify.mjs'));
  const problem = readBounded(original, 262144);
  const evidence = readBounded(evidencePath, 1048576);
  if (problem.kind !== 'observable' || evidence.certificate?.kind !== 'inconsistent') {
    throw new Error('this adapter supports only an inconsistent observation system');
  }
  // The goal is derived from the caller-owned input. Never infer it from the proof.
  const system = { variables: problem.dimension, matrix: problem.rows, rhs: problem.rhs };
  const expected = encodeCanonicalGoal({ type: 'linearSystemInconsistent', system });
  const start = performance.now();
  const proof = encodeProof(certifyLinearInconsistency(system, { left: evidence.certificate.left }));
  const built = performance.now();
  const result = admitProof(Buffer.from(proof, 'utf8'), Buffer.from(expected, 'utf8'));
  const checked = performance.now();
  if (result.status !== 'established') {
    console.log(JSON.stringify(result));
    process.exitCode = 2;
    return;
  }
  writeFileSync(output, proof, { flag: 'wx' });
  console.log(JSON.stringify({
    ...result,
    scope: 'observation inconsistency only',
    plan_ms: built - start,
    admit_ms: checked - built,
  }));
}

try {
  await main(process.argv.slice(2));
} catch (error) {
  console.log(JSON.stringify({ status: 'open', reason: String(error.message) }));
  process.exitCode = 2;
}
