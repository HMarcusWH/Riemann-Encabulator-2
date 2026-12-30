export const MAX_DIMENSION = 24;
// Policy version 2 raises the ceiling for the linear rules only.
export const MAX_LINEAR_DIMENSION = 1024;
let dimensionLimit = MAX_DIMENSION;

/** The dimension ceiling in force for the rule being checked. */
export const dimensionCeiling = () => dimensionLimit;

/** Run one check under another dimension ceiling, then restore the previous one. */
export function withDimensionLimit(limit, check) {
  const saved = dimensionLimit;
  dimensionLimit = limit;
  try {
    return check();
  } finally {
    dimensionLimit = saved;
  }
}
export const MAX_RATIONAL_DIGITS = 256;
const MAX_WORK_BITS = 16_384n;
const CANONICAL_INTEGER = /^(?:0|-?[1-9][0-9]*)$/;

export class ProofError extends Error {
  constructor(code, message) {
    super(message);
    this.name = 'ProofError';
    this.code = code;
  }
}

export function requireThat(condition, message, code = 'INVALID_PROOF') {
  if (!condition) throw new ProofError(code, message);
}

export function record(value, fields, label) {
  requireThat(value !== null && typeof value === 'object' && !Array.isArray(value), `${label} must be an object`);
  const keys = Object.keys(value);
  requireThat(keys.length === fields.length && fields.every(field => Object.hasOwn(value, field)),
    `${label} must contain exactly ${fields.join(', ')}`);
  return value;
}

export function array(value, length, label) {
  requireThat(Array.isArray(value) && value.length === length, `${label} must have ${length} entries`);
  for (let i = 0; i < length; i++) requireThat(Object.hasOwn(value, i), `${label} must have an entry at position ${i}`);
  return value;
}

function abs(value) {
  return value < 0n ? -value : value;
}

function gcd(left, right) {
  left = abs(left);
  right = abs(right);
  while (right !== 0n) {
    [left, right] = [right, left % right];
  }
  return left;
}

function rational(num, den = 1n) {
  requireThat(den !== 0n, 'a rational denominator is zero');
  if (den < 0n) return rational(-num, -den);
  requireThat((abs(num) >> MAX_WORK_BITS) === 0n && (den >> MAX_WORK_BITS) === 0n,
    'exact intermediate exceeds the arithmetic resource budget', 'RESOURCE_LIMIT');
  // The budget applies to the unreduced pair, even for zero or integral results.
  if (den === 1n) return [num, den];
  if (num === 0n) return [0n, 1n];
  const divisor = gcd(num, den);
  if (divisor === 1n) return [num, den];
  return [num / divisor, den / divisor];
}

export const ZERO = Object.freeze([0n, 1n]);
export const ONE = Object.freeze([1n, 1n]);

export function readRational(value, label) {
  requireThat(typeof value === 'string', `${label} must be a rational string`);
  requireThat(value.length <= 2 * MAX_RATIONAL_DIGITS + 2, `${label} exceeds the rational input budget`, 'RESOURCE_LIMIT');
  const parts = value.split('/');
  requireThat(parts.length <= 2 && parts.every(part => CANONICAL_INTEGER.test(part)), `${label} is not a canonical rational`);
  requireThat(parts.every(part => part.replace('-', '').length <= MAX_RATIONAL_DIGITS),
    `${label} exceeds the rational input budget`, 'RESOURCE_LIMIT');
  const result = rational(BigInt(parts[0]), BigInt(parts[1] ?? '1'));
  requireThat(writeRational(result) === value, `${label} is not reduced or has an invalid sign`);
  return result;
}

export function writeRational([num, den]) {
  return den === 1n ? `${num}` : `${num}/${den}`;
}

export function writeWireRational(value, label = 'rational output') {
  const encoded = writeRational(value);
  readRational(encoded, label);
  return encoded;
}

export const zero = value => value[0] === 0n;
export const positive = value => value[0] > 0n;
export const equal = (left, right) => left[0] === right[0] && left[1] === right[1];
export const negate = ([num, den]) => [-num, den];
export const add = ([a, b], [c, d]) => rational(a * d + c * b, b * d);
export const subtract = (left, right) => add(left, negate(right));
export const multiply = ([a, b], [c, d]) => rational(a * c, b * d);
export const divide = ([a, b], [c, d]) => rational(a * d, b * c);
export const half = value => divide(value, [2n, 1n]);

export function dimension(value, label, min = 0) {
  requireThat(Array.isArray(value) && value.length >= min, `${label} has an invalid dimension`);
  if (value.length > dimensionLimit) {
    // The limit name lets a version 2 policy report which ceiling applied.
    throw Object.assign(new ProofError('RESOURCE_LIMIT', `${label} exceeds the dimension budget`), { limit: 'dimension' });
  }
  array(value, value.length, label);
  return value.length;
}

export function readVector(value, size, label) {
  array(value, size, label);
  return Array.from({ length: size }, (_, i) => readRational(value[i], `${label}[${i}]`));
}

export function readMatrix(value, rows, columns, label) {
  array(value, rows, label);
  return Array.from({ length: rows }, (_, i) => readVector(value[i], columns, `${label}[${i}]`));
}

export const writeVector = vector => vector.map(writeRational);
export const writeMatrix = matrix => matrix.map(writeVector);
export const sameVector = (left, right) => left.length === right.length && left.every((entry, i) => equal(entry, right[i]));
export const sameMatrix = (left, right) => left.length === right.length && left.every((row, i) => sameVector(row, right[i]));

// Raw operations need dense shapes independently of wire-policy dimension limits.
function denseLength(value, label) {
  requireThat(Array.isArray(value), `${label} must be an array`);
  return array(value, value.length, label).length;
}

function checkPair(left, right) {
  array(right, denseLength(left, 'left vector'), 'right vector');
}

function checkRows(matrix, width) {
  const rows = denseLength(matrix, 'matrix');
  for (const row of matrix) array(row, width ?? rows, 'matrix row');
}

export const vectorAdd = (left, right) => {
  checkPair(left, right);
  return left.map((entry, i) => add(entry, right[i]));
};

const dotUnchecked = (left, right) => left.reduce((sum, entry, i) => {
  const term = multiply(entry, right[i]);
  // Both partial sum and term are already checked and reduced. Adding 0/1
  // cannot increase either intermediate width or require another GCD.
  if (zero(sum)) return term;
  return zero(term) ? sum : add(sum, term);
}, ZERO);

export const dot = (left, right) => {
  checkPair(left, right);
  return dotUnchecked(left, right);
};

const productUnchecked = (matrix, vector) => matrix.map(row => dotUnchecked(row, vector));
export const matrixVector = (matrix, vector) => {
  checkRows(matrix, denseLength(vector, 'vector'));
  return productUnchecked(matrix, vector);
};
export const quadratic = (matrix, vector) => dot(vector, matrixVector(matrix, vector));

export function restriction(matrix, columns) {
  checkRows(matrix);
  checkRows(columns, matrix.length);
  const transformed = columns.map(direction => productUnchecked(matrix, direction));
  return columns.map(direction => transformed.map(value => dotUnchecked(direction, value)));
}

export function readSymmetricMatrix(value, label) {
  const size = dimension(value, label, 1);
  const matrix = readMatrix(value, size, size, label);
  requireThat(matrix.every((row, i) => row.every((entry, j) => equal(entry, matrix[j][i]))), `${label} must be symmetric`);
  return matrix;
}

export function problem(input) {
  const { hessian, linear, constraints, rhs } = record(input, ['hessian', 'linear', 'constraints', 'rhs'], 'quadratic problem');
  const H = readSymmetricMatrix(hessian, 'Hessian');
  const variables = H.length;
  const rows = dimension(constraints, 'constraint rows');
  return { variables, rows, H, c: readVector(linear, variables, 'linear term'),
    A: readMatrix(constraints, rows, variables, 'constraints'), b: readVector(rhs, rows, 'constraint right hand side') };
}

export function writeProblem({ H, c, A, b }) {
  return { hessian: writeMatrix(H), linear: writeVector(c), constraints: writeMatrix(A), rhs: writeVector(b) };
}

export function signedGram(left, right, coefficient) {
  checkPair(left, right);
  return left.map((entry, i) => left.map((other, j) =>
    multiply(coefficient, subtract(multiply(entry, other), multiply(right[i], right[j])))));
}

export function explicitGram(left, right) {
  const square = dot(left, left);
  const cross = dot(left, right);
  const determinant = subtract(multiply(square, dot(right, right)), multiply(cross, cross));
  const vector = left.map((entry, i) => subtract(multiply(square, right[i]), multiply(cross, entry)));
  return { determinant, vector };
}
