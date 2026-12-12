import {
  ONE, ZERO, dimension, divide, multiply, negate, positive, readMatrix, readVector,
  requireThat, subtract, writeWireRational, zero,
} from '../exact.mjs';
import { factorSquare, solveSquare } from './internal/solve-square.mjs';
import { verifyLinearProgram } from './certificates.mjs';

const nonnegative = entry => !positive(negate(entry));

function* bases(width, size, next = 0, prefix = []) {
  if (prefix.length === size) {
    yield prefix;
    return;
  }
  for (let i = next; i <= width - size + prefix.length; i++) {
    yield* bases(width, size, i + 1, [...prefix, i]);
  }
}

// Retain the original equation indices. Dual certificates are extended back
// to every input equality; the checker also tests every original primal row.
function extendIndependent(directions, vector) {
  let residual = vector;
  for (const { pivot, row } of directions) {
    const multiple = residual[pivot];
    if (!zero(multiple)) residual = residual.map((x, j) => subtract(x, multiply(multiple, row[j])));
  }
  const pivot = residual.findIndex(x => !zero(x));
  if (pivot < 0) return null;
  const scale = residual[pivot];
  return { pivot, row: residual.map(x => divide(x, scale)) };
}

function* independentBases(vectors, size, scan, next = 0, indices = [], directions = []) {
  if (indices.length === size) {
    yield indices;
    return;
  }
  for (let i = next; i <= vectors.length - size + indices.length; i++) {
    if (!scan()) return;
    const extension = extendIndependent(directions, vectors[i]);
    if (extension) yield* independentBases(vectors, size, scan, i + 1, [...indices, i], [...directions, extension]);
  }
}

/** Search exact basis, recession and phase-I dual candidates under one solve budget. */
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

  const directions = [];
  const independent = A.flatMap((row, i) => {
    const extension = extendIndependent(directions, row);
    if (!extension) return [];
    directions.push(extension);
    return [i];
  });
  const reduced = independent.map(i => A[i]);
  const reducedRhs = independent.map(i => b[i]);
  const vectors = Array.from({ length: width }, (_, index) => reduced.map(row => row[index]));
  let scans = remaining * width * Math.max(1, independent.length);
  for (const columns of independentBases(vectors, independent.length, () => scans-- > 0)) {
    if (remaining-- === 0) return budgetStop;
    const basis = reduced.map(row => columns.map(j => row[j]));
    const factor = factorSquare(basis);
    if (!factor) continue;
    const basic = factor.solve(reducedRhs);
    if (!basic.every(nonnegative)) continue;
    const point = Array(width).fill(ZERO);
    columns.forEach((j, i) => { point[j] = basic[i]; });

    if (remaining-- === 0) return budgetStop;
    const basicDual = factor.solveTranspose(columns.map(j => c[j]));
    const dual = Array(height).fill(ZERO);
    independent.forEach((row, i) => { dual[row] = basicDual[i]; });
    const optimal = { kind: 'optimal', primal: wireVector(point), dual: wireVector(dual) };
    if (verifyLinearProgram(problem, optimal)) return { status: 'verified', witness: optimal };

    for (let j = 0; j < width; j++) {
      if (columns.includes(j)) continue;
      if (remaining-- === 0) return budgetStop;
      const direction = factor.solve(vectors[j].map(negate));
      if (!direction.every(nonnegative)) continue;
      const ray = Array(width).fill(ZERO);
      ray[j] = ONE;
      columns.forEach((column, i) => { ray[column] = direction[i]; });
      const witness = { kind: 'unbounded', primal: wireVector(point), ray: wireVector(ray) };
      if (verifyLinearProgram(problem, witness)) return { status: 'verified', witness };
    }
  }
  if (scans < 0) return budgetStop;

  // Phase I minimizes sum(t) with S A x + t = S b, S_ii = sign(b_i)
  // (take +1 at zero), x,t >= 0. For a basic dual y, z = -S y
  // has z_i = -S_ii at basic artificial columns and A_j^T z = 0
  // at basic original columns. Check Farkas directly on the original rows.
  const equations = A.map((_, i) => A.map((__, k) => i === k ? ONE : ZERO));
  const rhs = b.map(value => nonnegative(value) ? negate(ONE) : ONE);
  for (let j = 0; j < width; j++) {
    equations.push(A.map(row => row[j]));
    rhs.push(ZERO);
  }
  for (const selected of bases(equations.length, height)) {
    if (remaining-- === 0) return budgetStop;
    const dual = solveSquare(selected.map(i => equations[i]), selected.map(i => rhs[i]));
    if (!dual) continue;
    const witness = { kind: 'infeasible', dual: wireVector(dual) };
    if (verifyLinearProgram(problem, witness)) return { status: 'verified', witness };
  }
  return { status: 'unproved', reason: 'no-certificate-found' };
}
