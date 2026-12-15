// Finite real-part-positive polynomial filters. Witnesses supply box vectors,
// never unchecked moments, shifted matrices, or elimination factors.
import { checkBernstein, checkContactBounds } from './filter-bernstein.mjs';
import {
  ONE, ZERO, MAX_DIMENSION, MAX_RATIONAL_DIGITS, add, array, divide, equal, multiply, negate,
  positive, readRational, record, requireThat, subtract, writeRational, zero,
} from '../exact.mjs';

export const FILTER_CEILINGS = Object.freeze({
  maxWireBytes: 1_048_576, maxDepth: 12, maxNodes: 131_072, maxSteps: 64,
  maxDimension: MAX_DIMENSION, maxInputDigits: MAX_RATIONAL_DIGITS, maxComponentBits: 16_384, maxWork: 1_000_000,
});
const abs = x => x[0] < 0n ? negate(x) : x;
const signOf = (sign, value) => sign === '-1' ? negate(value) : value;
const TWO = [2n, 1n];
const MAX_ROWS = 4096;
const reject = (ok, message) => requireThat(ok, message, 'REJECTED');
const budget = (ok, message) => requireThat(ok, message, 'RESOURCE_LIMIT');

// Count one shared, deterministic work budget. Test caller-selected component
// width on unreduced pairs, matching exact.mjs and the portable Rust verifier.
export function filterArithmetic(overrides = {}) {
  const limits = { ...FILTER_CEILINGS, ...overrides };
  record(limits, Object.keys(FILTER_CEILINGS), 'filter limits');
  for (const [name, cap] of Object.entries(FILTER_CEILINGS)) {
    requireThat(Number.isSafeInteger(limits[name]) && limits[name] > 0 && limits[name] <= cap, 'invalid filter limit');
  }
  let work = 0;
  function tick() {
    budget(++work <= limits.maxWork, 'filter work limit exceeded');
  }
  const bits = BigInt(limits.maxComponentBits);
  function width(n, d) {
    budget(((n < 0n ? -n : n) >> bits) === 0n && ((d < 0n ? -d : d) >> bits) === 0n, 'filter bit limit exceeded');
  }
  function scalar(text) {
    tick();
    const pair = readRational(text, 'filter scalar');
    budget(text.split('/').every(part => part.replace('-', '').length <= limits.maxInputDigits), 'filter digit limit exceeded');
    width(...pair);
    return pair;
  }
  const strict = limits.maxComponentBits < FILTER_CEILINGS.maxComponentBits;
  function sum(x, y, minus = false) {
    tick();
    if (strict) width(x[0] * y[1] + x[1] * (minus ? -y[0] : y[0]), x[1] * y[1]);
    return minus ? subtract(x, y) : add(x, y);
  }
  function product(x, y) {
    tick();
    if (zero(x) || zero(y)) return ZERO;
    if (strict) width(x[0] * y[0], x[1] * y[1]);
    if (equal(x, ONE)) return y;
    if (equal(y, ONE)) return x;
    return multiply(x, y);
  }
  function quotient(x, y) {
    tick();
    if (strict) width(x[0] * y[1], x[1] * y[0]);
    return divide(x, y);
  }
  return {
    limits, tick, scalar, add: sum, sub: (x, y) => sum(x, y, true), mul: product, div: quotient,
    get work() { return work; },
  };
}

export function readPositiveRealProblem(raw, arithmetic) {
  const { kind, rows, columns, signs, rowMajor } = record(raw,
    ['kind', 'rows', 'columns', 'signs', 'rowMajor'], 'positive-real problem');
  requireThat(kind === 'positiveRealHingeV1', 'unexpected positive-real problem kind');
  requireThat(Number.isSafeInteger(rows) && rows > 0 && Number.isSafeInteger(columns) && columns > 0,
    'positive matrix dimensions required');
  budget(rows <= MAX_ROWS && columns <= arithmetic.limits.maxDimension, 'filter shape exceeds capacity');
  requireThat(Array.isArray(signs) && (signs.length === 1 && (signs[0] === '-1' || signs[0] === '1')
    || signs.length === 2 && signs[0] === '-1' && signs[1] === '1'), 'expected sorted string signs');
  array(rowMajor, rows * columns, 'rowMajor');
  return { rows, columns, signs, entries: rowMajor.map(arithmetic.scalar) };
}

function checkBoundary(a, boundary, m) {
  reject(equal(a[0], ONE), 'filter must have constant term one');
  requireThat(typeof boundary === 'string', 'boundary must be a string');
  requireThat(boundary === 'l1' || boundary === 'chebyshev', 'unsupported boundary method', 'UNSUPPORTED_GOAL');
  let bound = ZERO;
  for (let j = 1; j < a.length; j++) {
    const magnitude = abs(a[j]);
    bound = m.add(bound, boundary === 'l1' ? magnitude : m.mul([BigInt(j * j), 1n], magnitude));
  }
  if (boundary === 'l1') {
    reject(bound[0] <= bound[1], 'l1 boundary certificate failed');
    return;
  }
  // Re A(e^it) = sum a_j T_j(cos t). The derivative of T_j on
  // [-1,1] is bounded by j², so each accepted cell covers an interval.
  const stack = [[negate(ONE), ONE, 0]];
  while (stack.length) {
    m.tick();
    const [l, r, depth] = stack.pop();
    const c = m.div(m.add(l, r), TWO), h = m.div(m.sub(r, l), TWO);
    let sum = ONE, y = ONE, z = c;
    for (let j = 1; j < a.length; j++) {
      sum = m.add(sum, m.mul(a[j], z));
      [y, z] = [z, m.sub(m.mul(m.mul(TWO, c), z), y)];
    }
    reject(sum[0] >= 0n, 'negative real part at a certified point');
    const margin = m.mul(bound, h);
    if (sum[0] * margin[1] < margin[0] * sum[1]) {
      budget(depth < 18, 'unresolved boundary at maximum subdivision depth');
      stack.push([c, r, depth + 1], [l, c, depth + 1]);
    }
  }
}

function dualBoxes(lower, { rows, columns, signs }, m, bounds) {
  requireThat(Array.isArray(lower), 'invalid dual array');
  reject(lower.length <= signs.length, 'invalid dual count');
  const duals = [];
  let previous = -1;
  for (const item of lower) {
    const { sign, box } = record(item, bounds ? ['sign', 'box', 'value', 'contacts'] : ['sign', 'box'], 'dual');
    const pos = signs.indexOf(sign);
    requireThat(sign === '-1' || sign === '1', 'invalid dual sign');
    reject(pos > previous, 'unexpected or out-of-order dual sign');
    previous = pos;
    requireThat(Array.isArray(box) && box.length <= rows, 'invalid dual box');
    let prior = -1;
    const entries = new Map();
    for (const pair of box) {
      m.tick();
      const [index, raw] = array(pair, 2, 'box entry');
      requireThat(Number.isSafeInteger(index) && index > prior && index < rows, 'invalid or repeated sparse index');
      prior = index;
      const weight = m.scalar(raw);
      reject(positive(weight) && weight[0] <= weight[1], 'dual weight must be in (0,1]');
      entries.set(index, weight);
    }
    duals.push({ sign, entries, evidence: item, moments: Array(columns).fill(ZERO) });
  }
  return duals;
}

// In-place symmetric elimination on the lower triangle. A zero pivot
// is permissible precisely when its remaining column is zero.
function checkShiftedMoments({ moments, sign }, q, m) {
  const b = moments.map(v => signOf(sign, v));
  b[0] = m.sub(b[0], q);
  const a = b.map((_, i) => Array.from({ length: i + 1 }, (_, j) => b[i - j]));
  for (let i = 0; i < a.length; i++) {
    m.tick();
    const pivot = a[i][i];
    reject(pivot[0] >= 0n, 'negative shifted Toeplitz pivot');
    for (let j = i + 1; j < a.length; j++) {
      if (zero(pivot)) {
        reject(zero(a[j][i]), 'zero pivot has a nonzero cross term');
        continue;
      }
      const t = m.div(a[j][i], pivot);
      for (let k = j; k < a.length; k++) a[k][j] = m.sub(a[k][j], m.mul(t, a[k][i]));
    }
  }
}

export function evaluatePositiveReal(problem, witness, m, requireOptimum) {
  return evaluate(problem, witness, m, requireOptimum, false);
}

export function evaluateBounds(problem, witness, m) {
  return evaluate(problem, witness, m, false, true);
}

function evaluate(problem, witness, m, requireOptimum, bounds) {
  const { rows, columns, signs, entries } = problem;
  const { sign, a: raw, boundary, value, lower } = record(witness,
    ['sign', 'a', 'boundary', 'value', 'lower', ...(bounds ? ['upper'] : [])], 'filter witness');
  requireThat(sign === '-1' || sign === '1', 'invalid winner sign');
  reject(signs.includes(sign), 'winner must use an allowed string sign');
  const q = m.scalar(value);
  const upper = bounds ? m.scalar(witness.upper) : null;
  const a = array(raw, columns, 'filter coefficients').map(m.scalar);
  if (bounds) {
    reject(q[0] >= 0n && q[0] * upper[1] <= upper[0] * q[1], 'invalid interval');
    checkBernstein(a, boundary, m);
  } else checkBoundary(a, boundary, m);
  const duals = dualBoxes(lower, problem, m, bounds);
  if (requireOptimum || bounds) reject(duals.length === signs.length, 'missing a sign-specific dual');
  let cost = ZERO;
  // Stream columns of each row once. The same coefficients and sign apply at
  // every row, and no operator call may reset the cost or rational-width cap.
  for (let row = 0; row < rows; row++) {
    m.tick();
    const offset = row * columns;
    let dot = ZERO;
    for (let j = 0; j < columns; j++) dot = m.add(dot, m.mul(entries[offset + j], a[j]));
    const hinge = signOf(sign, dot);
    cost = m.add(cost, positive(hinge) ? hinge : ZERO);
    for (const dual of duals) {
      const w = dual.entries.get(row);
      if (w === undefined) continue;
      for (let j = 0; j < columns; j++) dual.moments[j] = m.add(dual.moments[j], m.mul(w, entries[offset + j]));
    }
  }
  if (bounds) {
    reject(equal(cost, upper), 'incorrect feasible upper bound');
    checkContactBounds(duals, q, m);
    return { lower: value, upper: witness.upper };
  }
  for (const dual of duals) checkShiftedMoments(dual, q, m);
  const complete = duals.length === signs.length;
  const optimum = complete && equal(cost, q);
  if (requireOptimum) reject(optimum, 'feasible cost differs from claimed optimum');
  return {
    status: optimum ? 'established' : 'open', upper: writeRational(cost), lower: complete ? value : null,
    signLower: duals.map(d => ({ sign: d.sign, value })), work: m.work,
  };
}

/** Check a supplied complete certificate or throw. No search or floating-point arithmetic. */
export function checkPositiveRealFilter(problem, witness, limits = {}) {
  const m = filterArithmetic(limits);
  return evaluatePositiveReal(readPositiveRealProblem(problem, m), witness, m, true);
}

/** Return a feasible value and any certified dual bounds, even if a sign is absent. */
export function boundPositiveRealFilter(problem, witness, limits = {}) {
  const m = filterArithmetic(limits);
  return evaluatePositiveReal(readPositiveRealProblem(problem, m), witness, m, false);
}
