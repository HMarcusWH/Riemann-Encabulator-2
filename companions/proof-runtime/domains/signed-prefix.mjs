// Signed finite prefixes at separately chosen scales. No arithmetic source
// convention is implicit in this routine. The caller retains the original cells.
import { createHash } from 'node:crypto';
import { MAX_DIMENSION, array, readRational, record, requireThat, writeWireRational } from '../exact.mjs';
import { encodeProof } from '../verify.mjs';

function integer(value) {
  // Native sieve cells are safe JSON integers. Wider integers use canonical strings.
  const [n, d] = readRational(Number.isSafeInteger(value) ? String(value) : value, 'signed cell');
  requireThat(d === 1n, 'expected an integer cell or scale');
  return n;
}

/**
 * Each level maps output row h to scale * sum(source[first..floor(h/stride)]).
 * Both endpoints are included. Empty intervals contribute zero. Work accounts
 * for each source sum, each level and two operations per output coordinate.
 */
export function signedPrefixTransform(source, levels, limits = {}) {
  const policy = { maxWork: 1_000_000, maxDimension: MAX_DIMENSION, ...limits };
  const { maxWork, maxDimension } = record(policy, ['maxWork', 'maxDimension'], 'prefix limits');
  requireThat(Number.isSafeInteger(maxWork) && maxWork > 0 && maxWork <= 1_000_000
    && Number.isSafeInteger(maxDimension) && maxDimension > 0 && maxDimension <= MAX_DIMENSION,
  'invalid signed-prefix limits');
  requireThat(Array.isArray(source) && source.length && Array.isArray(levels) && levels.length,
    'expected a nonempty source and levels');
  const h = source.length, columns = levels.length;
  requireThat(h <= 4096 && columns <= maxDimension && h + columns + 2 * h * columns <= maxWork,
    'signed-prefix dimensions or work exceed policy', 'RESOURCE_LIMIT');
  array(source, h, 'source');
  array(levels, columns, 'levels');
  const definition = levels.map(level => {
    const { first, stride, scale } = record(level, ['first', 'stride', 'scale'], 'level');
    requireThat(Number.isSafeInteger(first) && first >= 0 && first <= h
      && Number.isSafeInteger(stride) && stride > 0, 'invalid prefix index or stride');
    return { first, stride, scale: integer(scale) };
  });
  const sums = [0n];
  for (const cell of source) sums.push(sums.at(-1) + integer(cell));
  const tiles = [];
  for (let offset = 0; offset < h; offset += maxDimension) {
    const rows = Math.min(maxDimension, h - offset), rowMajor = [];
    for (let i = offset; i < offset + rows; i++) {
      for (const { first, stride, scale } of definition) {
        const last = Math.floor(i / stride);
        const value = last < first ? 0n : scale * (sums[last + 1] - sums[first]);
        rowMajor.push(writeWireRational([value, 1n], 'signed prefix'));
      }
    }
    const tile = { columns, offset, rowMajor, rows };
    tiles.push({ ...tile, sha256: createHash('sha256').update(encodeProof(tile)).digest('hex') });
  }
  return tiles;
}

/** Dyadic control family on supplied signed cells. No prime or tail theorem is assumed. */
export function signedPrefixProblem(source, limits = {}) {
  requireThat(Array.isArray(source) && source.length >= 4 && Number.isInteger(Math.log2(source.length)),
    'expected a power of two starting at four');
  const n = Math.log2(source.length);
  const levels = Array.from({ length: n - 1 }, (_, j) => ({
    first: 2 ** Math.floor((n - j) / 2), stride: 2 ** j, scale: 4 ** j,
  }));
  const tiles = signedPrefixTransform(source, levels, limits);
  return { kind: 'positiveRealHingeV1', rows: source.length, columns: levels.length,
    rowMajor: tiles.flatMap(tile => tile.rowMajor), signs: ['-1', '1'] };
}
