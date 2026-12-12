import {
  MAX_DIMENSION, ONE, ZERO, divide, half, multiply, negate, positive, requireThat,
  subtract, writeWireRational, zero,
} from '../../exact.mjs';
import { multiplyPolynomials, trim } from '../algebra.mjs';

// Newton iteration starts above sqrt(n) and descends to its integer floor.
// All inputs are components checked by the exact arithmetic layer.
function floorRoot(n) {
  if (n < 2n) return n;
  let r = 1n << BigInt(Math.ceil(n.toString(2).length / 2));
  for (;;) {
    const next = (r + n / r) / 2n;
    if (next >= r) return r;
    r = next;
  }
}

// Match the leading coefficients of p = a*q^2 + remainder, with q monic.
// At degree m+i the sole unknown contribution is 2*q[i].
function* candidates(p, m, a) {
  const q = Array(m).fill(ZERO).concat([ONE]);
  for (let i = m - 1; i >= 0; i--) {
    let v = divide(p[m + i], a);
    for (let j = i + 1; j < m; j++) v = subtract(v, multiply(q[j], q[m + i - j]));
    q[i] = half(v);
  }
  if (m > 1) {
    // At degree m, changing q[0] still leaves degree at most 2m-2.
    const [n, d] = divide(p[0], a);
    const u = floorRoot(n), v = floorRoot(d);
    if (u && u * u === n && v * v === d) {
      const root = positive(q[0]) ? [u, v] : [-u, v];
      yield [root, ...q.slice(1)];
      yield [negate(root), ...q.slice(1)];
    }
  }
  yield q;
  if (m > 1 && !zero(q[0])) yield [ZERO, ...q.slice(1)];
  // For quartics, try reduced constants of height at most three. These
  // leave only a quadratic to check. Skip 2/2 and 3/3, both equal to 1.
  if (m === 2 && !zero(p[0])) {
    for (let d = 1n; d <= 3n; d++) for (let n = 1n; n <= 3n; n++) {
      if (n === d && d > 1n) continue;
      yield [[n, d], ...q.slice(1)];
      yield [[-n, d], ...q.slice(1)];
    }
  }
}

function split(p) {
  if (!p.length) return [];
  const m = (p.length - 1) / 2;
  const a = p.at(-1);
  if (!Number.isInteger(m) || !positive(a) || positive(negate(p[0]))) return null;
  if (!m) return [{ weight: a, factor: [ONE] }];
  for (const factor of candidates(p, m, a)) {
    const square = multiplyPolynomials(factor, factor);
    const rest = trim(p.map((x, i) => subtract(x, multiply(a, square[i]))));
    if (rest.length > p.length - 2) continue;
    const tail = split(rest);
    if (tail) return [{ weight: a, factor }, ...tail];
  }
  return null;
}

// Greedily write n/d as a sum of (r/d)^2 by reducing n*d. The output
// budget applies to the whole decomposition, including constant factors.
export function proposeSquares(coefficients) {
  requireThat(coefficients.length <= 9, 'square proposal degree exceeds eight', 'RESOURCE_LIMIT');
  const terms = split(trim(coefficients.slice()));
  requireThat(terms, 'bounded search found no rational square identity', 'NO_CERTIFICATE');
  const squares = [];
  for (const { weight: [n, d], factor } of terms) {
    let [remaining] = multiply([n, 1n], [d, 1n]);
    while (remaining > 0n) {
      requireThat(squares.length < MAX_DIMENSION, 'square proposal exceeds the factor budget', 'RESOURCE_LIMIT');
      const r = floorRoot(remaining);
      const scale = divide([r, 1n], [d, 1n]);
      squares.push(factor.map(x => writeWireRational(multiply(scale, x))));
      remaining -= r * r;
    }
  }
  return { squares };
}
