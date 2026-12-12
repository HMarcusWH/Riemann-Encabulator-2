import {
  ProofError, ZERO, dimension, divide, dot, multiply, negate, positive, readMatrix, readSymmetricMatrix,
  readVector, record, requireThat, subtract, writeMatrix, writeVector, writeWireRational, zero,
} from '../exact.mjs';
import { verifyLdl } from '../ldl-verifier.mjs';
import { verifyConvexQuadraticMinimum } from './certificates.mjs';

const MAX_KKT_ORDER = 24;
const MAX_SYSTEMS = 512;

function readProblem(problem) {
  const { hessian, linear, equalities, equalityBounds, inequalities, inequalityBounds } = record(problem,
    ['hessian', 'linear', 'equalities', 'equalityBounds', 'inequalities', 'inequalityBounds'], 'quadratic problem');
  const H = readSymmetricMatrix(hessian, 'Hessian');
  const variables = H.length;
  const equalityCount = dimension(equalities, 'equalities');
  const inequalityCount = dimension(inequalities, 'inequalities');
  return {
    H, variables,
    c: readVector(linear, variables, 'linear term'),
    A: readMatrix(equalities, equalityCount, variables, 'equality matrix'),
    b: readVector(equalityBounds, equalityCount, 'equality bounds'),
    G: readMatrix(inequalities, inequalityCount, variables, 'inequality matrix'),
    h: readVector(inequalityBounds, inequalityCount, 'inequality bounds'),
  };
}

function* subsets(length, count, start = 0, prefix = []) {
  if (prefix.length === count) {
    yield prefix;
    return;
  }
  for (let i = start; i <= length - count + prefix.length; i++) {
    yield* subsets(length, count, i + 1, [...prefix, i]);
  }
}

// Select one exact solution when the KKT system is consistent. Free
// coordinates are assigned zero, including any free multiplier coordinates.
function solveSystem(rows) {
  const order = rows.length;
  const pivots = [];
  for (let column = 0; column < order; column++) {
    const rank = pivots.length;
    const pivot = rows.findIndex((row, i) => i >= rank && !zero(row[column]));
    if (pivot < 0) continue;
    [rows[rank], rows[pivot]] = [rows[pivot], rows[rank]];
    const divisor = rows[rank][column];
    for (let j = column; j <= order; j++) rows[rank][j] = divide(rows[rank][j], divisor);
    for (let i = rank + 1; i < order; i++) {
      const multiple = rows[i][column];
      if (zero(multiple)) continue;
      for (let j = column; j <= order; j++) rows[i][j] = subtract(rows[i][j], multiply(multiple, rows[rank][j]));
    }
    pivots.push(column);
  }
  if (rows.slice(pivots.length).some(row => !zero(row[order]))) return null;

  const solution = Array(order).fill(ZERO);
  for (let i = pivots.length - 1; i >= 0; i--) {
    const column = pivots[i];
    let value = rows[i][order];
    for (let j = column + 1; j < order; j++) value = subtract(value, multiply(rows[i][j], solution[j]));
    solution[column] = value;
  }
  return solution;
}

function kktRows(problem, active) {
  const { H, c, A, b, G, h } = problem;
  const constraints = [...A, ...active.map(i => G[i])];
  const bounds = [...b, ...active.map(i => h[i])];
  const zeros = constraints.map(() => ZERO);
  return [
    ...H.map((row, i) => [...row, ...constraints.map(coefficients => coefficients[i]), negate(c[i])]),
    ...constraints.map((row, i) => [...row, ...zeros, bounds[i]]),
  ];
}

/** Propose and recheck a KKT witness for a bounded small convex quadratic. */
export function planConvexQuadraticMinimum(problem, suppliedFactor, options = {}) {
  requireThat(options !== null && typeof options === 'object' && !Array.isArray(options),
    'quadratic search options must be an object');
  const { systems } = record({ systems: 128, ...options }, ['systems'], 'quadratic search options');
  requireThat(Number.isSafeInteger(systems) && systems >= 0 && systems <= MAX_SYSTEMS, 'invalid quadratic solve budget');
  let systemsTried = 0;
  const limited = reason => ({ status: 'resource_limit', reason, systemsTried });
  try {
    const parsed = readProblem(problem);
    const { H, variables, A, G } = parsed;
    const baseOrder = variables + A.length;
    if (baseOrder > MAX_KKT_ORDER) return limited('system-order');

    const { lower, diagonal } = record(suppliedFactor, ['lower', 'diagonal'], 'Hessian factor');
    const factor = { lower: writeMatrix(readMatrix(lower, variables, variables, 'Hessian lower factor')),
      diagonal: writeVector(readVector(diagonal, variables, 'Hessian diagonal factor')) };
    verifyLdl(H, factor, true);

    const largestActive = Math.min(G.length, MAX_KKT_ORDER - baseOrder);
    function candidate(active, solution) {
      if (solution === null) return null;
      const inequalityMultipliers = G.map(() => '0');
      active.forEach((row, i) => { inequalityMultipliers[row] = writeWireRational(solution[baseOrder + i]); });
      const witness = {
        point: solution.slice(0, variables).map(value => writeWireRational(value)),
        equalityMultipliers: solution.slice(variables, baseOrder).map(value => writeWireRational(value)),
        inequalityMultipliers,
        factor,
      };
      return verifyConvexQuadraticMinimum(problem, witness)
        ? { status: 'verified', witness, systemsTried } : null;
    }

    if (systemsTried === systems) return limited('system-budget');
    systemsTried++;
    const equalitySolution = solveSystem(kktRows(parsed, []));
    const equalityCandidate = candidate([], equalitySolution);
    if (equalityCandidate) return equalityCandidate;

    const tried = new Set();
    const violated = (point, active) => G.flatMap((row, i) =>
      !active.includes(i) && positive(subtract(dot(row, point), parsed.h[i])) ? [i] : []);
    if (equalitySolution !== null && systemsTried < systems) {
      const point = equalitySolution.slice(0, variables);
      let active = violated(point, []).slice(0, largestActive);
      // Permit a short repair even at a tight cap, then reserve solves for exhaustive search.
      const trials = Math.min(G.length + 1, Math.max(2, Math.floor((systems - systemsTried) / 2)));
      for (let i = 0; i < trials && active.length && systemsTried < systems; i++) {
        const key = active.join(',');
        if (tried.has(key)) break;
        tried.add(key);
        systemsTried++;
        const solution = solveSystem(kktRows(parsed, active));
        const result = candidate(active, solution);
        if (result) return result;
        if (solution === null) break;
        const remove = active.findIndex((_, row) => positive(negate(solution[baseOrder + row])));
        if (remove >= 0) {
          active = active.filter((_, row) => row !== remove);
          continue;
        }
        const [add] = violated(solution.slice(0, variables), active);
        if (add === undefined || active.length === largestActive) break;
        active = [...active, add].sort((a, b) => a - b);
      }
    }

    for (let size = 1; size <= largestActive; size++) {
      for (const active of subsets(G.length, size)) {
        if (tried.has(active.join(','))) continue;
        if (systemsTried === systems) return limited('system-budget');
        systemsTried++;
        const result = candidate(active, solveSystem(kktRows(parsed, active)));
        if (result) return result;
      }
    }
    if (largestActive < G.length) return limited('system-order');
    return { status: 'unresolved', reason: 'no-candidate-verified', systemsTried };
  } catch (error) {
    if (error instanceof ProofError && error.code === 'RESOURCE_LIMIT') return limited('exact-resource-budget');
    throw error;
  }
}
