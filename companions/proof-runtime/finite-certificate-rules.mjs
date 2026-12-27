import {
  ONE, ProofError, dimension, dimensionCeiling, dot, matrixVector, multiply, negate, positive, quadratic, readMatrix,
  readRational, readVector, record, requireThat, writeMatrix, writeRational, writeVector, zero,
} from './exact.mjs';
import { verifySumOfSquares } from './domains/certificates.mjs';
import { verifyLdl } from './ldl-verifier.mjs';

export function readProofLinearSystem(input) {
  const { variables, matrix, rhs } = record(input, ['variables', 'matrix', 'rhs'], 'linear system');
  requireThat(Number.isSafeInteger(variables) && variables >= 0, 'invalid linear system variable count');
  if (variables > dimensionCeiling()) {
    throw Object.assign(new ProofError('RESOURCE_LIMIT', 'linear system variable count exceeds the dimension budget'),
      { limit: 'dimension' });
  }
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

export function checkSingularSchurWitness(matrix, witness) {
  const { predecessorLdl, kernel, scale } = record(witness, ['predecessorLdl', 'kernel', 'scale'], 'singular Schur witness');
  const n = matrix.length - 1;
  const A = matrix.slice(0, n).map(row => row.slice(0, n));
  verifyLdl(A, predecessorLdl, true);
  const z = readVector(kernel, n, 'Schur kernel vector');
  requireThat(matrixVector(A, z).every(zero), 'Schur vector is outside the predecessor kernel');
  requireThat(!zero(dot(matrix[n].slice(0, n), z)), 'Schur coupling vanishes on the kernel vector');
  const factor = readRational(scale, 'Schur scale');
  const direction = [...z.map(entry => multiply(factor, entry)), ONE];
  const energy = quadratic(matrix, direction);
  requireThat(positive(negate(energy)), 'Schur witness does not give strictly negative energy');
  return {
    type: 'notPositiveSemidefinite',
    matrix: writeMatrix(matrix),
    witness: writeVector(direction),
    quadraticValue: writeRational(energy),
  };
}

export const finiteCertificateRules = [
  ['singularSchurWitness', {
    inputs: ['rationalSymmetricMatrix'],
    check: ([source], witness) => ({ statement: checkSingularSchurWitness(source.matrix, witness) }),
  }],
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
