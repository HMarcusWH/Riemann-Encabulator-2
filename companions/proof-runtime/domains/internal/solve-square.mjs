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

/** Prepare P A = L U for solves against A and its transpose. */
export function factorSquare(matrix) {
  const rows = matrix.map(row => row.slice());
  const order = rows.map((_, i) => i);
  for (let j = 0; j < rows.length; j++) {
    const pivot = rows.findIndex((row, i) => i >= j && !zero(row[j]));
    if (pivot < 0) return null;
    [rows[pivot], rows[j]] = [rows[j], rows[pivot]];
    [order[pivot], order[j]] = [order[j], order[pivot]];
    for (let i = j + 1; i < rows.length; i++) {
      if (zero(rows[i][j])) continue;
      const multiple = divide(rows[i][j], rows[j][j]);
      rows[i][j] = multiple;
      for (let k = j + 1; k < rows.length; k++) {
        rows[i][k] = subtract(rows[i][k], multiply(multiple, rows[j][k]));
      }
    }
  }
  return {
    solve(rhs) {
      const result = order.map(i => rhs[i]);
      for (let i = 0; i < rows.length; i++) {
        for (let j = 0; j < i; j++) {
          if (!zero(rows[i][j])) result[i] = subtract(result[i], multiply(rows[i][j], result[j]));
        }
      }
      for (let i = rows.length - 1; i >= 0; i--) {
        for (let j = i + 1; j < rows.length; j++) {
          if (!zero(rows[i][j])) result[i] = subtract(result[i], multiply(rows[i][j], result[j]));
        }
        result[i] = divide(result[i], rows[i][i]);
      }
      return result;
    },
    solveTranspose(rhs) {
      const values = rhs.slice();
      for (let i = 0; i < rows.length; i++) {
        for (let j = 0; j < i; j++) {
          if (!zero(rows[j][i])) values[i] = subtract(values[i], multiply(rows[j][i], values[j]));
        }
        values[i] = divide(values[i], rows[i][i]);
      }
      for (let i = rows.length - 1; i >= 0; i--) {
        for (let j = i + 1; j < rows.length; j++) {
          if (!zero(rows[j][i])) values[i] = subtract(values[i], multiply(rows[j][i], values[j]));
        }
      }
      const result = Array(rows.length);
      order.forEach((original, i) => { result[original] = values[i]; });
      return result;
    },
  };
}
