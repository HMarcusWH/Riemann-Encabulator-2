// Sparse v1 is a separate wire and receipt, deliberately outside proof-v1 dispatch.
import { createHash } from 'node:crypto';
import { decodeProof, encodeProof } from './verify.mjs';
import {
  MAX_LINEAR_DIMENSION, ZERO, add, array, dot, equal, multiply, readRational, readVector, record,
  requireThat, sameVector, subtract, zero,
} from './exact.mjs';

const types = ['linearProgramInfeasible', 'linearProgramOptimal', 'linearProgramUnbounded', 'linearSystemInconsistent'];
const [infeasible, optimal, unbounded, system] = types;
const digest = value => createHash('sha256').update(value).digest('hex');
const nonnegative = q => q[0] >= 0n;
const dimension = n => Number.isInteger(n) && n >= 0 && n <= MAX_LINEAR_DIMENSION;

export const sparsePolicy = () => encodeProof({ format: 'encabulator/sparse-linear-policy-v1', allowedTypes: types });

function parse(source) {
  const tree = decodeProof(source);
  let count = 0;
  function visit(value) {
    requireThat(++count <= 131072, 'too many nodes', 'RESOURCE_LIMIT');
    if (value !== null && typeof value === 'object') Object.values(value).forEach(visit);
  }
  visit(tree);
  return tree;
}

/** All three inputs must be canonical UTF-8 JSON strings, including the final LF. */
export function verifySparse(proof, goal, policy) {
  const { allowedTypes, format } = record(parse(policy), ['allowedTypes', 'format'], 'policy');
  requireThat(format === 'encabulator/sparse-linear-policy-v1' && Array.isArray(allowedTypes)
    && allowedTypes.every((k, i) => types.includes(k) && (!i || k > allowedTypes[i - 1])), 'bad policy');
  const expected = record(parse(goal), ['format', 'statement'], 'goal');
  const doc = record(parse(proof), ['format', 'statement', 'witness'], 'proof');
  requireThat(expected.format === 'encabulator/sparse-linear-goal-v1'
    && doc.format === 'encabulator/sparse-linear-proof-v1', 'wrong sparse format');
  const { statement: s, witness: w } = doc;
  const kind = s?.type;
  requireThat(allowedTypes.includes(kind), 'unauthorized claim');
  let work = 0;
  function charge(count) {
    work += count;
    requireThat(work <= 1000000, 'work limit', 'RESOURCE_LIMIT');
  }
  function vector(v, n) {
    charge(n);
    return readVector(v, n, 'sparse vector');
  }
  const lp = kind !== system;
  const keys = lp ? ['type', 'problem'] : ['type', 'system'];
  if (kind === optimal) keys.push('point', 'value');
  record(s, keys, 'statement');
  const problem = lp
    ? record(s.problem, ['objective', 'constraints', 'rhs'], 'LP')
    : record(s.system, ['variables', 'matrix', 'rhs'], 'system');
  const { rows: m, columns: n, entries } = record(lp ? problem.constraints : problem.matrix,
    ['rows', 'columns', 'entries'], 'sparse matrix');
  requireThat(dimension(m) && dimension(n) && (lp ? n > 0 : n === problem.variables), 'invalid dimensions');
  requireThat(Array.isArray(entries) && entries.length <= 10000, 'entry limit', 'RESOURCE_LIMIT');
  const rhs = vector(problem.rhs, m);
  const cost = lp ? vector(problem.objective, n) : undefined;
  let left, point, ray;
  if (kind === system) {
    record(w, ['left'], 'contradiction');
    left = vector(w.left, m);
  } else if (kind === infeasible) {
    record(w, ['kind', 'dual'], 'Farkas');
    requireThat(w.kind === 'infeasible', 'wrong witness');
    left = vector(w.dual, m);
  } else {
    record(w, ['kind', 'primal', kind === optimal ? 'dual' : 'ray'], 'LP witness');
    point = vector(w.primal, n);
    requireThat(point.every(nonnegative), 'negative point');
    if (kind === optimal) {
      requireThat(w.kind === 'optimal' && encodeProof(w.primal) === encodeProof(s.point), 'wrong point');
      left = vector(w.dual, m);
      charge(1 + 2 * n);
      requireThat(equal(dot(point, cost), readRational(s.value, 'value')), 'wrong value');
    } else {
      ray = vector(w.ray, n);
      charge(2 * n);
      requireThat(w.kind === 'unbounded' && ray.every(nonnegative) && dot(ray, cost)[0] < 0n, 'bad ray');
    }
  }
  charge(m + n);
  const transpose = Array(n).fill(ZERO), applied = Array(m).fill(ZERO), direction = Array(m).fill(ZERO);
  let last = -1;
  for (const entry of entries) {
    const [i, j, q] = array(entry, 3, 'triplet');
    charge(2);
    requireThat(dimension(i) && i < m && dimension(j) && j < n && i * n + j > last, 'invalid coordinate');
    last = i * n + j;
    const value = readRational(q, 'entry');
    requireThat(!zero(value), 'explicit zero');
    if (left) { charge(2); transpose[j] = add(transpose[j], multiply(value, left[i])); }
    if (point) { charge(2); applied[i] = add(applied[i], multiply(value, point[j])); }
    if (ray) { charge(2); direction[i] = add(direction[i], multiply(value, ray[j])); }
  }
  if (point) requireThat(sameVector(applied, rhs), 'infeasible point');
  if (kind === system || kind === infeasible) {
    charge(2 * m);
    const pairing = dot(left, rhs);
    requireThat(kind === system ? transpose.every(zero) && !zero(pairing)
      : transpose.every(nonnegative) && pairing[0] < 0n, 'bad multiplier');
  } else if (kind === unbounded) {
    requireThat(direction.every(zero), 'direction outside kernel');
  } else {
    charge(n);
    transpose.forEach((v, i) => {
      const slack = subtract(cost[i], v);
      requireThat(nonnegative(slack) && (zero(slack) || zero(point[i])), 'invalid dual or complementarity');
    });
  }
  requireThat(encodeProof(s) === encodeProof(expected.statement), 'independent goal mismatch');
  return {
    format: 'encabulator/sparse-linear-receipt-v1', status: 'established', work,
    proofSha256: digest(proof), goalSha256: digest(goal), policySha256: digest(policy),
    problemSha256: digest(encodeProof(problem)),
  };
}
