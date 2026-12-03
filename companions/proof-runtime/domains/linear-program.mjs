import {
  ONE, ZERO, dimension, divide, multiply, negate, positive, readMatrix, readVector,
  requireThat, subtract, writeWireRational, zero,
} from '../exact.mjs';
import { verifyLinearProgram } from './certificates.mjs';

const nonnegative = entry => !positive(negate(entry));

function solveSquare(matrix, rhs) {
  const size = rhs.length;
  const rows = matrix.map((row, i) => [...row, rhs[i]]);
  for (let col = 0; col < size; col++) {
    const pivot = rows.findIndex((row, i) => i >= col && !zero(row[col]));
    if (pivot === -1) return null;
    [rows[pivot], rows[col]] = [rows[col], rows[pivot]];
    const p = rows[col][col];
    for (let k = col; k <= size; k++) rows[col][k] = divide(rows[col][k], p);
    for (let i = 0; i < size; i++) {
      if (i === col || zero(rows[i][col])) continue;
      const scale = rows[i][col];
      for (let k = col; k <= size; k++) rows[i][k] = subtract(rows[i][k], multiply(scale, rows[col][k]));
    }
  }
  return rows.map(row => row[size]);
}

function* bases(width, size, next = 0, prefix = []) {
  if (prefix.length === size) {
    yield prefix;
    return;
  }
  for (let i = next; i <= width - size + prefix.length; i++) {
    yield* bases(width, size, i + 1, [...prefix, i]);
  }
}

/** Search basic points and single entering-column rays under a fixed exact solve budget. */
export function planLinearProgram(problem, options = {}) {
  const width = dimension(problem.objective, 'objective', 1);
  const height = dimension(problem.constraints, 'constraints');
  const A = readMatrix(problem.constraints, height, width, 'A');
  const b = readVector(problem.rhs, height, 'b');
  const c = readVector(problem.objective, width, 'c');
  let remaining = options.systems ?? 256;
  requireThat(Number.isSafeInteger(remaining) && remaining >= 1 && remaining <= 4096, 'invalid LP solve budget');
  const budgetStop = { status: 'unproved', reason: 'solve-budget' };
  const wireVector = vector => vector.map(value => writeWireRational(value));

  for (const columns of bases(width, height)) {
    if (remaining-- === 0) return budgetStop;
    const basis = A.map(row => columns.map(j => row[j]));
    const basic = solveSquare(basis, b);
    if (!basic?.every(nonnegative)) continue;
    const point = Array(width).fill(ZERO);
    columns.forEach((j, i) => { point[j] = basic[i]; });

    if (remaining-- === 0) return budgetStop;
    const transpose = columns.map((_, j) => basis.map(row => row[j]));
    const dual = solveSquare(transpose, columns.map(j => c[j]));
    const optimal = { kind: 'optimal', primal: wireVector(point), dual: wireVector(dual) };
    if (verifyLinearProgram(problem, optimal)) return { status: 'verified', witness: optimal };

    for (let j = 0; j < width; j++) {
      if (columns.includes(j)) continue;
      if (remaining-- === 0) return budgetStop;
      const direction = solveSquare(basis, A.map(row => negate(row[j])));
      if (!direction.every(nonnegative)) continue;
      const ray = Array(width).fill(ZERO);
      ray[j] = ONE;
      columns.forEach((column, i) => { ray[column] = direction[i]; });
      const witness = { kind: 'unbounded', primal: wireVector(point), ray: wireVector(ray) };
      if (verifyLinearProgram(problem, witness)) return { status: 'verified', witness };
    }
  }
  return { status: 'unproved', reason: 'no-certificate-found' };
}
