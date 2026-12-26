import { fork } from 'node:child_process';
import { closeSync, fstatSync, mkdtempSync, openSync, readSync, realpathSync, rmSync, writeFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { pathToFileURL } from 'node:url';
import { WASI } from 'node:wasi';

const MAX_WIRE_BYTES = 1_048_576;
const MAX_MODULE_BYTES = 16 * MAX_WIRE_BYTES;
const MAX_COMPILED_MODULES = 2;
const compiledModules = new Map();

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

function verifiedModule(path) {
  const bytes = readRegular(path, MAX_MODULE_BYTES);
  const key = createHash('sha256').update(bytes).digest('hex');
  if (compiledModules.has(key)) {
    const compiled = compiledModules.get(key);
    compiledModules.delete(key);
    compiledModules.set(key, compiled);
    return compiled;
  }
  const compiled = WebAssembly.compile(bytes).catch(error => {
    if (compiledModules.get(key) === compiled) compiledModules.delete(key);
    throw error;
  });
  compiledModules.set(key, compiled);
  if (compiledModules.size > MAX_COMPILED_MODULES) compiledModules.delete(compiledModules.keys().next().value);
  return compiled;
}

/** Repeated WASI starts can terminate a Node 22 host. Keep one start per
 * process there, including when a caller imports the launcher for a batch. */
export async function runWasiVerifier(args, streams = {}) {
  if (!process.versions.node.startsWith('22.')) return runLocal(args, streams);
  return new Promise((resolve, reject) => {
    const child = fork(new URL(import.meta.url), ['--single-call', ...args], {
      execArgv: ['--disable-warning=ExperimentalWarning'],
      stdio: [streams.stdin ?? 0, streams.stdout ?? 1, streams.stderr ?? 2, 'ipc'],
    });
    let reply;
    child.once('message', message => { reply = message; });
    child.once('error', reject);
    child.once('close', (code, signal) => {
      if (code !== 0 || !reply) return reject(new Error(`WASI host exited without a result (${signal ?? code})`));
      if (reply.error) {
        const error = reply.error.phase ? new WireLimit(reply.error.phase) : new Error(reply.error.message);
        return reject(Object.assign(error, reply.error));
      }
      if (!Number.isInteger(reply.status)) return reject(new Error('Invalid WASI host result'));
      resolve(reply.status);
    });
  });
}

async function runLocal([module, command, ...sources], streams = {}) {
  const layouts = new Map([
    ['policy', []],
    ['linear-policy', []],
    ['sparse-policy', []],
    ['optimum-policy', []],
    ['bounds-policy', []],
    ['conditional-policy', []],
    ['inspect', ['proof', 'policy']],
    ['verify', ['proof', 'goal', 'policy']],
    ['verify-sparse', ['proof', 'goal', 'policy']],
    ['verify-conditional', ['proof', 'goal', 'policy']],
  ]);
  const phases = layouts.get(command);
  if (!module || !phases || phases.length !== sources.length) {
    throw new Error('usage: node wasm.mjs <verifier.wasm> policy | sparse-policy | linear-policy | optimum-policy | bounds-policy | conditional-policy | inspect <proof.json> <policy.json> | verify|verify-sparse <proof.json> <goal.json> <policy.json> | verify-conditional <proof.json> <sequent.json> <policy.json>');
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
      stdin: streams.stdin ?? 0,
      stdout: streams.stdout ?? 1,
      stderr: streams.stderr ?? 2,
      returnOnExit: true,
    });
    const instance = await WebAssembly.instantiate(await verifiedModule(module), wasi.getImportObject());
    return wasi.start(instance);
  } finally {
    rmSync(scratch, { recursive: true, force: true });
  }
}

function invokedDirectly() {
  if (!process.argv[1]) return false;
  try {
    return pathToFileURL(realpathSync(process.argv[1])).href === import.meta.url;
  } catch {
    return false;
  }
}

const direct = import.meta.main ?? invokedDirectly();
if (direct && process.send && process.argv[2] === '--single-call') {
  // Keep the numeric verifier status separate from launcher exceptions
  // and from the verifier's own output on the caller's file descriptors.
  try {
    process.send({ status: await runLocal(process.argv.slice(3)) });
  } catch (error) {
    process.send({ error: { ...error, name: error.name, message: error.message } });
  }
} else if (direct) {
  try {
    process.exitCode = await runLocal(process.argv.slice(2));
  } catch (error) {
    const limited = error instanceof WireLimit;
    process.stdout.write(`${JSON.stringify({
      status: limited ? 'resource_limit' : 'input_error', phase: limited ? error.phase : 'wasm_host', message: error.message,
    })}\n`);
    process.exitCode = limited ? 1 : 2;
  }
}
