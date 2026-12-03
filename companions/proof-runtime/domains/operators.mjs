import {
  MAX_DIMENSION, ZERO, add, array, equal, multiply, readRational, record,
  requireThat, writeWireRational, zero,
} from '../exact.mjs';

const MAX_ENTRIES = MAX_DIMENSION ** 2;
const DEFAULT_WORK = 50_000;
const MAX_WORK = 100_000;

function workBudget(limit) {
  requireThat(Number.isSafeInteger(limit) && limit >= 0 && limit <= MAX_WORK, 'invalid operator work budget');
  let remaining = limit;
  return (amount = 1) => {
    requireThat(amount <= remaining, 'operator work budget exhausted', 'RESOURCE_LIMIT');
    remaining -= amount;
  };
}

function natural(value) {
  return Number.isSafeInteger(value) && value >= 0 && !Object.is(value, -0);
}

function boundedDimension(value, label) {
  requireThat(natural(value), `${label} must be a nonnegative integer`);
  requireThat(value <= MAX_DIMENSION, `${label} exceeds the dimension budget`, 'RESOURCE_LIMIT');
}

// Use a single stride so the same key can be compared across operators.
const index = (row, column) => row * MAX_DIMENSION + column;
const rowOf = key => Math.floor(key / MAX_DIMENSION);
const columnOf = key => key % MAX_DIMENSION;

function readOperator(value, charge, label) {
  const { rows, columns, entries } = record(value, ['rows', 'columns', 'entries'], label);
  boundedDimension(rows, `${label} rows`);
  boundedDimension(columns, `${label} columns`);
  requireThat(Array.isArray(entries), `${label} entries must be an array`);
  const count = entries.length;
  requireThat(count <= MAX_ENTRIES, `${label} exceeds the entry budget`, 'RESOURCE_LIMIT');
  requireThat(count <= rows * columns, `${label} has more entries than coordinates`);
  charge(count + 1);
  array(entries, count, `${label} entries`);
  const values = new Map();
  let previous = -1;
  for (let i = 0; i < count; i++) {
    const { row, column, coefficient } = record(entries[i], ['row', 'column', 'coefficient'], 'operator entry');
    requireThat(natural(row) && row < rows && natural(column) && column < columns,
      'operator entry is outside the declared shape');
    const key = index(row, column);
    requireThat(previous < key, 'operator entries must be in strictly ascending row-major order');
    const scalar = readRational(coefficient, 'operator coefficient');
    requireThat(!zero(scalar), 'operator entries must have nonzero coefficients');
    values.set(key, scalar);
    previous = key;
  }
  return { rows, columns, values };
}

function writeOperator({ rows, columns, values }, charge) {
  const entries = [];
  charge(rows * columns + values.size);
  for (let row = 0; row < rows; row++) {
    for (let column = 0; column < columns; column++) {
      const scalar = values.get(index(row, column));
      if (scalar !== undefined) entries.push({ row, column, coefficient: writeWireRational(scalar) });
    }
  }
  return { rows, columns, entries };
}

function accumulate(values, key, scalar) {
  const result = add(values.get(key) ?? ZERO, scalar);
  if (zero(result)) values.delete(key);
  else values.set(key, result);
}

function product(left, right, charge) {
  const rightRows = Array.from({ length: right.rows }, () => []);
  charge(right.rows + right.values.size);
  for (const [key, scalar] of right.values) rightRows[rowOf(key)].push([columnOf(key), scalar]);
  const values = new Map();
  for (const [key, scalar] of left.values) {
    charge();
    const row = rowOf(key);
    for (const [column, other] of rightRows[columnOf(key)]) {
      charge();
      accumulate(values, index(row, column), multiply(scalar, other));
    }
  }
  return { rows: left.rows, columns: right.columns, values };
}

function sameOperator(left, right, charge) {
  if (left.rows !== right.rows || left.columns !== right.columns || left.values.size !== right.values.size) {
    return false;
  }
  for (const [key, scalar] of left.values) {
    charge();
    if (!equal(scalar, right.values.get(key) ?? ZERO)) return false;
  }
  return true;
}

function checkedTranspose(operator, candidate, charge) {
  if (operator.rows !== candidate.columns || operator.columns !== candidate.rows
    || operator.values.size !== candidate.values.size) return false;
  // Match every original entry against the supplied transposed coordinate.
  for (const [key, scalar] of operator.values) {
    charge();
    const candidateKey = index(columnOf(key), rowOf(key));
    if (!equal(scalar, candidate.values.get(candidateKey) ?? ZERO)) return false;
  }
  return true;
}

/** Add two operators on the same pair of standard rational coordinate spaces. */
export function addOperators(left, right, work = DEFAULT_WORK) {
  const charge = workBudget(work);
  const a = readOperator(left, charge, 'left operator');
  const b = readOperator(right, charge, 'right operator');
  requireThat(a.rows === b.rows && a.columns === b.columns, 'operator addition shape mismatch');
  charge(a.values.size + b.values.size);
  const values = new Map(a.values);
  for (const [key, scalar] of b.values) accumulate(values, key, scalar);
  return writeOperator({ rows: a.rows, columns: a.columns, values }, charge);
}

/** Apply an operator to a canonical exact vector in its domain. */
export function applyOperator(operator, vector, work = DEFAULT_WORK) {
  const charge = workBudget(work);
  const a = readOperator(operator, charge, 'operator');
  charge(a.columns + a.rows + a.values.size);
  array(vector, a.columns, 'operator input vector');
  const x = Array.from({ length: a.columns }, (_, i) => readRational(vector[i], `operator input vector[${i}]`));
  const result = Array(a.rows).fill(ZERO);
  for (const [key, scalar] of a.values) {
    const row = rowOf(key);
    result[row] = add(result[row], multiply(scalar, x[columnOf(key)]));
  }
  return result.map(scalar => writeWireRational(scalar));
}

/** Compose left after right. The inner coordinate spaces must agree. */
export function composeOperators(left, right, work = DEFAULT_WORK) {
  const charge = workBudget(work);
  const a = readOperator(left, charge, 'left operator');
  const b = readOperator(right, charge, 'right operator');
  requireThat(a.columns === b.rows, 'operator composition domain mismatch');
  return writeOperator(product(a, b, charge), charge);
}

/** Construct the adjoint for the standard rational dot products. */
export function adjointOperator(operator, work = DEFAULT_WORK) {
  const charge = workBudget(work);
  const a = readOperator(operator, charge, 'operator');
  charge(a.values.size);
  const values = new Map();
  for (const [key, scalar] of a.values) values.set(index(columnOf(key), rowOf(key)), scalar);
  return writeOperator({ rows: a.columns, columns: a.rows, values }, charge);
}

/** Verify the complete transposed sparse table against the original operator. */
export function verifyOperatorAdjoint(operator, candidate, work = DEFAULT_WORK) {
  const charge = workBudget(work);
  const a = readOperator(operator, charge, 'operator');
  const transpose = readOperator(candidate, charge, 'adjoint candidate');
  return checkedTranspose(a, transpose, charge);
}

/** Verify the exact factorization target = left * right. */
export function verifyOperatorReconstruction(target, witness, work = DEFAULT_WORK) {
  const charge = workBudget(work);
  const { left, right } = record(witness, ['left', 'right'], 'reconstruction witness');
  const a = readOperator(target, charge, 'target operator');
  const l = readOperator(left, charge, 'left factor');
  const r = readOperator(right, charge, 'right factor');
  return l.columns === r.rows && a.rows === l.rows && a.columns === r.columns
    && sameOperator(a, product(l, r, charge), charge);
}

/** Verify target = factor^T * factor with the actual adjoint of the supplied factor. */
export function verifyGramReconstruction(target, witness, work = DEFAULT_WORK) {
  const charge = workBudget(work);
  const { factor, adjoint } = record(witness, ['factor', 'adjoint'], 'Gram reconstruction witness');
  const a = readOperator(target, charge, 'target operator');
  const f = readOperator(factor, charge, 'Gram factor');
  const t = readOperator(adjoint, charge, 'Gram adjoint');
  return a.rows === f.columns && a.columns === f.columns
    && checkedTranspose(f, t, charge) && sameOperator(a, product(t, f, charge), charge);
}
