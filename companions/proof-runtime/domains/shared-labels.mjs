import { isDeepStrictEqual as same } from 'node:util';
import { ZERO, add, divide, multiply, readRational, requireThat, writeWireRational, equal } from '../exact.mjs';
import { contractTensors, verifyBipartiteMatching } from './finite.mjs';
import { applyTensorMode, permuteTensorAxes } from './tensors.mjs';

function matrix(input, limit) {
  requireThat(Array.isArray(input?.shape) && input.shape.length === 2, 'expected a matrix');
  const [m, n] = input.shape;
  requireThat([m, n].every(d => Number.isSafeInteger(d) && d > 0 && d <= limit),
    'matrix outside the finite label profile', 'RESOURCE_LIMIT');
  return permuteTensorAxes(input, [0, 1]);
}

/** Orthogonal projection onto the equality label. The cyclic shifts act transitively. */
export function projectSharedLabel(input) {
  const x = matrix(input, 6);
  const [n, d] = x.shape;
  requireThat(n === d, 'the two legs must use the same alphabet');
  const total = Array(n * n).fill(ZERO);
  // Construct one signed permutation per summand, shared by both legs.
  for (let shift = 0; shift < n; shift++) {
    for (let signs = 0; signs < 2 ** n; signs++) {
      const entries = Array(n * n).fill('0');
      for (let j = 0; j < n; j++) entries[((j + shift) % n) * n + j] = signs & (1 << j) ? '-1' : '1';
      const p = { shape: [n, n], entries };
      const moved = applyTensorMode(applyTensorMode(x, 0, p), 1, p);
      moved.entries.forEach((v, i) => { total[i] = add(total[i], readRational(v, 'moved entry')); });
    }
  }
  const terms = n * 2 ** n;
  const entries = total.map(v => writeWireRational(divide(v, [BigInt(terms), 1n])));
  requireThat(verifySharedProjection(x, { shape: x.shape, entries }), 'average failed independent trace check');
  return { shape: x.shape, entries };
}

/** A direct check independent of the enumeration. */
export function verifySharedProjection(input, candidate) {
  const x = matrix(input, 6);
  const [n, d] = x.shape;
  requireThat(n === d, 'expected equal legs');
  let trace = ZERO;
  for (let i = 0; i < n; i++) trace = add(trace, readRational(x.entries[i * (n + 1)], 'diagonal'));
  const mean = writeWireRational(divide(trace, [BigInt(n), 1n]));
  return same(candidate, { shape: x.shape, entries: x.entries.map((_, i) => i % (n + 1) ? '0' : mean) });
}

/** The exact two-copy swap criterion tests rank at most one, including zero. */
export function swapInvariant(input) {
  const x = matrix(input, 8);
  const two = contractTensors(x, x, []);
  const invariant = same(two, permuteTensorAxes(two, [2, 1, 0, 3]));
  const [m, n] = x.shape;
  const values = x.entries.map(v => readRational(v, 'matrix entry'));
  const at = (i, j) => values[i * n + j];
  let minorsVanish = true;
  for (let i = 0; i < m; i++) for (let k = i + 1; k < m; k++) {
    for (let j = 0; j < n; j++) for (let l = j + 1; l < n; l++) {
      if (!equal(multiply(at(i, j), at(k, l)), multiply(at(k, j), at(i, l)))) minorsVanish = false;
    }
  }
  requireThat(invariant === minorsVanish, 'swap disagrees with minors');
  return invariant;
}

/** All left vertices are active. Maximal cardinality alone can leave a request unserved. */
export function verifyActiveSlots(graph, witness) {
  return verifyBipartiteMatching(graph, witness) && witness.matching.length === graph.left;
}
