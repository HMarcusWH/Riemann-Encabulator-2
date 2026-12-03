import {
  ONE, ZERO, add, dimension, divide, dot, equal, matrixVector, multiply, negate, positive,
  readMatrix, readRational, readSymmetricMatrix, record, requireThat, restriction, sameMatrix,
  sameVector, subtract, writeMatrix, writeRational,
} from './exact.mjs';
import { verifyLdl } from './ldl-verifier.mjs';

const FOUR = [4n, 1n];
const CORE_SHIFT_SCALE = [11n, 12n];
const nonnegative = value => !positive(negate(value));

export const maximumCoreLeakage = epsilon => divide(epsilon, FOUR);

export function coreGram(columns) {
  return columns.map(vector => columns.map(other => dot(vector, other)));
}

export function coreProjection(columns, coordinates, size) {
  const coordinateColumns = Array.from({ length: size }, (_, i) => coordinates.map(row => row[i]));
  return coordinateColumns.map((_, i) => {
    const row = columns.map(column => column[i]);
    return coordinateColumns.map(column => dot(row, column));
  });
}

export function shiftedCoreMatrix(matrix, columns, epsilon) {
  const shifted = multiply(CORE_SHIFT_SCALE, epsilon);
  const gram = coreGram(columns);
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
  requireThat(P.every((row, i) => row.every((entry, j) => equal(entry, dot(P[i], P[j])))), 'projector is not idempotent');
  requireThat(B.every((row, i) => C.every((column, j) => equal(dot(row, column), i === j ? ONE : ZERO))),
    'core coordinate rows are not a left inverse of the declared columns');
  requireThat(sameMatrix(P, coreProjection(C, B, size)) && C.every(column => sameVector(matrixVector(P, column), column)),
    'declared columns do not span the whole projector range');
  return { matrix, columns: C, projector: P };
}

function checkLeakage(core, epsilon, eta) {
  requireThat(nonnegative(epsilon) && nonnegative(eta) && nonnegative(subtract(maximumCoreLeakage(epsilon), eta)),
    'leakage bounds must satisfy 0 ≤ eta ≤ epsilon/4');
  const { projector, matrix } = core;
  let frobeniusSquared = ZERO;
  for (let i = 0; i < matrix.length; i++) {
    for (let j = 0; j < matrix.length; j++) {
      const leakage = subtract(matrix[i][j], dot(projector[i], matrix[j]));
      frobeniusSquared = add(frobeniusSquared, multiply(leakage, leakage));
    }
  }
  requireThat(nonnegative(subtract(multiply(eta, eta), frobeniusSquared)),
    'whole-complement leakage exceeds eta');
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
];
