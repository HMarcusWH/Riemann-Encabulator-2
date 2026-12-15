import { array, divide, readRational, record, requireThat, writeWireRational } from '../exact.mjs';
import { adjointOperator, composeOperators } from './operators.mjs';

const zeros = n => Array(n).fill(0n);
const sum = xs => xs.reduce((a, b) => a + b, 0n);
const encode = den => x => writeWireRational(divide([x, 1n], [den, 1n]));
const dot = (a, b) => a.reduce((acc, x, i) => acc + x * b[i], 0n);
function gcd(a, b) {
  while (b) [a, b] = [b, a % b];
  return a;
}
function integer(value) {
  const [x, d] = readRational(value, 'scaled entry');
  requireThat(d === 1n && value.length <= 48, 'expected a bounded integer');
  return x;
}

function source(problem) {
  const { labels, population, cutoff, denominator, rows } =
    record(problem, ['labels', 'population', 'cutoff', 'denominator', 'rows'], 'signed family');
  const den = integer(denominator);
  requireThat(den > 0n, 'scale must be positive');
  requireThat(Array.isArray(labels) && labels.length > 0 && labels.length <= 1024, 'invalid label count');
  const n = labels.length;
  array(labels, n, 'labels');
  requireThat(labels.every((x, i) => Number.isInteger(x) && x <= 1024 && x > (labels[i - 1] ?? 0)),
    'labels must be positive, strictly increasing and at most 1024');
  requireThat(Number.isSafeInteger(population) && population >= n, 'invalid starting population');
  requireThat(Number.isInteger(cutoff) && cutoff >= 1 && cutoff <= 102400, 'invalid cutoff');
  array(rows, n, 'rows');
  requireThat(Array.isArray(rows[0]) && rows[0].length > 0 && rows[0].length <= 96, 'invalid width');
  const width = rows[0].length;
  return { labels, population, cutoff, den, n, width,
    rows: rows.map(row => array(row, width, 'signed row').map(integer)) };
}

// Evaluate sum over a != b != c using only pair Gram entries. Restricted
// subsets retain the population of allowed starts in the original problem.
function trace(indices, population, gram) {
  let total = 0n;
  let norm = 0n;
  let energy = 0n;
  let cross = 0n;
  const factor = BigInt(population) - 2n;
  for (const i of indices) {
    const v = gram[i][i];
    norm += v;
    let projection = 0n;
    for (const j of indices) {
      const t = gram[i][j];
      projection += t;
      cross += t * t;
    }
    energy += projection;
    total += factor * (projection * projection - 4n * v * projection + 2n * v * v) - 2n * v * v;
  }
  return total + factor * norm * energy + cross + norm * norm;
}

function traceSplit(labels, population, gram, end, encodeTrace) {
  const restricted = Array.from({ length: end + 1 }, () => []);
  labels.forEach((d, i) => {
    for (let k = d; k <= end; k += d) restricted[k].push(i);
  });
  const a = restricted.map(set => trace(set, population, gram));
  for (let k = 1; k <= end; k++) {
    for (let m = k + k; m <= end; m += k) a[m] -= a[k];
  }
  return a.slice(1).map(encodeTrace);
}

// Reconstruct the low bins without computing any LCM. For a common divisor
// q of both labels, multiply their reduced indices then correct by all k|q.
function lowBins(labels, gram, end) {
  const max = labels.at(-1);
  const mu = Array(max + 1).fill(0);
  mu[1] = 1;
  const bins = zeros(end + 1);
  const raw = zeros(end + 1);
  for (let q = 1; q <= max; q++) {
    for (let m = q + q; m <= max; m += q) mu[m] -= mu[q];
    const active = [];
    labels.forEach((d, i) => { if (d % q === 0) active.push(i); });
    const convolution = new Map();
    for (const i of active) {
      for (const j of active) {
        const pos = labels[i] * labels[j] / q;
        if (pos > end) break;
        convolution.set(pos, (convolution.get(pos) ?? 0n) + gram[i][j]);
      }
    }
    for (let k = 1; k <= q; k++) {
      if (!mu[k] || q % k) continue;
      for (const [pos, value] of convolution) {
        if (pos * k <= end) bins[pos * k] += BigInt(mu[k]) * value;
        if (k === 1) raw[pos] += value;
      }
    }
  }
  return { bins, changed: bins.filter((x, i) => x !== raw[i]).length };
}

export function aggregateSignedCorrelation(problem, { maxProducts = 60000000, traceCutoff = 0 } = {}) {
  const { labels, population, rows, den, n, cutoff, width } = source(problem);
  requireThat(Number.isInteger(traceCutoff) && traceCutoff >= 0 && traceCutoff <= 16384, 'invalid trace cutoff');
  const products = width * n * (n + 1) / 2 + n * width * width;
  requireThat(Number.isInteger(maxProducts) && maxProducts <= 60000000 && products <= maxProducts,
    'Gram product budget exhausted', 'RESOURCE_LIMIT');
  const gram = Array.from({ length: n }, () => zeros(n));
  const grouped = new Map();
  for (let i = 0; i < n; i++) {
    for (let j = 0; j <= i; j++) {
      const key = labels[i] * labels[j] / gcd(labels[i], labels[j]);
      const value = dot(rows[i], rows[j]);
      gram[i][j] = gram[j][i] = value;
      grouped.set(key, (grouped.get(key) ?? 0n) + (i === j ? value : 2n * value));
    }
  }
  const { bins, changed } = lowBins(labels, gram, cutoff);
  bins.forEach((v, k) => requireThat(v === (grouped.get(k) ?? 0n), 'divisor reassembly failed'));
  const columns = Array.from({ length: width }, (_, j) => rows.map(row => row[j]));
  const x = columns.map(sum);
  const energy = dot(x, x);
  requireThat(energy === sum([...grouped.values()]), 'signed energy mismatch');
  const low = sum(bins);
  const quadratic = encode(den ** 2n);
  const quartic = encode(den ** 4n);
  return {
    population, active: n, products, correctionBins: changed,
    grouped: [...grouped].sort(([a], [b]) => a - b).map(([k, v]) => [k, quadratic(v)]),
    lowBins: bins.slice(1).map(quadratic), low: quadratic(low), high: quadratic(energy - low),
    energy: quadratic(energy), crossProducts: columns.map(a => columns.map(b => quadratic(dot(a, b)))),
    q2: quartic(trace(labels.map((_, i) => i), population, gram)),
    q2Bins: traceSplit(labels, population, gram, traceCutoff, quartic),
  };
}

// Rectangular off-diagonal tiles are ordered. Reflect the result, not the
// factors, when reconstructing the lower triangle.
export function* gramTiles(problem) {
  const { rows, width, den } = source(problem);
  for (let start = 0; start < rows.length; start += 24) {
    const batch = rows.slice(start, start + 24);
    const blocks = [];
    for (let offset = 0; offset < width; offset += 24) {
      const columns = Math.min(24, width - offset);
      const entries = [];
      batch.forEach((r, row) => {
        r.slice(offset, offset + columns).forEach((value, column) => {
          if (value) entries.push({ row, column, coefficient: encode(den)(value) });
        });
      });
      blocks.push({ rows: batch.length, columns, entries });
    }
    for (const [i, factor] of blocks.entries()) {
      const left = adjointOperator(factor);
      for (let j = i; j < blocks.length; j++) {
        const right = blocks[j];
        yield { start, row: i * 24, column: j * 24, left, right, target: composeOperators(left, right) };
      }
    }
  }
}
