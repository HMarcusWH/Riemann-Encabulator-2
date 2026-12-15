import {
  ZERO, ProofError, add, array, dimension, divide, dot, equal, explicitGram, half,
  matrixVector, multiply, negate, positive, problem, quadratic, readMatrix, readRational, readSymmetricMatrix, readVector,
  record, requireThat, restriction, sameMatrix, sameVector, signedGram, subtract, vectorAdd,
  writeMatrix, writeProblem, writeRational, writeVector, zero,
} from './exact.mjs';
import { filterRules } from './positive-real-rules.mjs';
import { finiteCertificateRules } from './finite-certificate-rules.mjs';
import { verifyLdl } from './ldl-verifier.mjs';
import { linearProgramRules } from './linear-program-rules.mjs';
import { spectralCoreRules } from './spectral-core.mjs';
import { stoppingTreeRules } from './stopping-tree-rules.mjs';

export { ProofError };
export const FORMAT = 'riemann-encabulator/proof-v1';
export const MAX_WIRE_BYTES = 1_048_576;
const MAX_STEPS = 64;
const ID = /^[A-Za-z][A-Za-z0-9_-]{0,47}$/;

function sortedJson(value, depth = 0) {
  requireThat(depth <= 12, 'proof nesting exceeds the resource budget', 'RESOURCE_LIMIT');
  if (Array.isArray(value)) return value.map(entry => sortedJson(entry, depth + 1));
  if (value !== null && typeof value === 'object') {
    return Object.fromEntries(Object.keys(value).sort().map(key => [key, sortedJson(value[key], depth + 1)]));
  }
  requireThat(value === null || typeof value === 'string' || Number.isSafeInteger(value), 'unsupported JSON value');
  return value;
}

function encode(value) {
  return JSON.stringify(sortedJson(value), null, 2);
}

export function encodeProof(proof) {
  const source = `${encode(proof)}\n`;
  requireThat(Buffer.byteLength(source, 'utf8') <= MAX_WIRE_BYTES, 'proof exceeds the wire size budget', 'RESOURCE_LIMIT');
  return source;
}

export function decodeProof(source) {
  requireThat(typeof source === 'string', 'the wire proof must be UTF-8 text');
  requireThat(Buffer.byteLength(source, 'utf8') <= MAX_WIRE_BYTES, 'proof exceeds the wire size budget', 'RESOURCE_LIMIT');
  let parsed;
  try {
    parsed = JSON.parse(source);
  } catch {
    throw new ProofError('INVALID_PROOF', 'proof is not valid JSON');
  }
  requireThat(encodeProof(parsed) === source, 'wire proof must use canonical JSON');
  return parsed;
}

function selectIndices(raw, length, limit, label) {
  const indices = array(raw, length, label);
  requireThat(indices.every(index => Number.isSafeInteger(index) && index >= 0 && index < limit), `${label} are out of range`);
  requireThat(new Set(indices).size === length, `${label} contain duplicates`);
  return indices;
}

function nonsingularMinor(matrix, rows, columns) {
  const minor = rows.map(row => columns.map(column => matrix[row][column]));
  for (let column = 0; column < rows.length; column++) {
    const pivot = minor.findIndex((row, i) => i >= column && !zero(row[column]));
    if (pivot < 0) return false;
    [minor[column], minor[pivot]] = [minor[pivot], minor[column]];
    for (let i = column + 1; i < rows.length; i++) {
      if (zero(minor[i][column])) continue;
      const scale = divide(minor[i][column], minor[column][column]);
      for (let j = column + 1; j < columns.length; j++) {
        minor[i][j] = subtract(minor[i][j], multiply(scale, minor[column][j]));
      }
    }
  }
  return true;
}

function verifyShiftedFactor(matrix, witness) {
  const { shift, factor } = record(witness, ['shift', 'factor'], 'shifted factor');
  const size = matrix.length;
  const tau = readRational(shift, 'positive shift');
  requireThat(positive(tau), 'shifted factor needs a strictly positive shift');
  array(factor, size, 'shifted factor');
  const columns = dimension(factor[0], 'shifted factor columns');
  const R = readMatrix(factor, size, columns, 'shifted factor');
  // Only reuse the dots. Keep every residual and addition in row-major order
  // because the exact arithmetic limit applies before reduction.
  const pairs = size >= 8 && columns >= 4 ? R.map(() => []) : null;
  let frobeniusSquared = ZERO;
  for (let i = 0; i < size; i++) {
    for (let j = 0; j < size; j++) {
      const gram = pairs && i > j ? pairs[i][j] : dot(R[i], R[j]);
      if (pairs && i < j) pairs[j].push(gram);
      const shiftAndGram = add(i === j ? tau : ZERO, gram);
      const residual = subtract(matrix[i][j], shiftAndGram);
      frobeniusSquared = add(frobeniusSquared, multiply(residual, residual));
    }
  }
  requireThat(positive(subtract(multiply(tau, tau), frobeniusSquared)), 'shifted-factor residual is outside the strict bound');
}

const rules = new Map([
  ...finiteCertificateRules,
  ...linearProgramRules,
  ...spectralCoreRules,
  ...stoppingTreeRules,
  ['quadraticProblem', { inputs: [], check: (_, value) => ({ data: problem(value) }) }],
  ['rationalVector', { inputs: [], check: (_, value) => ({ vector: readVector(value, dimension(value, 'vector', 1), 'vector') }) }],
  ['rationalScalar', { inputs: [], check: (_, value) => ({ scalar: readRational(value, 'scalar') }) }],
  ['rationalSymmetricMatrix', { inputs: [], check: (_, value) => ({ matrix: readSymmetricMatrix(value, 'matrix') }) }],
  ['positiveByLdl', {
    inputs: ['rationalSymmetricMatrix'],
    check: ([source], witness) => {
      verifyLdl(source.matrix, witness);
      return { statement: { type: 'positiveDefinite', matrix: writeMatrix(source.matrix) } };
    },
  }],
  ['positiveByShiftedFactor', {
    inputs: ['rationalSymmetricMatrix'],
    check: ([source], witness) => {
      verifyShiftedFactor(source.matrix, witness);
      return { statement: { type: 'positiveDefinite', matrix: writeMatrix(source.matrix) } };
    },
  }],
  ['affineFeasibility', {
    inputs: ['quadraticProblem'],
    check: ([source], witness) => {
      const { point } = record(witness, ['point'], 'feasibility witness');
      const { variables, A, b } = source.data;
      const x = readVector(point, variables, 'feasible point');
      requireThat(sameVector(matrixVector(A, x), b), 'point does not satisfy the original constraints');
      return { problem: source, point: x };
    },
  }],
  ['kernelBasis', {
    inputs: ['quadraticProblem'],
    check: ([source], witness) => {
      const { columns, constraintRows, constraintColumns, basisRows } =
        record(witness, ['columns', 'constraintRows', 'constraintColumns', 'basisRows'], 'kernel-basis witness');
      const { variables, rows, A } = source.data;
      const size = dimension(columns, 'kernel-basis columns');
      requireThat(size <= variables, 'kernel-basis dimension exceeds the ambient dimension');
      const rank = variables - size;
      const Z = readMatrix(columns, size, variables, 'kernel-basis columns');
      const constraintMinorRows = selectIndices(constraintRows, rank, rows, 'constraint minor rows');
      const constraintMinorColumns = selectIndices(constraintColumns, rank, variables, 'constraint minor columns');
      const basisMinorRows = selectIndices(basisRows, size, variables, 'basis minor rows');
      const columnIndices = Z.map((_, i) => i);
      requireThat(Z.every(column => matrixVector(A, column).every(zero)), 'a basis column is outside the constraint kernel');
      requireThat(nonsingularMinor(A, constraintMinorRows, constraintMinorColumns), 'constraint rank minor is singular');
      const basis = Array.from({ length: variables }, (_, i) => Z.map(column => column[i]));
      requireThat(nonsingularMinor(basis, basisMinorRows, columnIndices), 'basis independence minor is singular');
      return { problem: source, columns: Z };
    },
  }],
  ['positiveOnKernel', {
    inputs: ['kernelBasis'],
    check: ([basis], witness) => {
      verifyLdl(restriction(basis.problem.data.H, basis.columns), witness);
      return { basis };
    },
  }],
  ['stationaryOnKernel', {
    inputs: ['affineFeasibility', 'kernelBasis'],
    check: ([feasibility, basis], witness) => {
      requireThat(witness === null, 'stationarity has no separate witness');
      requireThat(feasibility.problem === basis.problem, 'stationarity premises refer to different problems');
      const { H, c } = feasibility.problem.data;
      const gradient = vectorAdd(matrixVector(H, feasibility.point), c);
      requireThat(basis.columns.every(direction => zero(dot(direction, gradient))), 'point is not stationary on the feasible directions');
      return { feasibility, basis };
    },
  }],
  ['uniqueGlobalMinimum', {
    inputs: ['affineFeasibility', 'positiveOnKernel', 'stationaryOnKernel'],
    check: ([feasibility, positivity, stationarity], witness) => {
      requireThat(witness === null, 'unique minimum has no separate witness');
      requireThat(feasibility === stationarity.feasibility && positivity.basis === stationarity.basis,
        'minimum premises must use the same point and kernel basis');
      const { H, c } = feasibility.problem.data;
      const { point } = feasibility;
      return { statement: { type: 'uniqueGlobalMinimum', problem: writeProblem(feasibility.problem.data),
        point: writeVector(point), value: writeRational(add(half(quadratic(H, point)), dot(c, point))) } };
    },
  }],
  ['signedGramBlock', {
    inputs: ['rationalVector', 'rationalVector', 'rationalScalar'],
    check: ([left, right, coefficient], witness) => {
      const { matrix } = record(witness, ['matrix'], 'signed Gram block');
      const size = left.vector.length;
      requireThat(right.vector.length === size, 'Gram input vectors have different dimensions');
      requireThat(positive(coefficient.scalar), 'signed Gram coefficient must be positive');
      const block = readMatrix(matrix, size, size, 'signed Gram matrix');
      requireThat(sameMatrix(block, signedGram(left.vector, right.vector, coefficient.scalar)),
        'matrix is not the signed Gram block of the declared vectors and coefficient');
      return { left: left.vector, right: right.vector, coefficient: coefficient.scalar, matrix: block };
    },
  }],
  ['explicitGramWitness', {
    inputs: ['signedGramBlock'],
    check: ([block], witness) => {
      const { gramDeterminant, vector } = record(witness, ['gramDeterminant', 'vector'], 'Gram witness');
      const delta = readRational(gramDeterminant, 'Gram determinant');
      const w = readVector(vector, block.left.length, 'Gram witness vector');
      const actual = explicitGram(block.left, block.right);
      requireThat(equal(delta, actual.determinant) && positive(delta), 'Gram determinant is incorrect or nonpositive');
      requireThat(sameVector(w, actual.vector), 'Gram witness vector does not match the declared inputs');
      return { block, determinant: delta, vector: w };
    },
  }],
  ['negativeQuadraticForm', {
    inputs: ['signedGramBlock', 'explicitGramWitness'],
    check: ([block, explicit], witness) => {
      requireThat(witness === null, 'negative quadratic form has no separate witness');
      requireThat(block === explicit.block, 'negative form premises refer to different blocks');
      const energy = quadratic(block.matrix, explicit.vector);
      const expected = negate(multiply(block.coefficient, multiply(explicit.determinant, explicit.determinant)));
      requireThat(equal(energy, expected) && positive(negate(energy)), 'signed Gram witness does not give a strict negative energy');
      return { statement: { type: 'notPositiveSemidefinite', matrix: writeMatrix(block.matrix),
        witness: writeVector(explicit.vector), quadraticValue: writeRational(energy) } };
    },
  }],
]);

export function verifyProof(proof, expectedStatement) {
  return replay(proof, expectedStatement, rules);
}

/** Replay only a closed filter optimum against a separate target and explicit policy. */
export function verifyPositiveRealOptimum(proof, expectedStatement, policy) {
  return verifyFilter(proof, expectedStatement, policy, false);
}

export function verifyPositiveRealBounds(proof, expectedStatement, policy) {
  return verifyFilter(proof, expectedStatement, policy, true);
}

function verifyFilter(proof, expectedStatement, policy, bounds) {
  const filter = filterRules(proof, expectedStatement, policy, encodeProof, name => rules.has(name), bounds);
  const statement = replay(proof, expectedStatement, filter.rules);
  return { statement, work: filter.meter.work };
}

function replay(proof, expectedStatement, registry) {
  const { format, conclusion, steps, statement } = record(proof, ['format', 'conclusion', 'steps', 'statement'], 'proof');
  requireThat(format === FORMAT, 'unknown proof format');
  requireThat(Array.isArray(steps) && steps.length >= 1, 'proof needs at least one step');
  requireThat(steps.length <= MAX_STEPS, 'proof exceeds the step budget', 'RESOURCE_LIMIT');
  const facts = new Map();
  for (const step of steps) {
    const { id, rule, premises, witness } = record(step, ['id', 'rule', 'premises', 'witness'], 'proof step');
    requireThat(typeof id === 'string' && ID.test(id) && !facts.has(id), 'step ID is invalid or duplicated');
    requireThat(registry.has(rule), `step ${id} uses an unknown rule`);
    const contract = registry.get(rule);
    const inputs = array(premises, contract.inputs.length, `premises for ${id}`).map((premise, i) => {
      const node = facts.get(premise);
      requireThat(node?.rule === contract.inputs[i], `premise ${i + 1} for ${id} is missing, forward, or of the wrong type`);
      return node.fact;
    });
    facts.set(id, { rule, premises, fact: contract.check(inputs, witness) });
  }
  const verified = facts.get(conclusion)?.fact.statement;
  requireThat(verified !== undefined, 'conclusion does not identify a checked proposition');
  const reachable = new Set([conclusion]);
  for (const id of reachable) {
    for (const premise of facts.get(id).premises) reachable.add(premise);
  }
  requireThat(reachable.size === facts.size, 'proof has steps unrelated to the conclusion');
  requireThat(encode(verified) === encode(statement), 'declared statement differs from the verified conclusion',
    registry === rules ? 'INVALID_PROOF' : 'REJECTED');
  requireThat(expectedStatement === undefined || encode(verified) === encode(expectedStatement),
    'verified conclusion differs from the independently supplied statement', registry === rules ? 'INVALID_PROOF' : 'TARGET_MISMATCH');
  return verified;
}
