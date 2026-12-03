import test from 'node:test';
import assert from 'node:assert/strict';
import { contractTensors } from './finite.mjs';
import {
  applyTensorMode, flattenTensor, permuteTensorAxes, reshapeTensor,
  verifyTensorCPDecomposition, verifyTensorRankLowerBound,
} from './tensors.mjs';

const tensor = (shape, entries) => ({ shape, entries: entries.map(String) });
const serial = (shape, count) => tensor(shape, Array.from({ length: count }, (_, i) => i - 3));
const limited = error => error.code === 'RESOURCE_LIMIT';

test('all order-three permutations preserve labeled coordinates, including empty axes', () => {
  const orders = [[0, 1, 2], [0, 2, 1], [1, 0, 2], [1, 2, 0], [2, 0, 1], [2, 1, 0]];
  for (const shape of [[2, 3, 4], [1, 2, 1], [2, 0, 3]]) {
    const [a, b, c] = shape;
    const input = serial(shape, a * b * c);
    for (const order of orders) {
      const actual = permuteTensorAxes(input, order);
      assert.deepEqual(actual.shape, order.map(i => shape[i]));
      const inv = [order.indexOf(0), order.indexOf(1), order.indexOf(2)];
      const expected = [];
      for (let x = 0; x < actual.shape[0]; x++) {
        for (let y = 0; y < actual.shape[1]; y++) {
          for (let z = 0; z < actual.shape[2]; z++) {
            const at = [x, y, z];
            expected.push(String((at[inv[0]] * b + at[inv[1]]) * c + at[inv[2]] - 3));
          }
        }
      }
      assert.deepEqual(actual.entries, expected);
      assert.deepEqual(permuteTensorAxes(actual, inv), input);
    }
  }
});

test('reshape and flatten preserve scalar and empty shapes and copy the original arrays', () => {
  const source = tensor([2, 2], [1, 2, 3, 4]);
  const reshaped = reshapeTensor(source, [4]);
  reshaped.entries[1] = '9';
  assert.equal(source.entries[1], '2');
  assert.deepEqual(reshapeTensor(tensor([], [7]), [1, 1]), tensor([1, 1], [7]));
  assert.deepEqual(permuteTensorAxes(tensor([], ['1/2']), []), tensor([], ['1/2']));
  assert.deepEqual(flattenTensor(source, [1]), { rows: 2, columns: 2, entries: ['1', '3', '2', '4'] });
  assert.deepEqual(flattenTensor(tensor([0, 3], []), [1]), { rows: 3, columns: 0, entries: [] });
  assert.deepEqual(flattenTensor(tensor([], ['3']), []), { rows: 1, columns: 1, entries: ['3'] });
  assert.throws(() => reshapeTensor(source, [3]));
  assert.throws(() => permuteTensorAxes(source, [1, 1]));
  assert.throws(() => flattenTensor(source, Array(1)));
  assert.throws(() => reshapeTensor({ shape: [1], entries: Array(1) }, []));
});

test('mode maps preserve other axes, including rectangular, rational and zero maps', () => {
  const input = serial([2, 2, 3], 12);
  const matrix = tensor([3, 2], [1, 2, -3, 1, 4, -2]);
  const expected = [];
  for (let i = 0; i < 2; i++) {
    for (const [a, b] of [[1, 2], [-3, 1], [4, -2]]) {
      for (let k = 0; k < 3; k++) expected.push(a * (6 * i + k - 3) + b * (6 * i + k));
    }
  }
  assert.deepEqual(applyTensorMode(input, 1, matrix), tensor([2, 3, 3], expected));
  assert.deepEqual(applyTensorMode(tensor([2, 2], [1, 2, 3, 4]), 1, tensor([1, 2], ['1/2', '-1/2'])),
    tensor([2, 1], ['-1/2', '-1/2']));
  const x = tensor([2], [1, 2]);
  const a = tensor([2, 2], [1, 1, 0, 1]);
  const b = tensor([2, 2], [1, 0, 1, 1]);
  assert.deepEqual(applyTensorMode(applyTensorMode(x, 0, a), 0, b), tensor([2], [3, 5]));
  assert.deepEqual(applyTensorMode(applyTensorMode(x, 0, b), 0, a), tensor([2], [4, 3]));
  assert.deepEqual(applyTensorMode(tensor([2, 0], []), 1, tensor([3, 0], [])), tensor([2, 3], [0, 0, 0, 0, 0, 0]));
  assert.throws(() => applyTensorMode(input, 2, matrix));
  assert.throws(() => applyTensorMode(serial([24, 24, 7], 4032), 0, serial([24, 24], 576)), limited);
});

test('CP certificates check every rational component and both rank bounds', () => {
  const left = tensor([2], [1, 0]);
  const right = tensor([2], [0, 1]);
  assert.deepEqual(contractTensors(left, right, []), tensor([2, 2], [0, 1, 0, 0]));
  const diagonal = tensor([2, 2, 2], [1, 0, 0, 0, 0, 0, 0, '-1/2']);
  const terms = [
    [left.entries, left.entries, left.entries],
    [right.entries, right.entries, ['0', '-1/2']],
  ];
  assert.equal(verifyTensorCPDecomposition(diagonal, terms), true);
  assert.equal(verifyTensorCPDecomposition(diagonal, terms.slice(0, 1)), false);
  const changed = structuredClone(diagonal);
  changed.entries[3] = '1';
  assert.equal(verifyTensorCPDecomposition(changed, terms), false);
  const lower = { rowAxes: [2], rows: [0, 1], columns: [0, 3], inverse: [['1', '0'], ['0', '-2']] };
  assert.equal(verifyTensorRankLowerBound(diagonal, lower), true);
  assert.equal(verifyTensorRankLowerBound(diagonal, { ...lower, columns: [0, 1] }), false);
  assert.equal(verifyTensorRankLowerBound(diagonal, { ...lower, inverse: [['1', '0'], ['0', '2']] }), false);
  assert.throws(() => verifyTensorRankLowerBound(diagonal, { ...lower, columns: [0, 0] }));
  assert.throws(() => verifyTensorCPDecomposition(diagonal, terms, 0), limited);
  assert.throws(() => verifyTensorRankLowerBound(diagonal, lower, 0), limited);
});

test('zero-rank identity, vacuous extent and term validation', () => {
  assert.equal(verifyTensorCPDecomposition(tensor([1, 2], [0, 0]), []), true);
  assert.equal(verifyTensorCPDecomposition(tensor([1, 2], [1, 0]), []), false);
  const empty = tensor([2, 0], []);
  assert.equal(verifyTensorCPDecomposition(empty, [[['1', '2'], []]]), true);
  assert.throws(() => verifyTensorCPDecomposition(empty, [[['1', '2'], Array(1)]]));
  assert.throws(() => verifyTensorCPDecomposition(empty, Array(25)), limited);
  assert.equal(verifyTensorRankLowerBound(empty, { rowAxes: [0], rows: [], columns: [], inverse: [] }), true);
});

test('all tensor operations use the checked indexed values exactly once', () => {
  // Dense arrays need only indexed entries. Enumerable accessor fields record
  // reads so the test covers one snapshot per argument for the whole operation.
  function indexed(values) {
    const result = Array(values.length);
    for (const [i, value] of values.entries()) {
      singleRead(result, i, Array.isArray(value) ? indexed(value) : value);
    }
    return Object.setPrototypeOf(result, null);
  }
  function singleRead(object, key, value) {
    let seen = false;
    Object.defineProperty(object, key, { enumerable: true, get() {
      assert.equal(seen, false, `read ${String(key)} more than once`);
      seen = true;
      return value;
    } });
  }
  function input(shape, entries) {
    const result = {};
    singleRead(result, 'shape', indexed(shape));
    singleRead(result, 'entries', indexed(entries));
    return result;
  }
  const matrix = () => input([2, 2], ['2', '1', '0', '3']);
  const transposed = ['2', '0', '1', '3'];
  assert.deepEqual(reshapeTensor(matrix(), indexed([4])), tensor([4], [2, 1, 0, 3]));
  assert.deepEqual(permuteTensorAxes(matrix(), indexed([1, 0])), tensor([2, 2], transposed));
  assert.deepEqual(flattenTensor(matrix(), indexed([1])), { rows: 2, columns: 2, entries: transposed });
  assert.deepEqual(applyTensorMode(matrix(), 1, input([1, 2], ['1', '2'])), tensor([2, 1], [4, 6]));

  const terms = [[['1', '0'], ['2', '1']], [['0', '1'], ['0', '3']]];
  assert.equal(verifyTensorCPDecomposition(matrix(), indexed(terms)), true);
  assert.equal(verifyTensorCPDecomposition(matrix(), indexed(terms.slice(0, 1))), false);
  function minor(inverse) {
    return { rowAxes: indexed([0]), rows: indexed([0, 1]), columns: indexed([0, 1]), inverse: indexed(inverse) };
  }
  assert.equal(verifyTensorRankLowerBound(matrix(), minor([['1/2', '-1/6'], ['0', '1/3']])), true);
  assert.equal(verifyTensorRankLowerBound(matrix(), minor([['1/2', '1/6'], ['0', '1/3']])), false);
});
