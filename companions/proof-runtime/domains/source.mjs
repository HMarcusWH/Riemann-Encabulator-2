import { createHash } from 'node:crypto';
import { divide, readRational, record, requireThat, subtract, writeWireRational } from '../exact.mjs';
import { evaluate, readPolynomial } from './algebra.mjs';

const MAX_SOURCE_BYTES = 16_384;
const SHA256 = /^[0-9a-f]{64}$/;

/** Compute an exact integral for a polynomial encoded in independently pinned source bytes. */
export function integratePinnedPolynomial(source, admission, window) {
  requireThat(source instanceof Uint8Array, 'source must be bytes');
  requireThat(source.byteLength <= MAX_SOURCE_BYTES, 'source exceeds the byte budget', 'RESOURCE_LIMIT');
  const { id, sha256 } = record(admission, ['id', 'sha256'], 'source admission');
  requireThat(typeof id === 'string' && id.length > 0 && id.length <= 256, 'invalid source identity');
  requireThat(typeof sha256 === 'string' && SHA256.test(sha256), 'invalid expected source digest');
  requireThat(createHash('sha256').update(source).digest('hex') === sha256, 'source digest mismatch');
  const raw = new TextDecoder('utf-8', { fatal: true }).decode(source);
  const data = record(JSON.parse(raw), ['schema', 'id', 'coefficients'], 'polynomial source');
  requireThat(data.schema === 'encabulator-rational-polynomial/v1' && data.id === id, 'source identity mismatch');
  requireThat(raw === JSON.stringify({ schema: data.schema, id: data.id, coefficients: data.coefficients }),
    'source must use the canonical polynomial encoding');
  const { lower, upper } = record(window, ['lower', 'upper'], 'integration window');
  const a = readRational(lower, 'lower endpoint');
  const b = readRational(upper, 'upper endpoint');
  requireThat(a[0] * b[1] <= b[0] * a[1], 'integration window is reversed');
  const polynomial = readPolynomial(data.coefficients);
  const antiderivative = [[0n, 1n], ...polynomial.map((value, i) => divide(value, [BigInt(i + 1), 1n]))];
  const value = writeWireRational(subtract(evaluate(antiderivative, b), evaluate(antiderivative, a)));
  return { kind: 'exactPolynomialIntegral', source: { id, sha256 }, window: { lower, upper }, enclosure: [value, value] };
}

/** Recompute and match the exact, source-bound statement. */
export function verifyPinnedPolynomialIntegral(source, admission, window, result) {
  return JSON.stringify(integratePinnedPolynomial(source, admission, window)) === JSON.stringify(result);
}
