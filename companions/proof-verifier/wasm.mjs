import { closeSync, fstatSync, mkdtempSync, openSync, readSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { WASI } from 'node:wasi';

const MAX_WIRE_BYTES = 1_048_576;
const MAX_MODULE_BYTES = 16 * MAX_WIRE_BYTES;

function readRegular(path, cap) {
  const file = openSync(path, 'r');
  try {
    const metadata = fstatSync(file);
    if (!metadata.isFile() || metadata.size > cap) throw new RangeError('expected a bounded regular file');
    const bytes = Buffer.alloc(cap + 1);
    let length = 0;
    while (length < bytes.length) {
      const count = readSync(file, bytes, length, bytes.length - length);
      if (count === 0) break;
      length += count;
    }
    if (length > cap) throw new RangeError('file exceeds its byte limit');
    return bytes.subarray(0, length);
  } finally {
    closeSync(file);
  }
}

async function main([module, command, ...sources]) {
  if (!module || !((command === 'policy' && sources.length === 0) || (command === 'verify' && sources.length === 3))) {
    throw new Error('usage: node wasm.mjs <verifier.wasm> policy | verify <proof.json> <goal.json> <policy.json>');
  }
  const scratch = mkdtempSync(join(tmpdir(), 'encabulator-wasi-'));
  try {
    const names = ['proof.json', 'goal.json', 'policy.json'];
    sources.forEach((source, i) => writeFileSync(join(scratch, names[i]), readRegular(source, MAX_WIRE_BYTES), { flag: 'wx' }));
    const wasi = new WASI({
      version: 'preview1',
      args: ['encabulator-proof-verifier', command, ...names.slice(0, sources.length).map(name => `/input/${name}`)],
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
  process.stdout.write(`${JSON.stringify({ status: 'input_error', phase: 'wasm_host', message: error.message })}\n`);
  process.exitCode = 2;
}
