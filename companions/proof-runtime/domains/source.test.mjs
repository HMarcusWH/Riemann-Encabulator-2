import test from 'node:test';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { integratePinnedPolynomial, verifyPinnedPolynomialIntegral } from './source.mjs';

const raw = '{"schema":"encabulator-rational-polynomial/v1","id":"fixture/cubic","coefficients":["1","0","0","1"]}';
const bytes = Buffer.from(raw);
const digest = value => createHash('sha256').update(value).digest('hex');
const admit = { id: 'fixture/cubic', sha256: digest(bytes) };
const window = { lower: '0', upper: '2' };

test('check exact integration against separately pinned data and window', () => {
  const result = integratePinnedPolynomial(bytes, admit, window);
  assert.deepEqual(result.enclosure, ['6', '6']);
  assert(verifyPinnedPolynomialIntegral(bytes, admit, window, result));
  assert(!verifyPinnedPolynomialIntegral(bytes, admit, { ...window, upper: '3' }, result));
  assert.throws(() => integratePinnedPolynomial(Buffer.from(raw.replace('"0","1"', '"0","2"')), admit, window),
    /source digest mismatch/);
  assert.throws(() => integratePinnedPolynomial(bytes, { ...admit, id: 'fixture/other' }, window),
    /source identity mismatch/);
  assert.throws(() => integratePinnedPolynomial(bytes, admit, { lower: '2', upper: '0' }), /reversed/);
});

test('reject duplicate keys even if the caller pins those source bytes', () => {
  const duplicate = Buffer.from(raw.replace('"coefficients":', '"id":"fixture/cubic","coefficients":'));
  assert.throws(() => integratePinnedPolynomial(duplicate, { ...admit, sha256: digest(duplicate) }, window), /canonical/);
});
