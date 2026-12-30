import assert from 'node:assert/strict';
import { test } from 'node:test';
import { threeFullShift } from '@riemann-encabulator/proof-runtime/domains/restricted-pairs';

test('package subpaths exclude test and implementation modules', async () => {
  for (const suffix of ['algebra.test', 'internal/util']) {
    await assert.rejects(import('@riemann-encabulator/proof-runtime/domains/' + suffix),
      { code: 'ERR_PACKAGE_PATH_NOT_EXPORTED' });
  }
});

test('threeFullShift finite negative control below one billion', () => {
  // Enumerate each first value once by increasing prime support.
  const cap = 1_000_000_000;
  const primes = [];
  for (let p = 2; p ** 3 < cap; p++) {
    if (!primes.some(q => p % q === 0)) primes.push(p);
  }
  let count = 0;
  function visit(value, start) {
    count++;
    assert.equal(threeFullShift(value), false);
    for (let i = start; i < primes.length; i++) {
      const first = value * primes[i] ** 3;
      if (first >= cap) break;
      for (let n = first; n < cap; n *= primes[i]) visit(n, i + 1);
    }
  }
  visit(1, 0);
  assert.equal(count, 3720);
  for (const z of [0, cap]) assert.throws(() => threeFullShift(z));
});
