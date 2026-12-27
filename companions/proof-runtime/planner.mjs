import {
  ONE, ZERO, add, dimension, divide, dot, explicitGram, half, matrixVector, multiply, negate, positive,
  problem, quadratic, readMatrix, readRational, readSymmetricMatrix, readVector, record, requireThat, restriction, signedGram, subtract,
  vectorAdd, writeMatrix, writeProblem, writeRational, writeVector, zero,
} from './exact.mjs';
import { checkSingularSchurWitness, readProofLinearSystem, readProofPolynomial, writeProofLinearSystem } from './finite-certificate-rules.mjs';
import { FORMAT, decodeProof, encodeProof, verifyProof, verifyPositiveRealOptimum } from './verify.mjs';
import { filterArithmetic, readPositiveRealProblem } from './domains/positive-real.mjs';
import { OPTIMUM, PROBLEM, positiveRealPolicy, problemHash } from './positive-real-rules.mjs';
import { complementBudgetMatrices, coreGram, coreProjection, maximumCoreLeakage, shiftedCoreMatrix } from './spectral-core.mjs';
import { planLinearProgram } from './domains/linear-program.mjs';
import { proposeSquares } from './domains/internal/propose-squares.mjs';
import { describeLinearProgramCertificate, readProofLinearProgram } from './linear-program-rules.mjs';
import { readStoppingTreeProblem } from './stopping-tree-rules.mjs';

const step = (id, rule, premises, witness = null) => ({ id, rule, premises, witness });
const noCertificate = (condition, message) => requireThat(condition, message, 'NO_CERTIFICATE');

function affineSpace({ A, b, variables }) {
  const rows = A.map((row, i) => [...row, b[i]]);
  const rowOrigins = rows.map((_, i) => i);
  const pivotColumns = [];
  for (let column = 0; column < variables; column++) {
    const active = pivotColumns.length;
    const pivot = rows.findIndex((row, i) => i >= active && !zero(row[column]));
    if (pivot < 0) continue;
    [rows[active], rows[pivot]] = [rows[pivot], rows[active]];
    [rowOrigins[active], rowOrigins[pivot]] = [rowOrigins[pivot], rowOrigins[active]];
    const divisor = rows[active][column];
    for (let j = column; j <= variables; j++) rows[active][j] = divide(rows[active][j], divisor);
    for (let i = 0; i < rows.length; i++) {
      if (i === active || zero(rows[i][column])) continue;
      const multiple = rows[i][column];
      for (let j = column; j <= variables; j++) rows[i][j] = subtract(rows[i][j], multiply(multiple, rows[active][j]));
    }
    pivotColumns.push(column);
  }
  const rank = pivotColumns.length;
  noCertificate(rows.slice(rank).every(row => zero(row[variables])), 'affine constraints are inconsistent');
  const positions = Array.from({ length: variables }, (_, i) => i);
  const free = positions.filter(position => !pivotColumns.includes(position));
  const origin = positions.map(() => ZERO);
  pivotColumns.forEach((column, i) => { origin[column] = rows[i][variables]; });
  const columns = free.map(freeColumn => {
    const direction = positions.map(column => freeColumn === column ? ONE : ZERO);
    pivotColumns.forEach((column, i) => { direction[column] = negate(rows[i][freeColumn]); });
    return direction;
  });
  return { origin, columns, constraintRows: rowOrigins.slice(0, rank), constraintColumns: pivotColumns, basisRows: free };
}

function factorLdl(matrix, semidefinite = false) {
  const L = matrix.map((row, i) => row.map((_, j) => i === j ? ONE : ZERO));
  const D = [];
  for (let j = 0; j < matrix.length; j++) {
    let pivot = matrix[j][j];
    for (let k = 0; k < j; k++) pivot = subtract(pivot, multiply(D[k], multiply(L[j][k], L[j][k])));
    const positivePivot = positive(pivot);
    noCertificate(positivePivot || (semidefinite && zero(pivot)),
      semidefinite ? 'matrix has a negative LDL pivot' : 'matrix lacks positive definiteness');
    D.push(pivot);
    for (let i = j + 1; i < matrix.length; i++) {
      let numerator = matrix[i][j];
      for (let k = 0; k < j; k++) numerator = subtract(numerator, multiply(D[k], multiply(L[i][k], L[j][k])));
      if (positivePivot) L[i][j] = divide(numerator, pivot);
      else noCertificate(zero(numerator), 'zero LDL pivot has a nonzero trailing coupling');
    }
  }
  return { L, D };
}

function solveFactor(L, D, rhs) {
  const forward = [];
  for (let i = 0; i < rhs.length; i++) forward.push(subtract(rhs[i], dot(L[i].slice(0, i), forward)));
  const solution = rhs.map(() => ZERO);
  for (let i = rhs.length - 1; i >= 0; i--) {
    let value = divide(forward[i], D[i]);
    for (let j = i + 1; j < rhs.length; j++) value = subtract(value, multiply(L[j][i], solution[j]));
    solution[i] = value;
  }
  return solution;
}

function checkedProof(conclusion, steps, statement) {
  const proof = { format: FORMAT, conclusion, steps, statement };
  verifyProof(proof);
  return proof;
}

export function planQuadratic(input) {
  const source = problem(input);
  const { H, c } = source;
  const { origin, columns, constraintRows, constraintColumns, basisRows } = affineSpace(source);
  const { L, D } = factorLdl(restriction(H, columns));
  const gradient = vectorAdd(matrixVector(H, origin), c);
  const parameters = solveFactor(L, D, columns.map(direction => negate(dot(direction, gradient))));
  const x = origin.map((entry, i) => add(entry, dot(columns.map(direction => direction[i]), parameters)));
  const point = writeVector(x);
  const value = writeRational(add(half(quadratic(H, x)), dot(c, x)));
  const declaredProblem = writeProblem(source);
  return checkedProof('minimum', [
    step('problem', 'quadraticProblem', [], declaredProblem),
    step('feasible', 'affineFeasibility', ['problem'], { point }),
    step('basis', 'kernelBasis', ['problem'], { columns: writeMatrix(columns), constraintRows, constraintColumns, basisRows }),
    step('positive', 'positiveOnKernel', ['basis'], { lower: writeMatrix(L), diagonal: writeVector(D) }),
    step('stationary', 'stationaryOnKernel', ['feasible', 'basis']),
    step('minimum', 'uniqueGlobalMinimum', ['feasible', 'positive', 'stationary']),
  ], { type: 'uniqueGlobalMinimum', problem: declaredProblem, point, value });
}

export function planGram(input) {
  const { left, right, coefficient } = record(input, ['left', 'right', 'coefficient'], 'Gram problem');
  const size = dimension(left, 'left Gram vector', 1);
  const x = readVector(left, size, 'left Gram vector');
  const y = readVector(right, size, 'right Gram vector');
  const c = readRational(coefficient, 'Gram coefficient');
  noCertificate(positive(c), 'explicit Gram construction requires a positive coefficient');
  const { determinant, vector } = explicitGram(x, y);
  const block = signedGram(x, y, c);
  const matrix = writeMatrix(block);
  const premises = [
    step('left', 'rationalVector', [], writeVector(x)),
    step('right', 'rationalVector', [], writeVector(y)),
    step('coefficient', 'rationalScalar', [], writeRational(c)),
    step('block', 'signedGramBlock', ['left', 'right', 'coefficient'], { matrix }),
  ];
  if (zero(determinant)) {
    // Collinear vectors give a signed rank-one block. A negative diagonal
    // entry supplies an exact coordinate witness, including when x is zero.
    const index = block.findIndex((row, i) => positive(negate(row[i])));
    noCertificate(index >= 0, 'collinear Gram block has no negative direction');
    return checkedProof('negative', [...premises, step('negative', 'negativeGramCoordinate', ['block'])],
      { type: 'notPositiveSemidefinite', matrix, witness: x.map((_, i) => i === index ? '1' : '0'),
        quadraticValue: matrix[index][index] });
  }
  const witness = writeVector(vector);
  return checkedProof('negative', [
    ...premises,
    step('witness', 'explicitGramWitness', ['block'], { gramDeterminant: writeRational(determinant), vector: witness }),
    step('negative', 'negativeQuadraticForm', ['block', 'witness']),
  ], { type: 'notPositiveSemidefinite', matrix, witness, quadraticValue: writeRational(quadratic(block, vector)) });
}

export function planPositiveDefinite(input) {
  const supplied = input !== null && typeof input === 'object' && Object.hasOwn(input, 'shiftedFactor');
  const { matrix, shiftedFactor } = record(input, supplied ? ['matrix', 'shiftedFactor'] : ['matrix'], 'positive-definite problem');
  const exact = readSymmetricMatrix(matrix, 'matrix');
  const steps = [step('matrix', 'rationalSymmetricMatrix', [], writeMatrix(exact))];
  if (supplied) {
    steps.push(step('positive', 'positiveByShiftedFactor', ['matrix'], shiftedFactor));
  } else {
    const { L, D } = factorLdl(exact);
    steps.push(step('positive', 'positiveByLdl', ['matrix'], { lower: writeMatrix(L), diagonal: writeVector(D) }));
  }
  return checkedProof('positive', steps, { type: 'positiveDefinite', matrix: writeMatrix(exact) });
}

export function planSpectralCoreShift(input) {
  const supplied = input !== null && typeof input === 'object' && Object.hasOwn(input, 'eta');
  const fields = supplied ? ['matrix', 'columns', 'epsilon', 'eta'] : ['matrix', 'columns', 'epsilon'];
  const { matrix, columns, epsilon, eta } = record(input, fields, 'spectral core problem');
  const H = readSymmetricMatrix(matrix, 'ambient matrix');
  const size = H.length;
  const width = dimension(columns, 'core columns');
  requireThat(width <= size, 'core width exceeds the ambient dimension');
  const C = readMatrix(columns, width, size, 'core columns');
  const shift = readRational(epsilon, 'shift');
  requireThat(!positive(negate(shift)), 'shift must be nonnegative');
  const leakage = supplied ? readRational(eta, 'leakage tolerance') : maximumCoreLeakage(shift);

  const gram = coreGram(C);
  const { L: gramL, D: gramD } = factorLdl(gram);
  const coordinateColumns = H.map((_, i) => solveFactor(gramL, gramD, C.map(column => column[i])));
  const coordinates = C.map((_, i) => coordinateColumns.map(column => column[i]));
  const projector = coreProjection(C, coordinates, size);
  const { L, D } = factorLdl(shiftedCoreMatrix(H, C, shift, gram), true);
  const ambient = writeMatrix(H);
  return checkedProof('lowerBound', [
    step('matrix', 'rationalSymmetricMatrix', [], ambient),
    step('shift', 'rationalScalar', [], writeRational(shift)),
    step('core', 'orthogonalCore', ['matrix'], {
      columns: writeMatrix(C), coordinates: writeMatrix(coordinates), projector: writeMatrix(projector),
    }),
    step('leakage', 'wholeComplementLeakage', ['core', 'shift'], { eta: writeRational(leakage) }),
    step('corePsd', 'shiftedCorePsd', ['core', 'shift'], { lower: writeMatrix(L), diagonal: writeVector(D) }),
    step('lowerBound', 'spectralCoreShift', ['leakage', 'corePsd']),
  ], { type: 'matrixLowerBound', matrix: ambient, lowerBound: writeRational(negate(shift)) });
}

/** Prove H + epsilon I is semidefinite by checking the whole orthogonal complement. */
export function planSpectralComplementBudget(input) {
  const { matrix, columns, epsilon, gamma } = record(input,
    ['matrix', 'columns', 'epsilon', 'gamma'], 'whole-complement spectral problem');
  const H = readSymmetricMatrix(matrix, 'ambient matrix');
  const n = H.length;
  const width = dimension(columns, 'core columns');
  requireThat(width <= n, 'core width exceeds the ambient dimension');
  const C = readMatrix(columns, width, n, 'core columns');
  const shift = readRational(epsilon, 'shift');
  const g = readRational(gamma, 'whole-complement gamma');
  requireThat(!positive(negate(shift)) && positive(g), 'invalid shift or gamma');
  const { columns: N } = affineSpace({ A: C, b: C.map(() => ZERO), variables: n });
  const checked = complementBudgetMatrices(H, C, N, shift, g);
  function witness(name, semidefinite) {
    const { L, D } = factorLdl(checked[name], semidefinite);
    return { lower: writeMatrix(L), diagonal: writeVector(D) };
  }
  return checkedProof('lowerBound', [
    step('matrix', 'rationalSymmetricMatrix', [], writeMatrix(H)),
    step('shift', 'rationalScalar', [], writeRational(shift)),
    step('lowerBound', 'wholeComplementBudgetShift', ['matrix', 'shift'], {
      columns: writeMatrix(C), complement: writeMatrix(N), gamma: writeRational(g),
      coreGram: witness('coreGram', false), complementGram: witness('complementGram', false),
      coreMargin: witness('coreMargin', true), complementBudget: witness('complementBudget', true),
    }),
  ], { type: 'matrixLowerBound', matrix: writeMatrix(H), lowerBound: writeRational(negate(shift)) });
}

/** Package a supplied exact certificate for the standard-form linear program. */
export function certifyLinearProgram(input, supplied) {
  const source = readProofLinearProgram(input);
  const { witness, statement } = describeLinearProgramCertificate(source, supplied);
  return checkedProof('certificate', [
    step('problem', 'linearProgramProblem', [], source.program),
    step('certificate', 'linearProgramCertificate', ['problem'], witness),
  ], statement);
}

/** Search under the existing solve budget, then package the verified witness. */
export function planLinearProgramProof(input, options) {
  const { program } = readProofLinearProgram(input);
  const result = planLinearProgram(program, options);
  requireThat(result.reason !== 'solve-budget', 'linear-program search exhausted the solve budget', 'RESOURCE_LIMIT');
  noCertificate(result.status === 'verified', 'linear-program search found no supported certificate');
  return certifyLinearProgram(program, result.witness);
}

/** Package a supplied left obstruction to the exact original system. */
export function certifyLinearInconsistency(input, supplied) {
  const system = writeProofLinearSystem(readProofLinearSystem(input));
  const { left } = record(supplied, ['left'], 'linear inconsistency witness');
  const multiplier = writeVector(readVector(left, system.matrix.length, 'left obstruction'));
  return checkedProof('inconsistent', [
    step('system', 'rationalLinearSystem', [], system),
    step('inconsistent', 'linearInconsistency', ['system'], { left: multiplier }),
  ], { type: 'linearSystemInconsistent', system });
}

/** Package supplied rational squares for one exact univariate polynomial. */
export function certifySumOfSquares(input, supplied) {
  const coefficients = writeVector(readProofPolynomial(input));
  const { squares } = record(supplied, ['squares'], 'sum-of-squares witness');
  return checkedProof('nonnegative', [
    step('polynomial', 'rationalPolynomial', [], coefficients),
    step('nonnegative', 'sumOfSquares', ['polynomial'], { squares }),
  ], { type: 'polynomialNonnegative', coefficients });
}

/** Package a supplied negative direction built from a singular predecessor. */
export function certifySingularSchur(input, witness) {
  const matrix = readSymmetricMatrix(input, 'Schur form');
  const statement = checkSingularSchurWitness(matrix, witness);
  return checkedProof('negative', [
    step('matrix', 'rationalSymmetricMatrix', [], statement.matrix),
    step('negative', 'singularSchurWitness', ['matrix'], witness),
  ], statement);
}

function certifyStoppingTree(input, witness, rule, type) {
  const { problem: tree } = readStoppingTreeProblem(input);
  return checkedProof('certificate', [
    step('tree', 'stoppingTreeProblem', [], tree),
    step('certificate', rule, ['tree'], witness),
  ], { type, problem: tree });
}

/** Package a supplied set of stopping nodes for the original tree. */
export function certifyStoppingCover(input, witness) {
  return certifyStoppingTree(input, witness, 'stoppingCover', 'stoppingCoverExists');
}

/** Package a supplied root-to-leaf path for the original tree. */
export function certifyStrictHighPath(input, witness) {
  return certifyStoppingTree(input, witness, 'strictHighPath', 'strictHighPathExists');
}

function planLinearInconsistency(input) {
  const { system, witness } = constructorInput(input, 'system', 'linear inconsistency');
  if (Object.hasOwn(input, 'witness')) return certifyLinearInconsistency(system, witness);
  const { matrix, variables, rhs } = readProofLinearSystem(system);
  const transpose = Array.from({ length: variables }, (_, j) => matrix.map(row => row[j]));
  const { columns } = homogeneousSpace(transpose, matrix.length);
  const left = columns.find(vector => !zero(dot(vector, rhs)));
  noCertificate(left !== undefined, 'system has no left inconsistency witness');
  return certifyLinearInconsistency(system, { left: writeVector(left) });
}

function constructorInput(input, field, label) {
  const fields = input != null && Object.hasOwn(input, 'witness') ? [field, 'witness'] : [field];
  return record(input, fields, label + ' input');
}

function homogeneousSpace(matrix, variables) {
  return affineSpace({ A: matrix, b: matrix.map(() => ZERO), variables });
}

function planSumOfSquares(input) {
  if (input != null && Object.hasOwn(input, 'proposal')) {
    const { coefficients, proposal } = record(input, ['coefficients', 'proposal'], 'sum-of-squares proposal');
    requireThat(proposal === 'bounded', 'unknown sum-of-squares proposal');
    return certifySumOfSquares(coefficients, proposeSquares(readProofPolynomial(coefficients)));
  }
  const { coefficients, witness } = record(input, ['coefficients', 'witness'], 'sum-of-squares input');
  return certifySumOfSquares(coefficients, witness);
}

function planSingularSchur(input) {
  const { matrix, witness } = constructorInput(input, 'matrix', 'singular Schur');
  if (Object.hasOwn(input, 'witness')) return certifySingularSchur(matrix, witness);
  const form = readSymmetricMatrix(matrix, 'Schur form');
  const shell = form.at(-1);
  const predecessor = form.slice(0, -1).map(row => row.slice(0, -1));
  const { L, D } = factorLdl(predecessor, true);
  const coupling = shell.slice(0, -1);
  const kernel = homogeneousSpace(predecessor, predecessor.length).columns
    .find(vector => !zero(dot(coupling, vector)));
  noCertificate(kernel !== undefined, 'shell has no coupling to the predecessor kernel');
  // For the direction (s*z, 1) the energy is 2*s*<coupling,z> + shell diagonal.
  const scale = divide(negate(half(add(shell.at(-1), ONE))), dot(coupling, kernel));
  return certifySingularSchur(matrix, {
    predecessorLdl: { lower: writeMatrix(L), diagonal: writeVector(D) },
    kernel: writeVector(kernel), scale: writeRational(scale),
  });
}

function planStoppingTree(input, wantCover) {
  const { problem, witness } = constructorInput(input, 'problem', 'stopping tree');
  const certify = wantCover ? certifyStoppingCover : certifyStrictHighPath;
  if (Object.hasOwn(input, 'witness')) return certify(problem, witness);
  const { problem: tree, parent, eligible, high } = readStoppingTreeProblem(problem);
  const cover = [];
  const pending = [0];
  while (pending.length) {
    const index = pending.pop();
    if (eligible[index] && !high[index]) {
      cover.push(index);
      continue;
    }
    const node = tree.nodes[index];
    if (node.kind === 'leaf') {
      noCertificate(!wantCover, 'tree has a strict high path');
      const path = [];
      for (let i = index; i !== -1; i = parent[i]) path.push(i);
      return certify(tree, { path: path.reverse() });
    }
    pending.push(node.right, node.left);
  }
  noCertificate(wantCover, 'tree has a stopping cover');
  return certify(tree, { cover });
}

const strategies = new Map([
  ['affine-quadratic', planQuadratic],
  ['signed-gram', planGram],
  ['positive-definite', planPositiveDefinite],
  ['spectral-core-shift', planSpectralCoreShift],
  ['spectral-complement-budget', planSpectralComplementBudget],
  ['linear-program', planLinearProgramProof],
  ['linear-inconsistency', planLinearInconsistency],
  ['sum-of-squares', planSumOfSquares],
  ['singular-schur', planSingularSchur],
  ['stopping-cover', input => planStoppingTree(input, true)],
  ['strict-high-path', input => planStoppingTree(input, false)],
]);

export const supportsPlanningFamily = kind => strategies.has(kind);

export function planProof(kind, input) {
  const strategy = strategies.get(kind);
  noCertificate(strategy !== undefined, 'no planner strategy for this proposition family');
  return strategy(input);
}

/** Retain this goal independently of the proposer. Hash only the canonical matrix problem. */
export function positiveRealGoal(problem, value) {
  const snapshot = decodeProof(encodeProof(problem));
  const m = filterArithmetic();
  readPositiveRealProblem(snapshot, m);
  m.scalar(value);
  return { type: OPTIMUM, problemSha256: problemHash(snapshot, encodeProof), value };
}

/** Package a candidate after replay. The consumer must still supply its own expected goal. */
export function planPositiveRealOptimum(problem, witness) {
  const proposal = decodeProof(encodeProof({
    format: FORMAT,
    steps: [step('P', PROBLEM, [], problem), step('Q', OPTIMUM, ['P'], witness)],
    conclusion: 'Q', statement: positiveRealGoal(problem, witness?.value),
  }));
  verifyPositiveRealOptimum(proposal, proposal.statement, positiveRealPolicy());
  return proposal;
}
