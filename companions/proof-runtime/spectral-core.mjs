import {
  ONE, ZERO, add, dimension, divide, dot, equal, matrixVector, multiply, negate, positive,
  readMatrix, readRational, readSymmetricMatrix, record, requireThat, restriction, sameMatrix,
  subtract, writeMatrix, writeRational,
} from './exact.mjs';
import { verifyLdl } from './ldl-verifier.mjs';

const FOUR = [4n, 1n];
const CORE_SHIFT_SCALE = [11n, 12n];
const nonnegative = value => !positive(negate(value));

export const maximumCoreLeakage = epsilon => divide(epsilon, FOUR);

export function coreGram(columns) {
  // Both orders visit the same products and partial sums. Copy the pair so
  // changing an entry cannot change the mirrored entry through an alias.
  const gram = [];
  for (const [i, vector] of columns.entries()) {
    gram.push(columns.map((other, j) => j < i ? gram[j][i].slice() : dot(vector, other)));
  }
  return gram;
}

export function coreProjection(columns, coordinates, size) {
  const coordinateColumns = Array.from({ length: size }, (_, i) => coordinates.map(row => row[i]));
  return coordinateColumns.map((_, i) => {
    const row = columns.map(column => column[i]);
    return coordinateColumns.map(column => dot(row, column));
  });
}

export function shiftedCoreMatrix(matrix, columns, epsilon, gram = coreGram(columns)) {
  const shifted = multiply(CORE_SHIFT_SCALE, epsilon);
  return restriction(matrix, columns).map((row, i) =>
    row.map((entry, j) => add(entry, multiply(shifted, gram[i][j]))));
}

function verifyProjector(matrix, value) {
  const { columns, coordinates, projector } = record(value, ['columns', 'coordinates', 'projector'], 'core projector');
  const size = matrix.length;
  const width = dimension(columns, 'core columns');
  requireThat(width <= size, 'core width exceeds the ambient dimension');
  const C = readMatrix(columns, width, size, 'core columns');
  const B = readMatrix(coordinates, width, size, 'core coordinate rows');
  const P = readSymmetricMatrix(projector, 'projector');
  requireThat(P.length === size, 'projector has the wrong ambient dimension');
  requireThat(B.every((row, i) => C.every((column, j) => equal(dot(row, column), i === j ? ONE : ZERO))),
    'core coordinate rows are not a left inverse of the declared columns');
  // Symmetry, P = CB and BC = I imply P^2 = P and PC = C.
  requireThat(sameMatrix(P, coreProjection(C, B, size)),
    'declared columns do not span the whole projector range');
  return { matrix, columns: C, coordinates: B, projector: P };
}

function checkLeakage(core, epsilon, eta) {
  requireThat(nonnegative(epsilon) && nonnegative(eta) && nonnegative(subtract(maximumCoreLeakage(epsilon), eta)),
    'leakage bounds must satisfy 0 â‰¤ eta â‰¤ epsilon/4');
  const { projector, matrix, columns, coordinates } = core;
  const narrow = 2 * columns.length < matrix.length;
  const restricted = narrow ? coordinates.map(row => matrixVector(matrix, row)) : null;
  let frobeniusSquared = ZERO;
  for (let i = 0; i < matrix.length; i++) {
    for (let j = 0; j < matrix.length; j++) {
      const projection = narrow
        ? columns.reduce((sum, column, k) => add(sum, multiply(column[i], restricted[k][j])), ZERO)
        : dot(projector[i], matrix[j]);
      const leakage = subtract(matrix[i][j], projection);
      frobeniusSquared = add(frobeniusSquared, multiply(leakage, leakage));
    }
  }
  requireThat(nonnegative(subtract(multiply(eta, eta), frobeniusSquared)),
    'whole-complement leakage exceeds eta');
}

export function complementBudgetMatrices(matrix, columns, complement, shift, gamma) {
  const core = restriction(matrix, columns);
  const coreGramMatrix = coreGram(columns);
  const complementGram = coreGram(complement);
  const residualSquared = coreGram(complement.map(column => matrixVector(matrix, column)));
  const margin = subtract(shift, gamma);
  const allowance = multiply(gamma, subtract(shift, divide(gamma, FOUR)));
  return {
    coreGram: coreGramMatrix,
    complementGram,
    coreMargin: core.map((row, i) => row.map((entry, j) =>
      add(entry, multiply(margin, coreGramMatrix[i][j])))),
    complementBudget: complementGram.map((row, i) => row.map((entry, j) =>
      subtract(multiply(allowance, entry), residualSquared[i][j]))),
  };
}

function verifyComplementBudget(matrix, shift, witness) {
  const { columns, complement, gamma, coreGram, complementGram, coreMargin, complementBudget } = record(witness,
    ['columns', 'complement', 'gamma', 'coreGram', 'complementGram', 'coreMargin', 'complementBudget'],
    'whole-complement budget witness');
  const n = matrix.length;
  const width = dimension(columns, 'core columns');
  requireThat(width <= n && nonnegative(shift), 'invalid core width or spectral shift');
  const C = readMatrix(columns, width, n, 'core columns');
  const N = readMatrix(complement, n - width, n, 'complement columns');
  const g = readRational(gamma, 'whole-complement gamma');
  requireThat(positive(g), 'whole-complement gamma must be positive');
  requireThat(C.every(column => N.every(other => equal(dot(column, other), ZERO))),
    'complement is not orthogonal to the core');
  const expected = complementBudgetMatrices(matrix, C, N, shift, g);
  verifyLdl(expected.coreGram, coreGram);
  verifyLdl(expected.complementGram, complementGram);
  verifyLdl(expected.coreMargin, coreMargin, true);
  verifyLdl(expected.complementBudget, complementBudget, true);
  return { statement: { type: 'matrixLowerBound', matrix: writeMatrix(matrix), lowerBound: writeRational(negate(shift)) } };
}

// Static trusted rules. Portable documents can select these names but cannot load code.
export const spectralCoreRules = [
  ['orthogonalCore', {
    inputs: ['rationalSymmetricMatrix'],
    check: ([source], witness) => verifyProjector(source.matrix, witness),
  }],
  ['wholeComplementLeakage', {
    inputs: ['orthogonalCore', 'rationalScalar'],
    check: ([core, shift], witness) => {
      const { eta } = record(witness, ['eta'], 'leakage witness');
      checkLeakage(core, shift.scalar, readRational(eta, 'leakage tolerance'));
      return { core, shift };
    },
  }],
  ['shiftedCorePsd', {
    inputs: ['orthogonalCore', 'rationalScalar'],
    check: ([core, shift], witness) => {
      requireThat(nonnegative(shift.scalar), 'shift must be nonnegative');
      verifyLdl(shiftedCoreMatrix(core.matrix, core.columns, shift.scalar), witness, true);
      return { core, shift };
    },
  }],
  ['spectralCoreShift', {
    inputs: ['wholeComplementLeakage', 'shiftedCorePsd'],
    check: ([leak, psd], witness) => {
      requireThat(witness === null, 'spectral lower bound has no separate witness');
      requireThat(leak.core === psd.core && leak.shift === psd.shift,
        'spectral premises refer to different projections or shifts');
      return { statement: { type: 'matrixLowerBound', matrix: writeMatrix(leak.core.matrix),
        lowerBound: writeRational(negate(leak.shift.scalar)) } };
    },
  }],
  ['wholeComplementBudgetShift', {
    inputs: ['rationalSymmetricMatrix', 'rationalScalar'],
    check: ([source, shift], witness) => verifyComplementBudget(source.matrix, shift.scalar, witness),
  }],
];
