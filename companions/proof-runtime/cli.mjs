import { closeSync, fstatSync, openSync, readSync } from 'node:fs';
import { MAX_WIRE_BYTES, ProofError, decodeProof, encodeProof, verifyProof } from './verify.mjs';

function readBytes(path) {
  const fd = openSync(path, 'r');
  try {
    const info = fstatSync(fd);
    if (!info.isFile() || info.size > MAX_WIRE_BYTES) throw new ProofError('RESOURCE_LIMIT', 'expected a bounded regular file');
    const content = Buffer.alloc(MAX_WIRE_BYTES + 1);
    let length = 0;
    while (length < content.length) {
      const received = readSync(fd, content, length, content.length - length);
      if (received === 0) break;
      length += received;
    }
    if (length > MAX_WIRE_BYTES) throw new ProofError('RESOURCE_LIMIT', 'file exceeds the wire size budget');
    return content.subarray(0, length);
  } finally {
    closeSync(fd);
  }
}

function readText(path) {
  return new TextDecoder('utf-8', { fatal: true, ignoreBOM: true }).decode(readBytes(path));
}

async function main(args) {
  const [operation, first, second] = args;
  if (operation === 'machine' && args.length === 1) {
    const { machineResponses } = await import('./machine.mjs');
    for await (const result of machineResponses(process.stdin)) {
      await new Promise((resolve, reject) => {
        process.stdout.write(`${JSON.stringify(result)}\n`, error => error ? reject(error) : resolve());
      });
    }
  } else if (operation === 'build-goal' && args.length === 2) {
    const { buildTypedGoal } = await import('./domains/typed-target.mjs');
    process.stdout.write(buildTypedGoal(JSON.parse(readText(first))).goal);
  } else if (operation === 'show-goal' && args.length === 2) {
    const { inspectGoal } = await import('./domains/typed-target.mjs');
    process.stdout.write(inspectGoal(readBytes(first)).formula + '\n');
  } else if (operation === 'verify' && (args.length === 2 || args.length === 3)) {
    const proof = decodeProof(readText(first));
    const expected = second === undefined ? undefined : JSON.parse(readText(second));
    process.stdout.write(`${JSON.stringify(verifyProof(proof, expected), null, 2)}\n`);
  } else if (operation === 'admit' && args.length === 3) {
    const { admitProof } = await import('./admission.mjs');
    const outcome = admitProof(readBytes(first), readBytes(second));
    process.stdout.write(`${JSON.stringify(outcome, null, 2)}\n`);
    if (outcome.status !== 'established') process.exitCode = 1;
  } else if (operation === 'plan' && args.length === 3) {
    const { planProof } = await import('./planner.mjs');
    process.stdout.write(encodeProof(planProof(first, JSON.parse(readText(second)))));
  } else {
    throw new ProofError('USAGE', 'node cli.mjs build-goal <expression.json>\nnode cli.mjs show-goal <canonical-goal.json>\nnode cli.mjs verify <proof.json> [expected.json]\nnode cli.mjs admit <proof.json> <canonical-goal.json>\nnode cli.mjs plan <affine-quadratic|signed-gram|positive-definite|spectral-core-shift|spectral-complement-budget|linear-program|linear-inconsistency|sum-of-squares|singular-schur|stopping-cover|strict-high-path> <input.json>\nnode cli.mjs machine');
  }
}

try {
  await main(process.argv.slice(2));
} catch (error) {
  const code = error instanceof ProofError ? error.code : 'INPUT_ERROR';
  process.stderr.write(`${code}: ${error.message}\n`);
  process.exitCode = 1;
}
