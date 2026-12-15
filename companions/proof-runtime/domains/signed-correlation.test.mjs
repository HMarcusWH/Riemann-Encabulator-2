import test from 'node:test';
import assert from 'node:assert/strict';
import { aggregateSignedCorrelation, gramTiles } from './signed-correlation.mjs';
import { verifyOperatorReconstruction } from './operators.mjs';

const family = { labels: [2, 4], rows: [['2', '0'], ['-1', '1']], denominator: '2', cutoff: 5, population: 3 };

test('signed LCM bins retain zeros, correction and the original starting population', () => {
  const result = aggregateSignedCorrelation(family, { traceCutoff: 5 });
  assert.deepEqual(result.lowBins, ['0', '1', '0', '-1/2', '0']);
  assert.equal(result.energy, '1/2');
  assert.ok(result.correctionBins > 0);
  assert.equal(result.q2Bins[3], result.q2);
  assert.notEqual(result.q2, aggregateSignedCorrelation({ ...family, population: 2 }).q2);
  assert.throws(() => aggregateSignedCorrelation(family, { maxProducts: 1 }), /budget/);
  assert.throws(() => aggregateSignedCorrelation({ ...family, labels: [2, 2] }), /increasing/);
});

test('the final short cross tile is reconstructed using both ordered factors', () => {
  const rows = [Array(25).fill('1'), Array(25).fill('2')];
  const tiles = [...gramTiles({ ...family, rows })];
  assert.equal(tiles.length, 3);
  const { left, right, target } = tiles[1];
  assert.equal(verifyOperatorReconstruction(target, { left, right }), true);
  target.entries.pop();
  assert.equal(verifyOperatorReconstruction(target, { left, right }), false);
});
