// Exact positive-real boundary certificates. Only small integer basis tables
// are unmetered. Every operation involving an input uses the shared meter.
import { ONE, ZERO, array, equal, negate, positive, record, requireThat, zero } from '../exact.mjs';

const integer = n => [BigInt(n), 1n];
const TWO = integer(2);
const reject = (ok, message) => requireThat(ok, message, 'REJECTED');
const budget = (ok, message) => requireThat(ok, message, 'RESOURCE_LIMIT');

function convolve(x, y, m) {
  const product = Array(x.length + y.length - 1).fill(ZERO);
  x.forEach((v, i) => y.forEach((w, j) => {
    product[i + j] = m.add(product[i + j], m.mul(v, w));
  }));
  return product;
}

// Integer coefficients of T_j via T_{j+1}=2x T_j - T_{j-1}.
function monomials(a, m) {
  const p = Array(a.length).fill(ZERO);
  let prev = [], row = [1n];
  for (const v of a) {
    row.forEach((c, i) => { p[i] = m.add(p[i], m.mul(v, integer(c))); });
    const next = prev.length ? [0n, ...row.map(x => 2n * x)] : [0n, 1n];
    prev.forEach((c, i) => { next[i] -= c; });
    [prev, row] = [row, next];
  }
  return p;
}

function controls(q, m) {
  const n = q.length - 1, bin = [[1n]];
  for (let j = 1; j <= n; j++) {
    const row = bin[j - 1];
    bin.push([1n, ...row.slice(1).map((x, i) => x + row[i]), 1n]);
  }
  // First substitute x=2t-1. Then lift t^k to Bernstein degree n.
  const powers = q.map((_, k) => {
    let c = ZERO;
    for (let j = k; j <= n; j++) {
      const term = integer((j - k) % 2 ? -bin[j][k] : bin[j][k]);
      c = m.add(c, m.mul(q[j], term));
    }
    return m.mul(integer(1n << BigInt(k)), c);
  });
  return q.map((_, i) => {
    let b = ZERO;
    for (let k = 0; k <= i; k++) {
      b = m.add(b, m.div(m.mul(powers[k], integer(bin[i][k])), integer(bin[n][k])));
    }
    return b;
  });
}

function checkCover(initial, tree, m) {
  requireThat(typeof tree === 'string' && tree.length > 0, 'expected a subdivision tree');
  budget(tree.length <= 4095, 'Bernstein tree exceeds node limit');
  const pending = [[initial, 0]];
  for (const bit of tree) {
    m.tick();
    requireThat(pending.length && (bit === '0' || bit === '1'), 'invalid subdivision tree');
    const [row, depth] = pending.pop();
    if (bit === '0') {
      reject(row.every(x => x[0] >= 0n), 'negative Bernstein control');
      continue;
    }
    budget(depth < 30, 'Bernstein tree exceeds depth limit');
    // de Casteljau at the midpoint. Left and right inherit the shared endpoint.
    const left = [row[0]], right = [row.at(-1)];
    let layer = row;
    while (layer.length > 1) {
      layer = layer.slice(1).map((x, i) => m.div(m.add(layer[i], x), TWO));
      left.push(layer[0]);
      right.push(layer.at(-1));
    }
    pending.push([right.reverse(), depth + 1], [left, depth + 1]);
  }
  requireThat(pending.length === 0, 'incomplete subdivision tree');
}

export function checkBernstein(a, raw, m) {
  const { kind, left, right, square, residual, tree } = record(raw,
    ['kind', 'left', 'right', 'square', 'residual', 'tree'], 'Bernstein witness');
  requireThat(kind === 'bernsteinV1', 'unknown boundary method', 'UNSUPPORTED_GOAL');
  reject(equal(a[0], ONE), 'expected normalized coefficients');
  requireThat([left, right].every(k => Number.isSafeInteger(k) && k >= 0 && k < a.length)
    && Array.isArray(square) && square.length > 0, 'bad factor shape');
  const length = a.length - left - right - 2 * (square.length - 1);
  requireThat(length > 0, 'factor degree exceeds polynomial degree');
  const s = array(square, square.length, 'square factor').map(m.scalar);
  const q = array(residual, length, 'residual factor').map(m.scalar);
  requireThat(!zero(s.at(-1)), 'square factor needs a nonzero leading term');
  const expected = monomials(a, m);
  let p = convolve(convolve(s, s, m), q, m);
  for (let j = 0; j < left + right; j++) p = convolve(p, [ONE, j < left ? ONE : negate(ONE)], m);
  reject(expected.every((c, j) => equal(c, p[j])), 'incorrect polynomial factorization');
  checkCover(controls(q, m), tree, m);
}

// If the box moments equal v*e0 + sum t_k T(x_k), their pairing with
// every normalized feasible polynomial is at least v, including at zeros.
export function checkContactBounds(duals, lower, m) {
  let tight = false;
  for (const { sign, moments, evidence } of duals) {
    const { contacts, value } = evidence;
    const v = m.scalar(value);
    reject(v[0] * lower[1] >= lower[0] * v[1], 'sign bound below common bound');
    tight ||= equal(v, lower);
    const expected = Array(moments.length).fill(ZERO);
    expected[0] = v;
    requireThat(Array.isArray(contacts) && contacts.length <= moments.length, 'invalid contact count');
    let prior;
    for (const pair of contacts) {
      const [x, t] = array(pair, 2, 'contact').map(m.scalar);
      reject(positive(t) && -x[1] <= x[0] && x[0] <= x[1]
        && (!prior || prior[0] * x[1] < x[0] * prior[1]), 'invalid contact node or mass');
      prior = x;
      let u = ONE, w = x;
      for (let j = 0; j < expected.length; j++) {
        if (j >= 2) [u, w] = [w, m.sub(m.mul(m.mul(TWO, x), w), u)];
        expected[j] = m.add(expected[j], m.mul(t, j === 0 ? ONE : w));
      }
    }
    reject(expected.every((x, j) => equal(x, sign === '-1' ? negate(moments[j]) : moments[j])),
      'contact moments do not match signed box');
  }
  reject(tight, 'common bound must equal the smallest sign bound');
}
