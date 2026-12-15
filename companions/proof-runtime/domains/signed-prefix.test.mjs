import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import test from 'node:test';
import { encodeProof } from '../verify.mjs';
import { applyOperator } from './operators.mjs';
import { signedPrefixProblem, signedPrefixTransform } from './signed-prefix.mjs';

test('signed prefixes agree with direct ranges and independent sparse operators', () => {
  const source = [0, -3, 5, -4, 7, -2, 1, 0];
  const levels = [{ first: 1, stride: 1, scale: -1 }, { first: 2, stride: 2, scale: 4 }];
  const tiles = signedPrefixTransform(source, levels, { maxDimension: 3 });
  assert.deepEqual(tiles.map(t => [t.offset, t.rows]), [[0, 3], [3, 3], [6, 2]]);
  for (const { sha256, ...tile } of tiles) {
    assert.equal(createHash('sha256').update(encodeProof(tile)).digest('hex'), sha256);
  }
  const flat = tiles.flatMap(t => t.rowMajor);
  for (const [j, { first, stride, scale }] of levels.entries()) {
    const entries = [], expected = [];
    for (let row = 0; row < source.length; row++) {
      let sum = 0;
      for (let column = first; column <= Math.floor(row / stride); column++) {
        sum += scale * source[column];
        entries.push({ row, column, coefficient: String(scale) });
      }
      expected.push(String(sum));
    }
    assert.deepEqual(flat.filter((_, i) => i % 2 === j), expected);
    assert.deepEqual(applyOperator({ rows: 8, columns: 8, entries }, source.map(String)), expected);
  }
  assert.deepEqual(signedPrefixTransform(source, levels, { maxWork: 42 }), signedPrefixTransform(source, levels));
  assert.throws(() => signedPrefixTransform(source, levels, { maxWork: 41 }), { code: 'RESOURCE_LIMIT' });
  assert.throws(() => signedPrefixTransform(source, [{ ...levels[0], stride: 0 }]), /stride/);
  assert.throws(() => signedPrefixTransform(['1/2','1'], levels), /integer/);
  assert.throws(() => signedPrefixProblem(source.slice(1)), /power of two/);
});

test('dyadic source uses strict intervals and a different cutoff on each level', () => {
  function mu(n) {
    let value = 1;
    for (let p = 2; p * p <= n; p++) {
      if (n % p) continue;
      n /= p;
      if (!(n % p)) return 0;
      value *= -1;
    }
    return n === 1 ? value : -value;
  }
  const cells = Array.from({ length: 16 }, (_, k) => {
    let sum = 0;
    for (let n = k*k + 1; 8*n < 9*k*k; n++) sum += mu(n);
    return sum;
  });
  const sha = v => createHash('sha256').update(encodeProof(v)).digest('hex');
  const p = signedPrefixProblem(cells);
  assert.equal(sha(p), 'cf21d8156664f3e645743bb94c1365798db8a7973542d8b94fc24527f1cf3bcd');
  assert.deepEqual(signedPrefixProblem(cells.map(String)), p);
  const wrong = signedPrefixTransform(cells, [1, 2, 4].map(stride => ({ first: 4, stride, scale: stride**2 })));
  assert.notDeepEqual(wrong[0].rowMajor, p.rowMajor);
  cells[3] -= mu(10); // Remove the last strictly interior point at k = 3.
  assert.notEqual(sha(signedPrefixProblem(cells)), sha(p));
});
