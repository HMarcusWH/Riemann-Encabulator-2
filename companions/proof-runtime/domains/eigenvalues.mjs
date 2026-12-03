import {
  ONE, ZERO, add, array, dimension, divide, matrixVector, multiply, negate, readSymmetricMatrix,
  requireThat, writeWireRational,
} from '../exact.mjs';
import { isolateRealRoots, signAtRealRoot } from './algebra.mjs';

const MAX_ORDER = 8;

function checkedMatrix(input) {
  const size = dimension(input, 'symmetric matrix');
  requireThat(size <= MAX_ORDER, 'exact eigenvalue matrix order budget exceeded', 'RESOURCE_LIMIT');
  if (size === 0) return [];
  const rows = Array.from({ length: size }, (_, i) => {
    const row = array(input[i], size, `matrix row ${i}`);
    return Array.from({ length: size }, (_, j) => row[j]);
  });
  return readSymmetricMatrix(rows, 'symmetric matrix');
}

const integer = value => [BigInt(value), 1n];
const wire = coefficients => coefficients.map(value => writeWireRational(value, 'characteristic coefficient'));

function characteristic(matrix) {
  const size = matrix.length;
  const coefficients = Array(size + 1).fill(ZERO);
  coefficients[size] = ONE;
  let iterate = Array.from({ length: size }, (_, i) =>
    Array.from({ length: size }, (_, j) => i === j ? ONE : ZERO));
  // Faddeev–LeVerrier recurrence for det(z I − A).
  for (let k = 1; k <= size; k++) {
    const columns = Array.from({ length: size }, (_, j) =>
      matrixVector(matrix, iterate.map(row => row[j])));
    const trace = columns.reduce((sum, column, j) => add(sum, column[j]), ZERO);
    const coefficient = negate(divide(trace, integer(k)));
    coefficients[size - k] = coefficient;
    if (k < size) {
      iterate = Array.from({ length: size }, (_, i) =>
        columns.map((column, j) => i === j ? add(column[i], coefficient) : column[i]));
    }
  }
  return coefficients;
}

function derivativeTable(polynomial) {
  const derivatives = [];
  while (polynomial.length > 1) {
    polynomial = polynomial.slice(1).map((coefficient, i) => multiply(coefficient, integer(i + 1)));
    derivatives.push(wire(polynomial));
  }
  return derivatives;
}

/** Return the monic polynomial det(z I − A) in ascending coefficient order. */
export function symmetricCharacteristicPolynomial(matrix) {
  return wire(characteristic(checkedMatrix(matrix)));
}

/** Isolate every distinct eigenvalue and check its exact algebraic multiplicity. */
export function isolateSymmetricEigenvalues(matrix, splits = 256) {
  const parsed = checkedMatrix(matrix);
  const polynomial = characteristic(parsed);
  const coefficients = wire(polynomial);
  const roots = isolateRealRoots(coefficients, splits);
  const derivatives = derivativeTable(polynomial);
  const eigenvalues = roots.map(root => {
    const firstNonzero = derivatives.findIndex(values => signAtRealRoot(root, values, splits) !== 0);
    requireThat(firstNonzero !== -1, 'characteristic root has no nonzero derivative');
    return { root, multiplicity: firstNonzero + 1 };
  });
  requireThat(eigenvalues.reduce((sum, entry) => sum + entry.multiplicity, 0) === parsed.length,
    'symmetric spectrum does not account for the full characteristic degree');
  return { coefficients, eigenvalues };
}
