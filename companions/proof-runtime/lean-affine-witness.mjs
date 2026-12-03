import {
  ONE, ZERO, divide, dot, multiply, readMatrix, requireThat, subtract, writeMatrix, zero,
} from './exact.mjs';

const identityEntry = (i, j) => i === j ? ONE : ZERO;
const transpose = (matrix, width) => Array.from({ length: width }, (_, j) => matrix.map(row => row[j]));

function inverse(matrix) {
  const size = matrix.length;
  const rows = matrix.map((row, i) => [...row, ...Array.from({ length: size }, (_, j) => identityEntry(i, j))]);
  for (let j = 0; j < size; j++) {
    const pivot = rows.findIndex((row, i) => i >= j && !zero(row[j]));
    requireThat(pivot !== -1, 'affine Lean witness needs an invertible matrix');
    [rows[pivot], rows[j]] = [rows[j], rows[pivot]];
    const leading = rows[j][j];
    for (let k = j; k < 2 * size; k++) rows[j][k] = divide(rows[j][k], leading);
    for (let i = 0; i < size; i++) {
      if (i === j || zero(rows[i][j])) continue;
      const scale = rows[i][j];
      for (let k = j; k < 2 * size; k++) rows[i][k] = subtract(rows[i][k], multiply(scale, rows[j][k]));
    }
  }
  return rows.map(row => row.slice(size));
}

function placeColumns(matrix, indices, width) {
  const position = new Map(indices.map((index, i) => [index, i]));
  return matrix.map(row => Array.from({ length: width }, (_, j) => row[position.get(j)] ?? ZERO));
}

// Exact candidate left inverse; the generated Lean consumer checks its product.
export function ldlTransposeInverse(lower) {
  const size = lower.length;
  const L = readMatrix(lower, size, size, 'lower factor');
  return writeMatrix(inverse(transpose(L, size)));
}

/** Construct candidate exact identities for Lean to check independently. */
export function affineLeanWitness(problem, basis, ldl) {
  const n = problem.hessian.length;
  const m = problem.constraints.length;
  const r = basis.columns.length;
  const A = readMatrix(problem.constraints, m, n, 'constraint matrix');
  const Z = transpose(readMatrix(basis.columns, r, n, 'kernel columns'), n);
  const C = placeColumns(inverse(basis.basisRows.map(row => Z[row])), basis.basisRows, n);

  // On the kernel, ZC is the identity. Represent the remaining map through
  // the admitted nonsingular constraint minor so Lean can check ZC + RA = I.
  const selected = basis.constraintColumns;
  const inverseMinor = inverse(basis.constraintRows.map(row => selected.map(column => A[row][column])));
  const residual = Z.map((row, i) => selected.map(j =>
    subtract(identityEntry(i, j), dot(row, C.map(coordinates => coordinates[j])))));
  const minorColumns = transpose(inverseMinor, selected.length);
  const R = placeColumns(residual.map(row => minorColumns.map(column => dot(row, column))), basis.constraintRows, m);
  return { coordinates: writeMatrix(C), residual: writeMatrix(R), lowerInverse: ldlTransposeInverse(ldl.lower) };
}
