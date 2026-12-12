import { closeSync, fstatSync, openSync, readSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const WIRE_BYTES = 1 << 20;
const MAX_OPERATIONS = 200_000;
const DEFAULT_RUNTIME = fileURLToPath(new URL('../proof-runtime/', import.meta.url));

class DiscoveryError extends Error {
  constructor(code, message) {
    super(message);
    this.code = code;
  }
}

function boundedInteger(value, minimum, maximum, name) {
  if (!Number.isInteger(value) || value < minimum || value > maximum) {
    throw new DiscoveryError('INVALID_INPUT', name + ' is outside its supported range');
  }
  return value;
}

function readBoundedFile(path) {
  const descriptor = openSync(path, 'r');
  try {
    const stat = fstatSync(descriptor);
    if (!stat.isFile() || stat.size > WIRE_BYTES) {
      throw new DiscoveryError('RESOURCE_LIMIT', 'expected a regular file of at most 1 MiB');
    }
    const buffer = Buffer.alloc(WIRE_BYTES + 1);
    let offset = 0;
    while (offset < buffer.length) {
      const count = readSync(descriptor, buffer, offset, buffer.length - offset);
      if (count === 0) break;
      offset += count;
    }
    if (offset > WIRE_BYTES) throw new DiscoveryError('RESOURCE_LIMIT', 'input file grew beyond 1 MiB');
    return buffer.subarray(0, offset);
  } finally {
    closeSync(descriptor);
  }
}

function loadRuntime(runtimePath) {
  return Promise.all(['exact.mjs', 'planner.mjs', 'admission.mjs', 'verify.mjs', 'ldl-verifier.mjs']
    .map(name => import(pathToFileURL(resolve(runtimePath, name)).href)));
}

const clock = () => process.hrtime.bigint();
const elapsed = start => Number(clock() - start);
const bytes = text => Buffer.from(text, 'utf8');
const sha256 = content => createHash('sha256').update(content).digest('hex');

function arithmetic(exact, maximum) {
  let operations = 0;
  let peakComponentBits = 0;
  function account() {
    if (operations === maximum) throw new DiscoveryError('RESOURCE_LIMIT', 'local exact operation limit was reached');
    operations += 1;
  }
  function apply(operation) {
    return (left, right) => {
      account();
      const result = operation(left, right);
      const width = Math.max(...result.map(value => (value < 0n ? -value : value).toString(2).length));
      peakComponentBits = Math.max(peakComponentBits, width);
      return result;
    };
  }
  return {
    add: apply(exact.add),
    subtract: apply(exact.subtract),
    multiply: apply(exact.multiply),
    divide: apply(exact.divide),
    greaterThan(left, right) {
      // Meter the checked subtraction, which also bounds the comparison cross-products.
      return exact.positive(this.subtract(left, right));
    },
    dot(left, right) {
      let total = exact.ZERO;
      for (let k = 0; k < left.length; k += 1) {
        total = this.add(total, this.multiply(left[k], right[k]));
      }
      return total;
    },
    report: () => ({ operations, peakComponentBits }),
  };
}

function loadTarget(exact, admission, input) {
  const { matrix, epsilon } = exact.record(input, ['matrix', 'epsilon'], 'spectral problem');
  const hessian = exact.readSymmetricMatrix(matrix, 'original matrix');
  const shift = exact.readRational(epsilon, 'epsilon');
  if (exact.positive(exact.negate(shift))) {
    throw new DiscoveryError('INVALID_INPUT', 'epsilon must be nonnegative');
  }
  const original = exact.writeMatrix(hessian);
  const statement = { type: 'matrixLowerBound', matrix: original, lowerBound: exact.writeRational(exact.negate(shift)) };
  const goal = admission.encodeCanonicalGoal(statement);
  return { hessian, shift, original, goal, goalSha256: sha256(bytes(goal)) };
}

function discoverColumns(exact, math, hessian, shift, maxRank) {
  const size = hessian.length;
  // H is symmetric. Each inner array represents one physical column.
  let columns = hessian.map(row => row.slice());
  const squaredNorms = columns.map(column => math.dot(column, column));
  const indices = [];
  const trace = [];
  const eta = math.divide(shift, [4n, 1n]);
  const budgetSquared = math.multiply(eta, eta);
  while (true) {
    let residualSquared = exact.ZERO;
    let largest = exact.ZERO;
    let pivot = -1;
    for (let j = 0; j < size; j += 1) {
      const norm = squaredNorms[j];
      residualSquared = math.add(residualSquared, norm);
      if (math.greaterThan(norm, largest)) {
        largest = norm;
        pivot = j;
      }
    }
    trace.push({ rank: indices.length, residualSquared: exact.writeRational(residualSquared) });
    if (!math.greaterThan(residualSquared, budgetSquared)) {
      return { indices, trace, eta: exact.writeRational(eta), withinBudget: true };
    }
    if (indices.length >= maxRank) {
      return { indices, trace, eta: exact.writeRational(eta), withinBudget: false };
    }
    if (pivot < 0 || indices.includes(pivot)) {
      throw new DiscoveryError('INTERNAL_FAULT', 'exact residual column selection lost independence');
    }
    const direction = columns[pivot];
    indices.push(pivot);
    trace.at(-1).nextOriginalColumn = pivot;
    columns = columns.map((column, j) => {
      if (j === pivot) {
        squaredNorms[j] = exact.ZERO;
        return Array(size).fill(exact.ZERO);
      }
      if (exact.zero(squaredNorms[j])) return column;
      const pairing = math.dot(direction, column);
      if (exact.zero(pairing)) return column;
      const weight = math.divide(pairing, largest);
      // The update is orthogonal to direction, so reuse its exact norm.
      squaredNorms[j] = math.subtract(squaredNorms[j], math.multiply(weight, pairing));
      return column.map((entry, i) => math.subtract(entry, math.multiply(weight, direction[i])));
    });
  }
}

function classifyError(error, stage) {
  if (error?.code === 'RESOURCE_LIMIT') {
    return { status: 'resource_limit', stage, code: error.code, detail: error.message };
  }
  if (error?.code === 'NO_CERTIFICATE') {
    return { status: 'open_obligation', stage, code: error.code, detail: error.message };
  }
  if (stage === 'input' && (error instanceof SyntaxError || ['INVALID_PROOF', 'INVALID_INPUT'].includes(error?.code))) {
    return { status: 'invalid_input', stage, code: 'INVALID_INPUT', detail: error.message };
  }
  return { status: 'internal_fault', stage, code: error?.code ?? 'INTERNAL_FAULT', detail: error.message };
}

function compressedRoute(exact, planner, admission, verifier, target, limits) {
  const math = arithmetic(exact, limits.maxOperations);
  const start = clock();
  let discovery;
  try {
    discovery = discoverColumns(exact, math, target.hessian, target.shift, limits.maxRank);
  } catch (error) {
    return { ...classifyError(error, 'discovery'), discoveryNs: elapsed(start), ...math.report() };
  }
  const discoveryNs = elapsed(start);
  const discovered = {
    discoveredRank: discovery.indices.length, ambientOrder: target.hessian.length,
    indices: discovery.indices, trace: discovery.trace, eta: discovery.eta,
    discoveryNs, ...math.report(),
  };
  if (!discovery.withinBudget) {
    return { ...discovered, status: 'resource_limit', stage: 'discovery', code: 'CORE_RANK_LIMIT',
      openObligation: 'No selected core within the rank limit met the whole-complement budget' };
  }

  // B is sent as the original columns, not as the internal orthogonal residuals.
  const columns = discovery.indices.map(j => target.original[j].slice());
  const planned = clock();
  let proof;
  try {
    proof = verifier.encodeProof(planner.planProof('spectral-core-shift', {
      matrix: target.original, columns, epsilon: exact.writeRational(target.shift), eta: discovery.eta,
    }));
  } catch (error) {
    return { ...discovered, ...classifyError(error, 'construction'), constructionNs: elapsed(planned) };
  }
  const constructionNs = elapsed(planned);
  const replayed = clock();
  const receipt = admission.admitProof(bytes(proof), bytes(target.goal));
  const verificationNs = elapsed(replayed);
  return {
    ...discovered, status: receipt.status, constructionNs, verificationNs,
    proofBytes: Buffer.byteLength(proof), proof, receipt,
  };
}

// A full direct exact LDL decision is the conventional control. For PSD it
// suffices to take unpivoted positive pivots and permit an uncoupled zero.
function fullLdl(exact, math, matrix) {
  const size = matrix.length;
  const lower = matrix.map((_, i) => matrix.map((__, j) => i === j ? exact.ONE : exact.ZERO));
  const diagonal = [];
  const residual = matrix.map(row => row.slice());
  for (let j = 0; j < size; j += 1) {
    const pivot = residual[j][j];
    const coupled = residual[j].findIndex((value, k) => k > j && !exact.zero(value));
    if (exact.positive(exact.negate(pivot)) || (exact.zero(pivot) && coupled !== -1)) {
      const witness = Array(size).fill(exact.ZERO);
      witness[j] = exact.ONE;
      if (exact.zero(pivot)) {
        // For tail coordinates (j,k) use (-(c+1)/(2b), 1), with energy -1.
        const numerator = exact.negate(math.add(residual[coupled][coupled], exact.ONE));
        const denominator = math.add(residual[j][coupled], residual[j][coupled]);
        witness[j] = math.divide(numerator, denominator);
        witness[coupled] = exact.ONE;
      }
      for (let k = j - 1; k >= 0; k -= 1) {
        const col = lower.slice(k + 1).map(row => row[k]);
        witness[k] = exact.negate(math.dot(col, witness.slice(k + 1)));
      }
      return { witness, pivots: j };
    }
    diagonal.push(pivot);
    if (exact.zero(pivot)) continue;
    for (let i = j + 1; i < size; i += 1) lower[i][j] = math.divide(residual[i][j], pivot);
    for (let i = j + 1; i < size; i += 1) {
      for (let k = j + 1; k <= i; k += 1) {
        const update = math.multiply(lower[i][j], residual[k][j]);
        residual[i][k] = math.subtract(residual[i][k], update);
        residual[k][i] = residual[i][k];
      }
    }
  }
  return { lower, diagonal, pivots: size };
}

function directRoute(exact, ldlVerifier, target, limits) {
  const math = arithmetic(exact, limits.maxOperations);
  const started = clock();
  let constructionNs;
  let verificationStarted;
  try {
    const shifted = target.hessian.map((row, i) => row.map((entry, j) =>
      i === j ? math.add(entry, target.shift) : entry));
    const result = fullLdl(exact, math, shifted);
    const certificate = 'witness' in result
      ? { witness: exact.writeVector(result.witness) }
      : { lower: exact.writeMatrix(result.lower), diagonal: exact.writeVector(result.diagonal) };
    constructionNs = elapsed(started);
    verificationStarted = clock();
    if ('witness' in result) {
      const value = math.dot(result.witness, shifted.map(row => math.dot(row, result.witness)));
      if (!exact.positive(exact.negate(value))) {
        throw new DiscoveryError('INTERNAL_FAULT', 'direct witness does not refute the original shifted bound');
      }
      return { status: 'refuted', certificate, quadraticValue: exact.writeRational(value),
        constructionNs, verificationNs: elapsed(verificationStarted), pivots: result.pivots, ...math.report() };
    }
    ldlVerifier.verifyLdl(shifted, certificate, true);
    return { status: 'established', certificate, constructionNs,
      verificationNs: elapsed(verificationStarted), pivots: result.pivots, ...math.report() };
  } catch (error) {
    return { ...classifyError(error, verificationStarted === undefined ? 'construction' : 'verification'),
      ...(verificationStarted === undefined
        ? { constructionNs: elapsed(started) }
        : { constructionNs, verificationNs: elapsed(verificationStarted) }), ...math.report() };
  }
}

export async function analyzeSpectral(input, options = {}) {
  const started = clock();
  try {
    const [exact, planner, admission, verifier, ldlVerifier] = await loadRuntime(options.runtimePath ?? DEFAULT_RUNTIME);
    const target = loadTarget(exact, admission, input);
    const maxRank = boundedInteger(options.maxCoreRank ?? target.hessian.length, 0, target.hessian.length, 'maxCoreRank');
    const maxOperations = boundedInteger(options.maxOperations ?? MAX_OPERATIONS, 1, MAX_OPERATIONS, 'maxOperations');
    const mode = options.mode ?? 'both';
    if (!['both', 'p22c', 'direct', 'first'].includes(mode)) throw new DiscoveryError('INVALID_INPUT', 'unknown mode');
    const parsedNs = elapsed(started);
    const routes = {};
    if (mode !== 'direct') routes.p22c = compressedRoute(exact, planner, admission, verifier, target, { maxRank, maxOperations });
    if (mode !== 'p22c' && (mode !== 'first' || routes.p22c.status !== 'established')) {
      routes.direct = directRoute(exact, ldlVerifier, target, { maxRank, maxOperations });
    }
    return { format: 'riemann-encabulator/spectral-discovery-v1', goal: target.goal, goalSha256: target.goalSha256,
      limits: { maxCoreRank: maxRank, maxOperationsPerRoute: maxOperations, maxInputBytes: WIRE_BYTES },
      parsedNs, routes, totalNs: elapsed(started) };
  } catch (error) {
    return classifyError(error, 'input');
  }
}

async function main(args) {
  if (args.length === 0 || args[0] === '--help') {
    process.stdout.write('node spectral.mjs <problem.json> [--runtime DIRECTORY] [--mode both|p22c|direct|first] [--max-operations N] [--max-core-rank N]\n');
    return;
  }
  const [path, ...rest] = args;
  const options = {};
  const labels = new Map([
    ['--runtime', 'runtimePath'], ['--mode', 'mode'], ['--max-operations', 'maxOperations'], ['--max-core-rank', 'maxCoreRank'],
  ]);
  if (rest.length % 2 !== 0) throw new DiscoveryError('INVALID_INPUT', 'an option is missing its value');
  for (let i = 0; i < rest.length; i += 2) {
    const label = labels.get(rest[i]);
    if (label === undefined || Object.hasOwn(options, label)) {
      throw new DiscoveryError('INVALID_INPUT', 'an option is unknown or repeated');
    }
    options[label] = rest[i].startsWith('--max-') ? Number(rest[i + 1]) : rest[i + 1];
  }
  const content = readBoundedFile(path);
  let text;
  try {
    text = new TextDecoder('utf-8', { fatal: true, ignoreBOM: true }).decode(content);
  } catch {
    throw new DiscoveryError('INVALID_INPUT', 'input is not valid UTF-8');
  }
  const report = await analyzeSpectral(JSON.parse(text), options);
  process.stdout.write(JSON.stringify(report, null, 2) + '\n');
  if (!Object.hasOwn(report, 'routes')) process.exitCode = 1;
}

if (process.argv[1] && import.meta.url === pathToFileURL(resolve(process.argv[1])).href) {
  try {
    await main(process.argv.slice(2));
  } catch (error) {
    process.stdout.write(JSON.stringify(classifyError(error, 'input'), null, 2) + '\n');
    process.exitCode = 1;
  }
}
