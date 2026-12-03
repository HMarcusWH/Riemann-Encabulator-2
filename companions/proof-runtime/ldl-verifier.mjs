import {
  ONE, ZERO, add, equal, multiply, negate, positive, readMatrix, readVector, record, requireThat, zero,
} from './exact.mjs';

export function verifyLdl(matrix, witness, semidefinite = false) {
  const { lower, diagonal } = record(witness, ['lower', 'diagonal'], 'LDL factor');
  const size = matrix.length;
  const L = readMatrix(lower, size, size, 'lower factor');
  const D = readVector(diagonal, size, 'diagonal factor');
  for (let i = 0; i < size; i++) {
    requireThat(semidefinite ? !positive(negate(D[i])) : positive(D[i]),
      semidefinite ? 'semidefinite factor has a negative pivot' : 'restricted factor has a nonpositive pivot');
    requireThat(equal(L[i][i], ONE), 'restricted factor must have a unit diagonal');
    for (let j = i + 1; j < size; j++) {
      requireThat(zero(L[i][j]), 'restricted factor must be lower triangular');
    }
    for (let j = 0; j <= i; j++) {
      let sum = ZERO;
      for (let k = 0; k <= j; k++) sum = add(sum, multiply(D[k], multiply(L[i][k], L[j][k])));
      requireThat(equal(sum, matrix[i][j]), 'restricted factor does not reconstruct the Hessian');
    }
  }
}
