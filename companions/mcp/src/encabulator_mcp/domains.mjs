// Only the Python worker provides the installed runtime and transient weight path.
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { pathToFileURL } from 'node:url';

const [runtime, weights] = process.argv.slice(2);
const catalog = JSON.parse(readFileSync(new URL('./domains.json', import.meta.url), 'utf8'));
const request = JSON.parse(readFileSync(0, 'utf8'));
const { readRational, writeRational, requireThat } = await import(pathToFileURL(join(runtime, 'exact.mjs')));

function bytes(text) {
  requireThat(typeof text === 'string', 'expected literal UTF-8 text');
  return Buffer.from(text, 'utf8');
}

function serialize(_key, value) {
  if (typeof value === 'bigint') return String(value);
  if (Array.isArray(value) && value.length === 2 && value.every(x => typeof x === 'bigint')) {
    return writeRational(value);
  }
  if (typeof value === 'number') requireThat(Number.isSafeInteger(value), 'unsafe numeric result');
  requireThat(typeof value !== 'function', 'unsupported callable result');
  return value;
}

// Select module and function names exclusively from our reviewed local table.
// A newly exported function stays inaccessible until its signature is registered.
async function load(domain) {
  const name = Object.keys(catalog).find(key => key === domain);
  requireThat(name !== undefined, 'unknown domain');
  return import(pathToFileURL(join(runtime, 'domains', name + '.mjs')));
}

function checkStream(fn, stream) {
  requireThat(stream && weights, 'missing private weight stream');
  let work = 0;
  fn(stream, weights, units => { work += units; }, read => {
    for (let i = 0; i < stream.count; i++) read();
  });
  return { ...stream, work };
}

async function invoke({ domain, operation, args, stream }) {
  const api = await load(domain);
  const name = Object.keys(catalog[domain]).find(key => key === operation);
  requireThat(name && typeof api[name] === 'function', 'unknown operation');
  const fn = api[name];
  const signature = catalog[domain][name];
  requireThat(Array.isArray(args) && args.length <= signature.length &&
    args.length >= signature.filter(v => !v.endsWith('?')).length, 'wrong argument count');

  if (domain === 'word-compression') {
    const index = signature.length - 1;
    const options = args[index] === undefined ? {} : args[index];
    const allowed = name === 'evaluateWordSum' ? ['work', 'route'] : ['work'];
    requireThat(options && typeof options === 'object' && !Array.isArray(options) &&
      Object.keys(options).every(k => allowed.includes(k)), 'invalid word options');
    requireThat(!Object.hasOwn(args[0], 'weightStream'), 'supply weight_runs instead of weightStream');
    if (stream) {
      requireThat(weights, 'missing private weight stream');
      args[0] = { ...args[0], weightStream: stream };
      args[index] = { ...options, weightsFile: weights };
    }
  }
  if (name === 'readStream') return checkStream(fn, stream);

  // Convert the handful of internal exact values, closures, iterators and byte
  // inputs to JSON data here. Never deserialize executable callbacks.
  if (domain === 'algebra') {
    if (name === 'monic' || name === 'trim') return fn(api.readPolynomial(args[0]));
    if (name === 'dividePolynomial' || name === 'multiplyPolynomials') {
      return fn(...args.map(api.readPolynomial));
    }
    if (name === 'evaluate') return fn(api.readPolynomial(args[0]), readRational(args[1], 'point'));
  }
  if (signature[0] === 'sourceText' || name === 'inspectGoal') args[0] = bytes(args[0]);
  if (name === 'prepareTypedGoal') {
    const { formula, goalSha256, admit } = fn(bytes(args[0]));
    const out = { formula, goalSha256 };
    if (args.length === 2) out.admission = admit(bytes(args[1]));
    return out;
  }
  if (name === 'gramTiles') {
    const tiles = [];
    let size = 0;
    for (const tile of fn(...args)) {
      size += Buffer.byteLength(JSON.stringify(tile, serialize)) + 1;
      requireThat(size <= 500 * 1024, 'tile result exceeds the MCP output budget');
      tiles.push(tile);
    }
    return tiles;
  }
  if (name === 'graphWork') {
    const charge = fn(args[0]);
    const charges = args.length === 1 || args.length === 0 ? [] : args[1];
    requireThat(Array.isArray(charges), 'expected a charge list');
    let used = 0;
    for (const amount of charges) {
      requireThat(Number.isSafeInteger(amount) && amount >= 0, 'invalid work charge');
      charge(amount);
      used += amount;
    }
    return { used };
  }
  if (name === 'filterArithmetic') {
    const m = fn(args[0]);
    const scalars = args.length < 2 ? [] : args[1].map(m.scalar);
    return { limits: m.limits, scalars, work: m.work };
  }
  if (name === 'readPositiveRealProblem') return fn(args[0], api.filterArithmetic(args[1]));
  if (name === 'evaluatePositiveReal' || name === 'evaluateBounds') {
    const m = api.filterArithmetic(args[signature.length - 1]);
    const problem = api.readPositiveRealProblem(args[0], m);
    if (name === 'evaluateBounds') return fn(problem, args[1], m);
    requireThat(typeof args[2] === 'boolean', 'requireOptimum must be boolean');
    return fn(problem, args[1], m, args[2]);
  }
  if (domain === 'filter-bernstein') {
    const m = (await load('positive-real')).filterArithmetic(args[2]);
    const vector = v => {
      requireThat(Array.isArray(v) && v.length >= 1 && v.length <= 24, 'expected 1 to 24 coefficients');
      return v.map(m.scalar);
    };
    if (name === 'checkBernstein') fn(vector(args[0]), args[1], m);
    else {
      requireThat(Array.isArray(args[0]) && args[0].length >= 1 && args[0].length <= 2, 'expected duals');
      const duals = args[0].map(d => {
        requireThat(['-1', '1'].includes(d.sign), 'invalid dual sign');
        return { ...d, moments: vector(d.moments) };
      });
      fn(duals, m.scalar(args[1]), m);
    }
    return true;
  }
  return fn(...args);
}

try {
  const result = await invoke(request);
  requireThat(result !== undefined, 'missing domain result');
  const encoded = JSON.stringify({ result }, serialize);
  requireThat(Buffer.byteLength(encoded) <= 511 * 1024, 'domain result exceeds the MCP output budget');
  process.stdout.write(encoded);
} catch (error) {
  // Native runtime exceptions may include private worker paths.
  const reason = error.name === 'ProofError' ? error.message : 'Malformed arguments or domain capacity exceeded';
  process.stdout.write(JSON.stringify({ error: reason.slice(0, 320) }));
}
