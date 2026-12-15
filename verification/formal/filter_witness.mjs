// Auxiliary Lean data derived only after opt-in proof admission. The kernel
// subsequently checks every displayed identity against the original rows.
import { readFileSync, statSync } from 'node:fs';
import { join } from 'node:path';
import { decodeProof, MAX_WIRE_BYTES } from '../../companions/proof-runtime/verify.mjs';
import {
  ONE, ZERO, add, array, divide, half, multiply, negate, positive, readRational, record, requireThat,
  subtract, writeRational, zero,
} from '../../companions/proof-runtime/exact.mjs';
import { filterArithmetic } from '../../companions/proof-runtime/domains/positive-real.mjs';
import { checkContactBounds } from '../../companions/proof-runtime/domains/filter-bernstein.mjs';

const q = x => '(' + x + ' : ℚ)';
const vec = a => '![' + a.map(q).join(', ') + ']';
const list = a => '[' + a.map(q).join(', ') + ']';
const matrix = a => '![' + a.map(vec).join(', ') + ']';
// A long Matrix.vecCons spine exceeds Lean's recursion limit and costs
// linear work on every row lookup. Keep typed leaves and split by index.
function lookup(items, term) {
  function block(start, end) {
    if (end === start + 1) return term(items[start]);
    const mid = Math.floor((start + end) / 2);
    return '(if i.val < ' + mid + ' then ' + block(start, mid) + ' else ' + block(mid, end) + ')';
  }
  return items.length <= 128 ? '![' + items.map(term).join(', ') + ']' : '(fun i => ' + block(0, items.length) + ')';
}
const bySign = (data, term, fallback) => '(fun t => ' +
  data.map(d => 'if t = ' + q(d.sign) + ' then ' + term(d) + ' else ').join('') + fallback + ')';

function moments({ columns, rowMajor }, box, m) {
  const values = Array(columns).fill(ZERO);
  for (const [i, weight] of box) {
    const w = m.scalar(weight);
    for (let j = 0; j < columns; j++) {
      values[j] = m.add(values[j], m.mul(w, m.scalar(rowMajor[i * columns + j])));
    }
  }
  return values;
}

// For the old optimum rule the auxiliary contact file must refine exactly
// those boxes. It cannot replace the original primal, boxes or sign choices.
export function contactProof(path, p, w, m) {
  const source = join(path, 'contacts.json');
  requireThat(statSync(source).size <= MAX_WIRE_BYTES, 'contacts too large');
  const bytes = readFileSync(source);
  const items = array(decodeProof(bytes.toString('utf8')), w.lower.length, 'contact duals');
  const data = items.map((item, i) => {
    const { sign, box } = record(item, ['sign', 'box', 'value', 'contacts'], 'contact dual');
    requireThat(sign === w.lower[i].sign && JSON.stringify(box) === JSON.stringify(w.lower[i].box),
      'contact dual differs from admitted box');
    return { sign, moments: moments(p, box, m), evidence: item };
  });
  checkContactBounds(data, m.scalar(w.value), m);
  return { bytes, items };
}

function factor(p, { box, sign }, value, m) {
  const mu = moments(p, box, m).map(t => sign === '1' ? t : negate(t));
  mu[0] = m.sub(mu[0], m.scalar(value));
  const n = p.columns;
  const L = mu.map((_, i) => mu.map((_, j) => i === j ? ONE : ZERO));
  const D = [];
  for (let j = 0; j < n; j++) {
    for (let i = j; i < n; i++) {
      let x = mu[i-j];
      for (let k = 0; k < j; k++) x = m.sub(x, m.mul(L[i][k], m.mul(D[k], L[j][k])));
      if (i === j) {
        requireThat(x[0] >= 0n, 'negative Toeplitz pivot');
        D.push(x);
      } else if (zero(D[j])) {
        requireThat(zero(x), 'nonzero entry at a zero pivot');
      } else {
        L[i][j] = m.div(x, D[j]);
      }
    }
  }
  return { sign, lower: L.map(row => row.map(writeRational)), diag: D.map(writeRational) };
}

// Expand p(l+(r-l)t) in powers of t. Absorb C(n,i)/(r-l)^n into
// each Bernstein coefficient to use the kernel basis (x-l)^i (r-x)^(n-i).
// Only wire coefficients pass through readRational. The monomial expansion
// of valid inputs can exceed the input digit cap within the arithmetic budget.
function bernstein({ left, right, square, tree }, b) {
  const n = b.length - 1;
  const choose = [[ONE]];
  for (let i = 1; i <= n; i++) {
    const prev = choose[i-1];
    choose.push([ONE, ...prev.slice(1).map((x, j) => add(x, prev[j])), ONE]);
  }
  const powers = x => {
    const p = [ONE];
    for (let j = 1; j <= n; j++) p.push(multiply(x, p[j-1]));
    return p;
  };
  let index = 0, bytes = 0, nodes = 0;
  function branch(l, r, depth = 0) {
    requireThat(++nodes <= 4095 && depth <= 30, 'Bernstein expansion exceeds tree budget');
    const split = () => {
      const mid = half(add(l, r));
      return '(.split ' + branch(l, mid, depth + 1) + ' ' + branch(mid, r, depth + 1) + ')';
    };
    if (tree !== undefined && tree[index++] === '1') return split();
    const a = powers(l), h = powers(subtract(r,l));
    const c = b.map((_, j) => multiply(h[j], b.slice(j).reduce((s, x, k) =>
      add(s, multiply(x, multiply(choose[j+k][j], a[k]))), ZERO)));
    const weights = c.map((_, i) => {
      const value = divide(c.slice(0, i+1).reduce((s, x, j) =>
        add(s, multiply(x, choose[n-j][i-j])), ZERO), h[n]);
      return value;
    });
    if (weights.some(x => positive(negate(x)))) {
      requireThat(tree === undefined, 'negative Bernstein control');
      return split();
    }
    const text = '(.leaf ' + list(weights.map(writeRational)) + ')';
    bytes += text.length;
    requireThat(bytes <= MAX_WIRE_BYTES, 'Bernstein expansion exceeds Lean export budget');
    return text;
  }
  return '⟨' + [left, right, list(square), list(b.map(writeRational)), branch(negate(ONE), ONE)].join(', ') + '⟩';
}

// Legacy optima have a different boundary witness. For a chunked replay
// derive an exact monomial expansion and search for a short Bernstein cover.
// The kernel checks the expansion and every leaf from scratch.
export function contactBoundary(a) {
  const b = Array(a.length).fill(ZERO);
  let prev = [], row = [1n];
  for (const x of a) {
    row.forEach((v, j) => { b[j] = add(b[j], multiply(x, [v, 1n])); });
    const next = prev.length ? [0n, ...row.map(v => 2n * v)] : [0n, 1n];
    prev.forEach((v, j) => { next[j] -= v; });
    [prev, row] = [row, next];
  }
  return bernstein({ left: 0, right: 0, square: ['1'] }, b);
}

export function filterTerms(mode, path, p, w, name, source, digest, standalone) {
  const m = filterArithmetic();
  const data = Array.from({ length: p.rows }, (_, i) => p.rowMajor.slice(i*p.columns, (i+1)*p.columns));
  const weights = bySign(w.lower, ({ box }) => {
    const u = Array(p.rows).fill('0');
    for (const [i, x] of box) u[i] = x;
    return lookup(u, q);
  }, '(fun _ => 0)');
  const terms = [name + '_rows', list(p.signs), q(w.sign), q(w.value)];
  if (mode === 'bounds') terms.push(q(w.upper));
  terms.push(vec(w.a), name + '_box');
  const define = standalone ? 'def ' : 'noncomputable def ';
  source.push('', define + name + '_rows : PortableFilter.Rows ' + p.rows + ' ' + (p.columns-1) + ' := ' + lookup(data, vec),
    define + name + '_box : ℚ → PortableFilter.Vec ' + p.rows + ' := ' + weights);
  const extra = {};
  if (mode === 'toeplitz') {
    const factors = w.lower.map(item => factor(p, item, w.value, m));
    extra.factorSha256 = digest(JSON.stringify(factors));
    terms.push(bySign(factors, x => matrix(x.lower), '(fun _ _ => 0)'),
      bySign(factors, x => vec(x.diag), '(fun _ => 0)'));
  } else {
    let duals = w.lower;
    if (mode === 'contacts') {
      const { bytes, items } = contactProof(path, p, w, m);
      extra.contactsSha256 = digest(bytes);
      duals = items;
    }
    terms.push(bySign(duals, item => q(item.value), '0'),
      bySign(duals, item => '[' + item.contacts.map(([x,t]) => '(' + q(x) + ', ' + q(t) + ')').join(', ') + ']', '[]'));
  }
  terms.push(mode === 'bounds'
    ? bernstein(w.boundary, w.boundary.residual.map(x => readRational(x, 'residual')))
    : w.boundary === 'l1' ? 'none' : '(some 18)');
  const call = 'PortableFilter.check' + mode[0].toUpperCase() + mode.slice(1) + ' ' + terms.join(' ');
  return { call, theoremArguments: terms.join(' '), extra };
}
