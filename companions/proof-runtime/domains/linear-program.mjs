import {
  ONE, ZERO, ProofError, dimension, divide, dot, equal, multiply, negate, positive, readMatrix, readVector,
  requireThat, subtract, writeRational, writeWireRational, zero,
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

// A_j = scale_j * v with scale_j positive. Preserve the sign of v and
// minimize c_j / scale_j, keeping the earliest index on exact ties. Keys are
// canonical reduced rationals, which may exceed the *wire* limit internally.
function representativeColumns(A, c) {
  const classes = new Map();
  for (let j = 0; j < c.length; j++) {
    const column = A.map(row => row[j]);
    const first = column.find(value => !zero(value));
    if (!first) {
      // Zero columns can carry independent improving directions.
      classes.set(j, { index: j });
      continue;
    }
    const scale = positive(first) ? first : negate(first);
    const key = column.map(value => writeRational(divide(value, scale))).join(',');
    const cost = divide(c[j], scale);
    const old = classes.get(key);
    if (!old || positive(subtract(old.cost, cost))) classes.set(key, { index: j, cost });
  }
  // Keep the original basis order among the surviving columns. In a tied
  // optimum the expected goal can specify a particular optimal point.
  return Array.from(classes.values(), entry => entry.index).sort((a, b) => a - b);
}

/** Search exact basis, recession and phase-I dual candidates under one solve budget. */
export function planLinearProgram(problem, options = {}) {
  const width = dimension(problem.objective, 'objective', 1);
  const height = dimension(problem.constraints, 'constraints');
  const A = readMatrix(problem.constraints, height, width, 'A');
  const b = readVector(problem.rhs, height, 'b');
  const c = readVector(problem.objective, width, 'c');
  const systems = options.systems ?? 256;
  const { reduceColumns = true } = options;
  requireThat(Number.isSafeInteger(systems) && systems >= 1 && systems <= 4096, 'invalid LP solve budget');
  requireThat(typeof reduceColumns === 'boolean', 'invalid LP column reduction option');
  const budget = { remaining: systems, scans: null };
  if (reduceColumns && width > 1) {
    const retained = representativeColumns(A, c);
    if (retained.length < width) {
      const project = row => retained.map(j => row[j]);
      try {
        const result = search(problem, A.map(project), b, project(c), retained, budget);
        if (result.status === 'verified' || result.reason === 'solve-budget') return result;
      } catch (error) {
        // A rescaled basis can exceed a wire or arithmetic limit even when
        // a different full-width basis gives a small admissible witness.
        if (!(error instanceof ProofError) || error.code !== 'RESOURCE_LIMIT' || budget.remaining <= 0) throw error;
      }
    }
  }
  return search(problem, A, b, c, null, budget);
}

// With one extra column, a zero column or an opposite pair gives a
// recession direction by inspection. Only a strictly improving ray helps.
// Shift a signed basic solution along it to recover a feasible point.
function simpleRay(vectors, columns, point, cost, lift) {
  const j = vectors.findIndex((_, k) => !columns.includes(k));
  const ray = Array(vectors.length).fill(ZERO);
  ray[j] = ONE;
  const row = vectors[j].findIndex(x => !zero(x));
  if (row >= 0) {
    for (const k of columns) {
      if (zero(vectors[k][row])) continue;
      const scale = divide(negate(vectors[j][row]), vectors[k][row]);
      if (!positive(scale) || !vectors[k].every((v, i) => equal(multiply(v, scale), negate(vectors[j][i])))) continue;
      ray[k] = scale;
      break;
    }
    if (!columns.some(k => positive(ray[k]))) return null;
  }
  if (nonnegative(dot(cost, ray))) return null;
  const primal = point.slice();
  const negative = point.findIndex(x => !nonnegative(x));
  if (negative >= 0) {
    if (zero(ray[negative])) return null;
    primal[j] = divide(negate(point[negative]), ray[negative]);
    primal[negative] = ZERO;
  }
  return { kind: 'unbounded', primal: lift(primal), ray: lift(ray) };
}

function search(problem, A, b, c, retained, budget) {
  const height = A.length, width = c.length;
  const budgetStop = { status: 'unproved', reason: 'solve-budget' };
  const wireVector = vector => vector.map(value => writeWireRational(value));
  function lift(vector) {
    if (!retained) return wireVector(vector);
    const full = Array(problem.objective.length).fill('0');
    retained.forEach((j, i) => { full[j] = writeWireRational(vector[i]); });
    return full;
  }

  const directions = [];
  const independent = A.flatMap((row, i) => {
    const extension = extendIndependent(directions, row);
    if (!extension) return [];
    directions.push(extension);
    return [i];
  });
  const reduced = independent.map(i => A[i]);
  const reducedRhs = independent.map(i => b[i]);
  let skipIdentity = false;
  let checkOmittedRows = independent.length < height;
  const vectors = Array.from({ length: width }, (_, index) => reduced.map(row => row[index]));
  budget.scans ??= budget.remaining * problem.objective.length * Math.max(1, independent.length);
  for (const columns of independentBases(vectors, independent.length, () => budget.scans-- > 0)) {
    if (budget.remaining-- === 0) return budgetStop;
    const basis = reduced.map(row => columns.map(j => row[j]));
    const factor = factorSquare(basis);
    if (!factor) continue;
    const basic = factor.solve(reducedRhs);
    const feasible = basic.every(nonnegative);
    if (!feasible && !checkOmittedRows && !retained) continue;
    const point = Array(width).fill(ZERO);
    columns.forEach((j, i) => { point[j] = basic[i]; });

    // Even a signed solution fixes the residual on every omitted row.
    // Charge a transpose solve only for a conflict or a cost dual.
    if (checkOmittedRows) {
      checkOmittedRows = false;
      const conflict = A.findIndex((row, i) => !independent.includes(i) && !equal(dot(row, point), b[i]));
      if (conflict >= 0) {
        if (budget.remaining-- === 0) return budgetStop;
        try {
          const weights = factor.solveTranspose(columns.map(j => A[conflict][j]));
          const dual = Array(height).fill(ZERO);
          independent.forEach((row, i) => { dual[row] = weights[i]; });
          dual[conflict] = negate(ONE);
          const witness = { kind: 'infeasible', dual: wireVector(positive(dot(b, dual)) ? dual.map(negate) : dual) };
          if (verifyLinearProgram(problem, witness)) return { status: 'verified', witness };
        } catch (error) {
          if (!(error instanceof ProofError) || error.code !== 'RESOURCE_LIMIT' || budget.remaining <= 0) throw error;
        }
        // A multiplier can exceed the wire limit. Search phase I with
        // the remaining budget instead of testing more infeasible bases.
        break;
      }
    }
    if (retained && !feasible && width === columns.length) {
      // The reduced point is unique. A negative coordinate i gives
      // A^T y = e_i on the retained columns and b^T y = x_i < 0.
      if (budget.remaining-- === 0) return budgetStop;
      // Phase I first tests the signed identity. Try its known solution
      // before constructing a potentially much larger coordinate dual.
      const signed = { kind: 'infeasible', dual: b.map(x => nonnegative(x) ? '-1' : '1') };
      if (verifyLinearProgram(problem, signed)) return { status: 'verified', witness: signed };
      try {
        const bad = basic.findIndex(x => !nonnegative(x));
        const weights = factor.solveTranspose(columns.map((_, i) => i === bad ? ONE : ZERO));
        const dual = Array(height).fill(ZERO);
        independent.forEach((row, i) => { dual[row] = weights[i]; });
        const witness = { kind: 'infeasible', dual: wireVector(dual) };
        if (verifyLinearProgram(problem, witness)) return { status: 'verified', witness };
      } catch (error) {
        if (!(error instanceof ProofError) || error.code !== 'RESOURCE_LIMIT') throw error;
      }
      // Charge the transpose in place of the already tested identity.
      skipIdentity = true;
    }
    if (retained && width === columns.length + 1 && budget.remaining > 0) {
      // Reserve a second slot for the candidate, even without a square solve.
      // All input columns and omitted rows still pass the original verifier.
      try {
        const witness = simpleRay(vectors, columns, point, c, lift);
        if (witness && verifyLinearProgram(problem, witness)) {
          budget.remaining--;
          return { status: 'verified', witness };
        }
      } catch (error) {
        if (!(error instanceof ProofError) || error.code !== 'RESOURCE_LIMIT') throw error;
      }
    }
    if (!feasible) continue;
    if (budget.remaining-- === 0) return budgetStop;
    const basicDual = factor.solveTranspose(columns.map(j => c[j]));
    const dual = Array(height).fill(ZERO);
    independent.forEach((row, i) => { dual[row] = basicDual[i]; });
    const optimal = { kind: 'optimal', primal: lift(point), dual: wireVector(dual) };
    if (verifyLinearProgram(problem, optimal)) return { status: 'verified', witness: optimal };

    for (let j = 0; j < width; j++) {
      if (columns.includes(j)) continue;
      if (budget.remaining-- === 0) return budgetStop;
      const direction = factor.solve(vectors[j].map(negate));
      if (!direction.every(nonnegative)) continue;
      const ray = Array(width).fill(ZERO);
      ray[j] = ONE;
      columns.forEach((column, i) => { ray[column] = direction[i]; });
      const witness = { kind: 'unbounded', primal: optimal.primal, ray: lift(ray) };
      if (verifyLinearProgram(problem, witness)) return { status: 'verified', witness };
    }
  }
  if (budget.scans < 0) return budgetStop;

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
    if (skipIdentity) {
      skipIdentity = false;
      continue;
    }
    if (budget.remaining-- === 0) return budgetStop;
    const dual = solveSquare(selected.map(i => equations[i]), selected.map(i => rhs[i]));
    if (!dual) continue;
    const witness = { kind: 'infeasible', dual: wireVector(dual) };
    if (verifyLinearProgram(problem, witness)) return { status: 'verified', witness };
  }
  return { status: 'unproved', reason: 'no-certificate-found' };
}
