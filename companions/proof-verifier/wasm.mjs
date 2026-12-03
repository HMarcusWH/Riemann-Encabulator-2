import { closeSync, fstatSync, mkdtempSync, openSync, readSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { WASI } from 'node:wasi';

const MAX_WIRE_BYTES = 1_048_576;
const MAX_MODULE_BYTES = 16 * MAX_WIRE_BYTES;

class WireLimit extends Error {
  constructor(phase) {
    super('wire byte budget exceeded');
    this.phase = phase;
  }
}

function readRegular(path, cap, phase) {
  const file = openSync(path, 'r');
  try {
    const metadata = fstatSync(file);
    if (!metadata.isFile()) throw new Error('expected a regular file');
    const oversized = () => phase ? new WireLimit(phase) : new RangeError('module byte budget exceeded');
    if (metadata.size > cap) throw oversized();
    const bytes = Buffer.alloc(Math.min(metadata.size, cap) + 1);
    let length = 0;
    while (length < bytes.length) {
      const count = readSync(file, bytes, length, bytes.length - length);
      if (count === 0) break;
      length += count;
    }
    if (length > cap) throw oversized();
    if (length === bytes.length) throw new Error('file grew during read');
    return bytes.subarray(0, length);
  } finally {
    closeSync(file);
  }
}

async function main([module, command, ...sources]) {
  const layouts = new Map([
    ['policy', []],
    ['conditional-policy', []],
    ['inspect', ['proof', 'policy']],
    ['verify', ['proof', 'goal', 'policy']],
    ['verify-conditional', ['proof', 'goal', 'policy']],
  ]);
  const phases = layouts.get(command);
  if (!module || !phases || phases.length !== sources.length) {
    throw new Error('usage: node wasm.mjs <verifier.wasm> policy | conditional-policy | inspect <proof.json> <policy.json> | verify <proof.json> <goal.json> <policy.json> | verify-conditional <proof.json> <sequent.json> <policy.json>');
  }
  const scratch = mkdtempSync(join(tmpdir(), 'encabulator-wasi-'));
  try {
    const names = phases.map(phase => phase + '.json');
    sources.forEach((source, i) => writeFileSync(join(scratch, names[i]),
      readRegular(source, MAX_WIRE_BYTES, phases[i]), { flag: 'wx' }));
    const wasi = new WASI({
      version: 'preview1',
      args: ['encabulator-proof-verifier', command, ...names.map(name => `/input/${name}`)],
      env: {},
      preopens: { '/input': scratch },
      returnOnExit: true,
    });
    const { instance } = await WebAssembly.instantiate(readRegular(module, MAX_MODULE_BYTES), wasi.getImportObject());
    process.exitCode = wasi.start(instance);
  } finally {
    rmSync(scratch, { recursive: true, force: true });
  }
}

try {
  await main(process.argv.slice(2));
} catch (error) {
  const limited = error instanceof WireLimit;
  process.stdout.write(`${JSON.stringify({
    status: limited ? 'resource_limit' : 'input_error', phase: limited ? error.phase : 'wasm_host', message: error.message,
  })}\n`);
  process.exitCode = limited ? 1 : 2;
}
