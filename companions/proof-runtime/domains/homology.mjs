import {
  ONE, ZERO, add, array, divide, matrixVector, multiply, negate, readMatrix, readVector, record,
  requireThat, subtract, writeWireRational, zero,
} from '../exact.mjs';
import { rationalBetti } from './finite.mjs';

function budget(work) {
  requireThat(Number.isSafeInteger(work) && work >= 0 && work <= 1_000_000, 'invalid homology work budget');
  return cost => {
    requireThat(cost <= work, 'homology work budget exhausted', 'RESOURCE_LIMIT');
    work -= cost;
  };
}

function readChain(chain, work) {
  const { lower, current, upper, boundary, nextBoundary } =
    record(chain, ['lower','current','upper','boundary','nextBoundary'], 'chain complex');
  for (const n of [lower, current, upper]) {
    requireThat(Number.isSafeInteger(n) && n >= 0, 'invalid chain group dimension');
    requireThat(n <= 24, 'chain dimension exceeds the resource budget', 'RESOURCE_LIMIT');
  }
  const width = Math.max(1, lower, current, upper);
  budget(work)(8 * width ** 3 + 6 * width ** 2);
  // The established Betti checker also validates the full boundary composition.
  const beta = rationalBetti(chain);
  const out = readMatrix(boundary, lower, current, 'boundary');
  const into = readMatrix(nextBoundary, current, upper, 'next boundary');
  const image = Array(current).fill(null);
  for (let j = 0; j < upper; j++) extend(image, into.map(row => row[j]));
  return { current, out, image, beta };
}

// Incremental echelon basis indexed by its pivots. Rows are normalized in Q.
function extend(basis, vector) {
  const row = vector.slice();
  for (let i = 0; i < row.length; i++) {
    const scale = row[i];
    if (zero(scale)) continue;
    if (!basis[i]) {
      basis[i] = row.map(value => divide(value, scale));
      return true;
    }
    for (let j = i; j < row.length; j++) row[j] = subtract(row[j], multiply(scale, basis[i][j]));
  }
  return false;
}

/** Classify a chain in the submitted coordinates of C_k over Q. */
export function classifyRationalCycle(chain, candidate, work = 150_000) {
  const { current, out, image } = readChain(chain, work);
  const x = readVector(candidate, current, 'selected chain');
  if (!matrixVector(out, x).every(zero)) return 'not-cycle';
  return extend(image, x) ? 'nonboundary-cycle' : 'boundary';
}

/** Check a basis of cycles modulo the image of the supplied next boundary. */
export function verifyRationalHomologyBasis(chain, representatives, work = 150_000) {
  const { current, out, image, beta } = readChain(chain, work);
  requireThat(Array.isArray(representatives), 'expected a list of representatives');
  if (representatives.length !== beta) return false;
  array(representatives, beta, 'representatives');
  for (const supplied of representatives) {
    const vector = readVector(supplied, current, 'representative');
    if (!matrixVector(out, vector).every(zero) || !extend(image, vector)) return false;
  }
  return true;
}

/** Construct representatives by back-substitution and quotient independence. */
export function constructRationalHomologyBasis(chain, work = 150_000) {
  const { current, out, image, beta } = readChain(chain, work);
  const equations = Array(current).fill(null);
  for (const row of out) extend(equations, row);
  const representatives = [];
  for (let free = 0; free < current; free++) {
    if (equations[free]) continue;
    const cycle = Array(current).fill(ZERO);
    cycle[free] = ONE;
    for (let i = current - 1; i >= 0; i--) {
      if (!equations[i]) continue;
      let sum = ZERO;
      for (let j = i + 1; j < current; j++) sum = add(sum, multiply(equations[i][j], cycle[j]));
      cycle[i] = negate(sum);
    }
    if (extend(image, cycle)) representatives.push(cycle.map(x => writeWireRational(x, 'homology representative')));
  }
  requireThat(representatives.length === beta, 'constructed homology rank disagrees with the Betti checker');
  return representatives;
}

const face = (simplex, omit) => simplex.filter((_, i) => i !== omit).join(',');

function boundaryMatrix(rows, columns, charge) {
  charge(rows.length * columns.length);
  const result = Array.from({ length: rows.length }, () => Array(columns.length).fill('0'));
  const indices = new Map(rows.map((s, i) => [s.join(','), i]));
  for (let j = 0; j < columns.length; j++) {
    const simplex = columns[j];
    if (simplex.length === 1) continue; // Ordinary, unreduced H_0.
    for (let i = 0; i < simplex.length; i++) {
      charge(simplex.length);
      result[indices.get(face(simplex, i))][j] = i % 2 === 0 ? '1' : '-1';
    }
  }
  return result;
}

/** Construct two consecutive oriented boundary matrices of a finite abstract simplicial complex. */
export function simplicialChainComplex(simplices, degree, work = 150_000) {
  const charge = budget(work);
  requireThat(Number.isSafeInteger(degree) && degree >= 0 && degree <= 24, 'invalid simplicial degree');
  requireThat(Array.isArray(simplices), 'expected a simplex inventory');
  requireThat(simplices.length <= 256, 'simplex inventory exceeds the resource budget', 'RESOURCE_LIMIT');
  array(simplices, simplices.length, 'simplices');
  const groups = Array.from({ length: 25 }, () => []);
  const known = new Set();
  for (const simplex of simplices) {
    requireThat(Array.isArray(simplex) && simplex.length > 0, 'expected a nonempty simplex');
    requireThat(simplex.length <= 25, 'simplex dimension exceeds the resource budget', 'RESOURCE_LIMIT');
    array(simplex, simplex.length, 'simplex');
    charge(simplex.length);
    requireThat(simplex.every((v, i) => Number.isSafeInteger(v) && v >= 0 && !Object.is(v, -0)
      && (i === 0 || simplex[i-1] < v)), 'vertices must be strictly increasing nonnegative integer labels');
    const key = simplex.join(',');
    requireThat(!known.has(key), 'duplicate simplex');
    known.add(key);
    groups[simplex.length - 1].push(simplex.slice());
  }
  for (const simplex of simplices) {
    if (simplex.length === 1) continue;
    for (let i = 0; i < simplex.length; i++) {
      charge(simplex.length);
      requireThat(known.has(face(simplex, i)), 'simplex inventory is missing a face');
    }
  }
  const ordered = k => {
    const group = groups[k] ?? [];
    requireThat(group.length <= 24, 'chain dimension exceeds the resource budget', 'RESOURCE_LIMIT');
    return group.sort((a, b) => {
      for (let i = 0; i < a.length; i++) if (a[i] !== b[i]) return a[i] - b[i];
      return 0;
    });
  };
  const lower = ordered(degree-1), current = ordered(degree), upper = ordered(degree+1);
  return { degree, bases: {lower, current, upper}, chain: {
    lower: lower.length, current: current.length, upper: upper.length,
    boundary: boundaryMatrix(lower, current, charge), nextBoundary: boundaryMatrix(current, upper, charge),
  } };
}
