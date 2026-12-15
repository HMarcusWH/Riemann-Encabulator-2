import {
  ONE, ZERO, add, array, dimension, divide, equal, multiply, negate, positive, quadratic,
  readRational, readSymmetricMatrix, readVector, record, requireThat, subtract, writeWireRational, zero,
} from '../exact.mjs';
import { planQuadratic } from '../planner.mjs';
import { verifyProof } from '../verify.mjs';

const encode = matrix => matrix.map(row => row.map(x => writeWireRational(x)));
const nonnegative = v => !positive(negate(v));

// The diagonal test alone misses mixed directions. In a semidefinite
// Schur complement, every zero pivot must have a vanishing residual row.
function positiveSemidefinite(matrix) {
  const a = matrix.map(row => row.slice());
  for (let k = 0; k < a.length; k++) {
    requireThat(nonnegative(a[k][k]), 'negative covariance pivot');
    if (zero(a[k][k])) {
      requireThat(a[k].slice(k + 1).every(zero), 'nonzero coupling at a zero pivot');
      continue;
    }
    for (let i = k + 1; i < a.length; i++) {
      const ratio = divide(a[i][k], a[k][k]);
      for (let j = k + 1; j < a.length; j++) a[i][j] = subtract(a[i][j], multiply(ratio, a[k][j]));
    }
  }
}

function envelope(input, error, n) {
  const m = readSymmetricMatrix(input, 'source matrix');
  const radius = readRational(error, 'entrywise error bound');
  requireThat(m.length === n && nonnegative(radius), 'invalid matrix error allowance');
  // |x' E x| <= e ||x||_1^2 <= n e ||x||_2^2.
  const shift = multiply(radius, [BigInt(n), 1n]);
  const result = m.map((row, i) => row.map((x, j) => i === j ? add(x, shift) : x));
  positiveSemidefinite(result);
  return result;
}

/** Construct a weighted finite source directly if an exact Gram is available. */
export function weightedGram(rows, weights) {
  requireThat(Array.isArray(rows) && rows.length > 0 && rows.length <= 65536, 'invalid source length');
  array(rows, rows.length, 'rows');
  const n = dimension(rows[0], 'source row', 1);
  requireThat(n * n * rows.length <= 1000000, 'Gram budget exhausted', 'RESOURCE_LIMIT');
  const w = readVector(weights, rows.length, 'row weights');
  requireThat(w.every(nonnegative), 'negative Gram weight');
  const gram = Array.from({ length: n }, () => Array(n).fill(ZERO));
  rows.forEach((row, k) => {
    const values = readVector(row, n, 'source row');
    for (let i = 0; i < n; i++) {
      for (let j = 0; j <= i; j++) {
        const part = multiply(w[k], multiply(values[i], values[j]));
        gram[i][j] = gram[j][i] = add(gram[i][j], part);
      }
    }
  });
  return encode(gram);
}

function construct(problem, { maxDimension = 24 } = {}) {
  const { gram, entryError, tail } = record(problem, ['gram', 'entryError', 'tail'], 'adaptive energy');
  const n = dimension(gram, 'Gram source', 1);
  requireThat(Number.isInteger(maxDimension) && maxDimension >= n && maxDimension <= 24,
    'adaptive dimension budget exceeded', 'RESOURCE_LIMIT');
  const finite = envelope(gram, entryError, n);
  let charge;
  if (tail?.kind === 'scalar') {
    record(tail, ['kind', 'value'], 'scalar tail');
    const x = readRational(tail.value, 'tail allowance');
    requireThat(nonnegative(x), 'negative tail');
    charge = finite.map((row, i) => row.map((_, j) => i === j ? x : ZERO));
  } else {
    record(tail, ['kind', 'matrix', 'entryError'], 'covariance tail');
    requireThat(tail.kind === 'covariance', 'unknown tail kind');
    charge = envelope(tail.matrix, tail.entryError, n);
  }
  const hessian = finite.map((row, i) => row.map((x, j) => {
    const value = add(x, charge[i][j]);
    return add(value, value);
  }));
  return {
    finite, charge,
    goal: { hessian: encode(hessian), linear: Array(n).fill('0'), constraints: [Array(n).fill('1')], rhs: ['1'] },
  };
}

export function planAdaptiveMinimum(problem, limits) {
  const { goal } = construct(problem, limits);
  return { tailKind: problem.tail.kind, proof: planQuadratic(goal) };
}

export function checkAdaptiveMinimum(problem, evidence, limits) {
  const { finite, charge, goal } = construct(problem, limits);
  const { tailKind, proof } = record(evidence, ['tailKind', 'proof'], 'adaptive witness');
  requireThat(tailKind === problem.tail.kind, 'tail kind mismatch');
  const point = proof?.statement?.point;
  const x = readVector(point, finite.length, 'proposed coefficients');
  requireThat(equal(x.reduce(add, ZERO), ONE), 'coefficient sum must equal one');
  const a = quadratic(finite, x);
  const b = quadratic(charge, x);
  const value = writeWireRational(add(a, b));
  verifyProof(proof, { type: 'uniqueGlobalMinimum', problem: goal, point, value });
  return {
    point, finiteEnvelope: writeWireRational(a), assumedTailCharge: writeWireRational(b),
    conditionalTotal: value, tailKind, scope: 'finite-envelope-minimum',
  };
}
