import { isDeepStrictEqual } from 'node:util';
import { divide, readRational, record, requireThat, subtract, writeWireRational } from '../exact.mjs';
import { evaluate, readPolynomial } from './algebra.mjs';

import { readPinnedSource } from './pinned-source.mjs';
export { enclosePinnedSourceIntegral, verifyPinnedSourceIntegral } from './source-analytic.mjs';

/** Compute an exact integral for a polynomial encoded in independently pinned source bytes. */
export function integratePinnedPolynomial(source, admission, window) {
  const pinned = readPinnedSource(source, admission, 'encabulator-rational-polynomial/v1', ['coefficients']);
  const { data } = pinned;
  const { lower, upper } = record(window, ['lower', 'upper'], 'integration window');
  const a = readRational(lower, 'lower endpoint');
  const b = readRational(upper, 'upper endpoint');
  requireThat(a[0] * b[1] <= b[0] * a[1], 'integration window is reversed');
  const polynomial = readPolynomial(data.coefficients);
  const antiderivative = [[0n, 1n], ...polynomial.map((value, i) => divide(value, [BigInt(i + 1), 1n]))];
  const value = writeWireRational(subtract(evaluate(antiderivative, b), evaluate(antiderivative, a)));
  return { kind: 'exactPolynomialIntegral', source: pinned.source, window: { lower, upper }, enclosure: [value, value] };
}

/** Recompute and match the exact, source-bound statement. */
export function verifyPinnedPolynomialIntegral(source, admission, window, result) {
  return isDeepStrictEqual(integratePinnedPolynomial(source, admission, window), result);
}
