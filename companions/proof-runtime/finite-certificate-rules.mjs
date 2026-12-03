import {
  MAX_DIMENSION, dimension, dot, readMatrix, readVector, record, requireThat, writeMatrix, writeVector, zero,
} from './exact.mjs';
import { verifySumOfSquares } from './domains/certificates.mjs';

export function readProofLinearSystem(input) {
  const { variables, matrix, rhs } = record(input, ['variables', 'matrix', 'rhs'], 'linear system');
  requireThat(Number.isSafeInteger(variables) && variables >= 0, 'invalid linear system variable count');
  requireThat(variables <= MAX_DIMENSION, 'linear system variable count exceeds the dimension budget', 'RESOURCE_LIMIT');
  const rows = dimension(matrix, 'linear system rows');
  return {
    variables,
    matrix: readMatrix(matrix, rows, variables, 'linear system matrix'),
    rhs: readVector(rhs, rows, 'linear system right-hand side'),
  };
}

export function writeProofLinearSystem({ variables, matrix, rhs }) {
  return { variables, matrix: writeMatrix(matrix), rhs: writeVector(rhs) };
}

export function readProofPolynomial(value) {
  const coefficients = readVector(value, dimension(value, 'polynomial coefficients', 1), 'polynomial coefficients');
  requireThat(coefficients.length === 1 || !zero(coefficients.at(-1)), 'polynomial coefficients have a trailing zero');
  return coefficients;
}

export const finiteCertificateRules = [
  ['rationalLinearSystem', {
    inputs: [],
    check: (_, value) => readProofLinearSystem(value),
  }],
  ['linearInconsistency', {
    inputs: ['rationalLinearSystem'],
    check: ([source], witness) => {
      const { left } = record(witness, ['left'], 'linear inconsistency witness');
      const multiplier = readVector(left, source.matrix.length, 'left obstruction');
      const columns = Array.from({ length: source.variables }, (_, j) => source.matrix.map(row => row[j]));
      requireThat(columns.every(column => zero(dot(column, multiplier))), 'left obstruction does not annihilate the original matrix');
      requireThat(!zero(dot(source.rhs, multiplier)), 'left obstruction annihilates the original right-hand side');
      return { statement: { type: 'linearSystemInconsistent', system: writeProofLinearSystem(source) } };
    },
  }],
  ['rationalPolynomial', {
    inputs: [],
    check: (_, value) => writeVector(readProofPolynomial(value)),
  }],
  ['sumOfSquares', {
    inputs: ['rationalPolynomial'],
    check: ([coefficients], witness) => {
      const { squares } = record(witness, ['squares'], 'sum-of-squares witness');
      requireThat(verifySumOfSquares(coefficients, squares), 'squares do not reconstruct the exact polynomial');
      return { statement: { type: 'polynomialNonnegative', coefficients } };
    },
  }],
];
