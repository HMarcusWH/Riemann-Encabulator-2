import { isDeepStrictEqual } from 'node:util';
import {
  ONE, ZERO, add, array, divide, multiply, positive, readRational, record, requireThat,
  subtract, writeRational, zero,
} from '../exact.mjs';
import { evaluate, readPolynomial } from './algebra.mjs';
import { readPinnedSource } from './pinned-source.mjs';

const integer = n => [BigInt(n), 1n];
const less = ([a, b], [c, d]) => a * d < c * b;
const min = (a, b) => less(a, b) ? a : b;
const max = (a, b) => less(a, b) ? b : a;

function boundedList(value, low, high, label) {
  requireThat(Array.isArray(value) && value.length >= low, `invalid ${label}`);
  requireThat(value.length <= high, `${label} exceeds the resource budget`, 'RESOURCE_LIMIT');
  return array(value, value.length, label);
}

function boundedInt(value, low, high, label) {
  requireThat(Number.isSafeInteger(value) && value >= low, `invalid ${label}`);
  requireThat(value <= high, `${label} exceeds the resource budget`, 'RESOURCE_LIMIT');
  return value;
}

function knots(values, minimum) {
  const parsed = boundedList(values, minimum, 65, 'knots').map(k => readRational(k, 'knot'));
  requireThat(parsed.every((k, i) => i === 0 || less(parsed[i - 1], k)), 'knots must strictly increase');
  return parsed;
}

function power(base, exponent) {
  let value = ONE;
  while (exponent > 0) {
    if (exponent % 2) value = multiply(value, base);
    exponent = Math.floor(exponent / 2);
    if (exponent) base = multiply(base, base);
  }
  return value;
}

function cells(source, admission, request) {
  const { lower, upper } = record(request, ['kind', 'lower', 'upper'], 'piecewise integral request');
  const pinned = readPinnedSource(source, admission, 'encabulator-rational-cells/v1', ['knots', 'coefficients']);
  const grid = knots(pinned.data.knots, 2);
  const polys = array(pinned.data.coefficients, grid.length - 1, 'cell polynomials').map(readPolynomial);
  const a = readRational(lower, 'lower endpoint'), b = readRational(upper, 'upper endpoint');
  requireThat(!less(a, grid[0]) && !less(b, a) && !less(grid.at(-1), b), 'window outside the cell domain');
  let integral = ZERO;
  for (let i = 0; i < polys.length; i++) {
    const left = max(a, grid[i]), right = min(b, grid[i + 1]);
    if (!less(left, right)) continue;
    const width = subtract(grid[i + 1], grid[i]);
    const primitive = [ZERO, ...polys[i].map((c, j) => divide(c, integer(j + 1)))];
    const at = x => evaluate(primitive, divide(subtract(x, grid[i]), width));
    integral = add(integral, multiply(width, subtract(at(right), at(left))));
  }
  const value = writeRational(integral);
  return { kind: request.kind, source: pinned.source, window: { lower, upper }, enclosure: [value, value] };
}

function poles(source, admission, request) {
  record(request, ['kind', 'knots'], 'pole integral request');
  const partition = knots(request.knots, 1);
  const pinned = readPinnedSource(source, admission, 'encabulator-real-higher-poles/v1', ['terms']);
  const groups = new Map();
  for (const term of boundedList(pinned.data.terms, 0, 64, 'pole terms')) {
    const [pole, order, residue] = array(term, 3, 'pole term');
    const mu = readRational(pole, 'pole');
    boundedInt(order, 1, 24, 'pole order');
    const r = readRational(residue, 'signed residue');
    const key = `${pole}:${order}`;
    groups.set(key, { mu, order, r: add(groups.get(key)?.r ?? ZERO, r) });
  }

  let lo = ZERO, hi = ZERO;
  for (const { mu, order, r } of groups.values()) {
    if (zero(r)) continue;
    requireThat(less(mu, partition[0]) || less(partition.at(-1), mu), 'pole on the closed integration window');
    if (order > 1) {
      // d/dx (mu-x)^(1-k) = (k-1)(mu-x)^(-k).
      const primitive = x => divide(r, multiply(integer(order - 1), power(subtract(mu, x), order - 1)));
      const exact = subtract(primitive(partition.at(-1)), primitive(partition[0]));
      lo = add(lo, exact);
      hi = add(hi, exact);
    } else {
      // The signed simple-pole term is monotone on every pole-free closed cell.
      let prior = divide(r, subtract(mu, partition[0]));
      for (let j = 1; j < partition.length; j++) {
        const next = divide(r, subtract(mu, partition[j]));
        const width = subtract(partition[j], partition[j - 1]);
        lo = add(lo, multiply(width, min(prior, next)));
        hi = add(hi, multiply(width, max(prior, next)));
        prior = next;
      }
    }
  }
  return { kind: request.kind, source: pinned.source, knots: partition.map(writeRational),
    enclosure: [writeRational(lo), writeRational(hi)] };
}

function laguerre(source, admission, request) {
  const { start, terms } = record(request, ['kind', 'start', 'terms'], 'Laguerre norm request');
  const pinned = readPinnedSource(source, admission, 'encabulator-shifted-monic-laguerre/v1', ['degree', 'delta']);
  const n = boundedInt(pinned.data.degree, 0, 24, 'Laguerre degree');
  boundedInt(terms, 1, 64, 'exponential terms');
  const delta = readRational(pinned.data.delta, 'Laguerre weight');
  const T = readRational(start, 'window start');
  requireThat(positive(delta) && !less(T, ZERO), 'expected positive delta and nonnegative start');
  const rate = multiply(integer(2), delta), x = multiply(rate, T);
  let factorial = ONE;
  for (let k = 2; k <= n; k++) factorial = multiply(factorial, integer(k));
  const norm = divide(multiply(factorial, factorial), power(rate, 2 * n + 1));

  // S_N <= exp(x). When x/(N+2)<1, the omitted positive tail is bounded
  // by a geometric series starting at x^(N+1)/(N+1)!.
  let sum = ONE, term = ONE;
  for (let k = 1; k <= terms; k++) {
    term = divide(multiply(term, x), integer(k));
    sum = add(sum, term);
  }
  const ratio = divide(x, integer(terms + 2));
  let lower = ZERO;
  if (less(ratio, ONE)) {
    const first = divide(multiply(term, x), integer(terms + 1));
    const upperExp = add(sum, divide(first, subtract(ONE, ratio)));
    lower = divide(norm, upperExp);
  }
  return { kind: request.kind, source: pinned.source, window: { lower: start, upper: 'infinity' },
    terms, enclosure: [writeRational(lower), writeRational(divide(norm, sum))] };
}

/** Reconstruct the stated integral enclosure from the authenticated closed source model. */
export function enclosePinnedSourceIntegral(source, admission, request) {
  switch (request?.kind) {
    case 'piecewise-cell-integral': return cells(source, admission, request);
    case 'higher-pole-integral': return poles(source, admission, request);
    case 'shifted-monic-laguerre-norm': return laguerre(source, admission, request);
    default: requireThat(false, 'unknown source integral convention');
  }
}

export function verifyPinnedSourceIntegral(source, admission, request, supplied) {
  return isDeepStrictEqual(enclosePinnedSourceIntegral(source, admission, request), supplied);
}
