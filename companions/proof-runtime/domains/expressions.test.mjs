import assert from 'node:assert/strict';
import test from 'node:test';
import { compareRationalExpressions, normalizeRationalExpression } from './expressions.mjs';

const x = { op: 'variable' };
const constant = value => ({ op: 'constant', value });
const node = (op, left, right) => ({ op, left, right });

test('cancellation and division by a rational expression preserve input exclusions', () => {
  const nested = [x, constant('1'), node('divide', 1, 0), node('divide', 0, 2)];
  assert.deepEqual(normalizeRationalExpression(nested),
    { numerator: ['0', '0', '1'], denominator: ['1'], nonzero: [['0', '1']] });
  assert.deepEqual(compareRationalExpressions(nested, [x, node('multiply', 0, 0)]),
    { equal: true, nonzero: [['0', '1']] });
  const vanishing = [x, constant('0'), node('divide', 1, 0)];
  assert.deepEqual(compareRationalExpressions(vanishing, [constant('0')]),
    { equal: true, nonzero: [['0', '1']] });
});

test('expanded and factored exact expressions agree uniformly on the domain', () => {
  for (let k = -12; k <= 12; k++) {
    const factored = [x, constant(String(k)), node('add', 0, 1), node('subtract', 0, 1),
      node('multiply', 2, 3)];
    const expanded = [x, node('multiply', 0, 0), constant(String(k * k)), node('subtract', 1, 2)];
    assert.deepEqual(compareRationalExpressions(factored, expanded), { equal: true, nonzero: [] });
    assert.equal(compareRationalExpressions(factored, [x]).equal, false);
  }
});

test('the DAG rejects invalid references, unused nodes, zero divisors and excess degree', () => {
  assert.throws(() => normalizeRationalExpression([x, node('add', 0, 1)]), /earlier nodes/);
  assert.throws(() => normalizeRationalExpression([x, constant('1')]), /outside the root/);
  assert.throws(() => normalizeRationalExpression([x, node('subtract', 0, 0), node('divide', 0, 1)]),
    /identically zero/);
  const squaring = [x, ...Array.from({ length: 5 }, (_, i) => node('multiply', i, i))];
  assert.throws(() => normalizeRationalExpression(squaring), { code: 'RESOURCE_LIMIT' });
});
