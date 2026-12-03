import {
  MAX_DIMENSION, ONE, ZERO, add, array, dot, equal, multiply, readMatrix, readVector,
  record, requireThat,
} from '../exact.mjs';
import { contractTensors } from './finite.mjs';

const MAX_ORDER = 6;
const MAX_ENTRIES = 4096;
const MAX_WORK = 65_536;
const product = dimensions => dimensions.reduce((size, extent) => size * extent, 1);
const natural = value => Number.isSafeInteger(value) && value >= 0 && !Object.is(value, -0);

function checkedShape(value) {
  requireThat(Array.isArray(value) && value.length <= MAX_ORDER, 'invalid tensor rank');
  array(value, value.length, 'tensor shape');
  requireThat(value.every(n => natural(n) && n <= MAX_DIMENSION), 'invalid tensor extent');
  requireThat(product(value) <= MAX_ENTRIES, 'tensor size budget exceeded', 'RESOURCE_LIMIT');
  return value;
}

function checkedTensor(tensor) {
  const { shape, entries } = record(tensor, ['shape', 'entries'], 'tensor');
  checkedShape(shape);
  return readVector(entries, product(shape), 'tensor entries');
}

function indices(value, bound, label, count) {
  requireThat(Array.isArray(value) && value.length === count, `invalid ${label} length`);
  array(value, count, label);
  requireThat(value.every(i => natural(i) && i < bound) && new Set(value).size === count,
    `invalid or repeated index in ${label}`);
  return value;
}

// Coordinates are only requested for actual entries, so all divisors are positive.
function coordinates(index, shape) {
  const result = Array(shape.length);
  for (let axis = shape.length - 1; axis >= 0; axis--) {
    result[axis] = index % shape[axis];
    index = Math.floor(index / shape[axis]);
  }
  return result;
}

function checkWork(required, limit) {
  requireThat(natural(limit) && limit <= MAX_WORK, 'invalid tensor work budget');
  requireThat(required <= limit, 'tensor work budget exhausted', 'RESOURCE_LIMIT');
}

/** Reinterpret row-major storage at an equal-size shape, returning independent arrays. */
export function reshapeTensor(tensor, shape) {
  checkedTensor(tensor);
  checkedShape(shape);
  requireThat(product(shape) === tensor.entries.length, 'reshape changes tensor size');
  return { shape: [...shape], entries: [...tensor.entries] };
}

/** Output axis k corresponds to input axis order[k]. */
export function permuteTensorAxes(tensor, order) {
  checkedTensor(tensor);
  indices(order, tensor.shape.length, 'axis permutation', tensor.shape.length);
  const shape = order.map(axis => tensor.shape[axis]);
  const entries = Array(tensor.entries.length);
  for (let i = 0; i < entries.length; i++) {
    const source = coordinates(i, tensor.shape);
    const destination = order.reduce((offset, axis, k) => offset * shape[k] + source[axis], 0);
    entries[destination] = tensor.entries[i];
  }
  return { shape, entries };
}

/** Matrix rows follow rowAxes in order. Other axes form columns in original order. */
export function flattenTensor(tensor, rowAxes) {
  const { shape } = record(tensor, ['shape', 'entries'], 'tensor');
  checkedShape(shape);
  requireThat(Array.isArray(rowAxes) && rowAxes.length <= shape.length, 'invalid flattening axes');
  indices(rowAxes, shape.length, 'flattening axes', rowAxes.length);
  const columnAxes = shape.map((_, i) => i).filter(i => !rowAxes.includes(i));
  const ordered = permuteTensorAxes(tensor, [...rowAxes, ...columnAxes]);
  return {
    rows: product(rowAxes.map(i => shape[i])),
    columns: product(columnAxes.map(i => shape[i])),
    entries: ordered.entries,
  };
}

/** Apply a row-major [output,input] matrix to one axis of a tensor in standard coordinates. */
export function applyTensorMode(tensor, axis, matrix) {
  const { shape } = record(tensor, ['shape', 'entries'], 'tensor');
  checkedShape(shape);
  requireThat(natural(axis) && axis < shape.length, 'invalid tensor mode');
  const { shape: matrixShape } = record(matrix, ['shape', 'entries'], 'mode matrix');
  checkedShape(matrixShape);
  requireThat(matrixShape.length === 2 && matrixShape[1] === shape[axis], 'incompatible mode matrix');
  const contracted = contractTensors(matrix, tensor, [[1, axis]]);
  const order = shape.map((_, i) => i < axis ? i + 1 : i === axis ? 0 : i);
  return permuteTensorAxes(contracted, order);
}

/** Full rational CP identity. Acceptance bounds CP rank above by the number of terms. */
export function verifyTensorCPDecomposition(tensor, terms, work = MAX_WORK) {
  const expected = checkedTensor(tensor);
  const { shape } = tensor;
  requireThat(shape.length >= 2, 'CP verification requires at least two axes');
  requireThat(Array.isArray(terms), 'CP terms must be an array');
  requireThat(terms.length <= MAX_DIMENSION, 'CP term budget exceeded', 'RESOURCE_LIMIT');
  const factorCount = shape.reduce((sum, extent) => sum + extent, 0);
  checkWork(terms.length * factorCount + expected.length * (1 + terms.length * (shape.length + 1)), work);
  array(terms, terms.length, 'CP terms');
  const factors = terms.map(term => array(term, shape.length, 'CP factor list')
    .map((vector, axis) => readVector(vector, shape[axis], 'CP factor')));
  return expected.every((value, index) => {
    const point = coordinates(index, shape);
    let total = ZERO;
    for (const term of factors) {
      const component = term.reduce((accumulator, vector, axis) => multiply(accumulator, vector[point[axis]]), ONE);
      total = add(total, component);
    }
    return equal(total, value);
  });
}

/** A nonsingular k-by-k flattening minor certifies CP rank at least k over Q. */
export function verifyTensorRankLowerBound(tensor, witness, work = MAX_WORK) {
  const { rowAxes, rows, columns, inverse } = record(witness,
    ['rowAxes', 'rows', 'columns', 'inverse'], 'flattening minor witness');
  const flat = flattenTensor(tensor, rowAxes);
  requireThat(tensor.shape.length >= 2, 'CP verification requires at least two axes');
  requireThat(Array.isArray(rows) && rows.length <= MAX_DIMENSION, 'invalid flattening minor size');
  const k = rows.length;
  indices(rows, flat.rows, 'minor rows', k);
  indices(columns, flat.columns, 'minor columns', k);
  checkWork(flat.entries.length + k * k + k ** 3, work);
  const supplied = readMatrix(inverse, k, k, 'minor inverse');
  const inverseColumns = columns.map((_, j) => supplied.map(row => row[j]));
  return rows.every((r, i) => {
    const minorRow = readVector(columns.map(c => flat.entries[r * flat.columns + c]), k, 'minor row');
    return inverseColumns.every((column, j) => equal(dot(minorRow, column), i === j ? ONE : ZERO));
  });
}
