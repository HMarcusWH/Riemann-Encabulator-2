import {
  ONE, ZERO, array, dimension, divide, dot, equal, negate, positive, readMatrix, readVector,
  record, requireThat, subtract, writeWireRational, zero,
} from '../exact.mjs';
import { planLinearProgram } from './linear-program.mjs';

const nonnegative = v => !positive(negate(v));
const le = (u, v) => nonnegative(subtract(v, u));

function parse(problem) {
  record(problem, ['objective', 'constraints', 'rhs', 'free'], 'inequality LP');
  const n = dimension(problem.objective, 'objective', 1);
  const m = dimension(problem.constraints, 'constraints');
  const free = array(problem.free, n, 'free variable flags');
  requireThat(free.every(v => typeof v === 'boolean'), 'invalid free variable flag');
  return {
    n, m, free, A: readMatrix(problem.constraints, m, n, 'A'),
    b: readVector(problem.rhs, m, 'b'), c: readVector(problem.objective, n, 'c'),
  };
}

// A support claim is a sorted list of [original row index, nonzero weight] pairs.
function unpack(support, m) {
  const size = dimension(support, 'dual support');
  requireThat(size <= m, 'dual support larger than the original system');
  const y = Array(m).fill('0');
  let last = -1;
  for (const entry of support) {
    const [row, value] = array(entry, 2, 'sparse dual entry');
    requireThat(Number.isSafeInteger(row) && row > last && row < m && !Object.is(row, -0)
      && value !== '0', 'invalid sparse dual support');
    y[row] = value;
    last = row;
  }
  return readVector(y, m, 'dual');
}

/** Independent certificate for max c.x subject to Ax <= b. A variable is nonnegative unless free. */
export function verifyInequalityLift(problem, witness) {
  const { n, m, free, A, b, c } = parse(problem);
  const feasible = (x, bound) => x.every((v, j) => free[j] || nonnegative(v)) &&
    A.every((row, i) => le(dot(row, x), bound[i]));
  const kind = witness?.kind;
  if (kind === 'unbounded') {
    record(witness, ['kind', 'primal', 'ray'], 'improving ray');
    const ray = readVector(witness.ray, n, 'ray');
    return feasible(readVector(witness.primal, n, 'anchor'), b) &&
      feasible(ray, Array(m).fill(ZERO)) && equal(dot(c, ray), ONE);
  }
  requireThat(kind === 'optimal' || kind === 'infeasible', 'invalid disposition');
  record(witness, kind === 'optimal' ? ['kind', 'primal', 'dual'] : ['kind', 'dual'], 'dual certificate');
  const y = unpack(witness.dual, m);
  if (!y.every(nonnegative)) return false;
  for (let j = 0; j < n; j++) {
    const v = dot(A.map(row => row[j]), y);
    const residual = subtract(v, kind === 'optimal' ? c[j] : ZERO);
    if (!(free[j] ? zero(residual) : nonnegative(residual))) return false;
  }
  if (kind === 'infeasible') return positive(negate(dot(y, b)));
  const x = readVector(witness.primal, n, 'primal');
  return feasible(x, b) && equal(dot(c, x), dot(b, y));
}

/** Split unrestricted variables, append slacks and use the exact standard-form planner. */
export function planInequalityLift(problem, options = {}) {
  const { n, m, free, A, c } = parse(problem);
  const split = free.flatMap((v, i) => v ? [i] : []);
  if (n + m + split.length > 24) return { status: 'unproved', reason: 'expanded-dimension' };
  const columns = row => row.concat(split.map(j => negate(row[j])));
  const standard = {
    objective: columns(c).map(negate).map(writeWireRational).concat(Array(m).fill('0')),
    constraints: A.map((row, i) => columns(row).map(writeWireRational)
      .concat(A.map((_, j) => String(+(i === j))))),
    rhs: problem.rhs.slice(),
  };
  const result = planLinearProgram(standard, options);
  if (result.status !== 'verified') return result;
  const reduced = result.witness;
  function recover(values) {
    const v = readVector(values, standard.objective.length, 'standard-form vector');
    for (const [k, j] of split.entries()) v[j] = subtract(v[j], v[n + k]);
    return v.slice(0, n);
  }
  const witness = { kind: reduced.kind };
  if (reduced.kind !== 'infeasible') witness.primal = recover(reduced.primal).map(writeWireRational);
  if (reduced.kind === 'unbounded') {
    const ray = recover(reduced.ray), gain = dot(c, ray);
    requireThat(positive(gain), 'non-improving ray');
    witness.ray = ray.map(v => writeWireRational(divide(v, gain)));
  } else {
    witness.dual = readVector(reduced.dual, m, 'dual').flatMap((v, i) =>
      zero(v) ? [] : [[i, writeWireRational(reduced.kind === 'optimal' ? negate(v) : v)]]);
  }
  requireThat(verifyInequalityLift(problem, witness), 'failed lift to original rows');
  return { status: 'verified', witness, split, slacksStart: n + split.length };
}
