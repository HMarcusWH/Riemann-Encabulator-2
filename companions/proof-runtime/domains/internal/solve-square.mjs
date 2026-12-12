import { divide, multiply, subtract, zero } from '../../exact.mjs';

// Rows and right-hand side have already been checked and shaped by each caller.
export function solveSquare(matrix, rhs) {
  return solveSquareMany(matrix, [rhs])?.[0] ?? null;
}

export function solveSquareMany(matrix, rightSides) {
  const size = matrix.length;
  const width = size + rightSides.length;
  const rows = matrix.map((row, i) => [...row, ...rightSides.map(rhs => rhs[i])]);
  for (let col = 0; col < size; col++) {
    const pivot = rows.findIndex((row, i) => i >= col && !zero(row[col]));
    if (pivot === -1) return null;
    [rows[pivot], rows[col]] = [rows[col], rows[pivot]];
    const p = rows[col][col];
    for (let k = col; k < width; k++) rows[col][k] = divide(rows[col][k], p);
    for (let i = 0; i < size; i++) {
      if (i === col || zero(rows[i][col])) continue;
      const scale = rows[i][col];
      for (let k = col; k < width; k++) rows[i][k] = subtract(rows[i][k], multiply(scale, rows[col][k]));
    }
  }
  return rightSides.map((_, j) => rows.map(row => row[size + j]));
}
