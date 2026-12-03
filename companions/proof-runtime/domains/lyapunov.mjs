import {
  ONE, ProofError, add, dimension, dot, matrixVector, multiply, negate, positive, readMatrix, readRational,
  readSymmetricMatrix, readVector, record, requireThat, sameVector, subtract, vectorAdd, zero,
} from '../exact.mjs';
import { verifyLdl } from '../ldl-verifier.mjs';

/**
 * Replay a quadratic Lyapunov certificate for the supplied real affine
 * system, equilibrium, metric and strict decay rate in original coordinates.
 */
export function verifyQuadraticLyapunov(target, witness, work = 150_000) {
  const discrete = target?.kind === 'discrete';
  requireThat(discrete || target?.kind === 'continuous', 'unknown Lyapunov time convention');
  const rateKey = discrete ? 'normFactor' : 'decayRate';
  record(target, ['kind', 'matrix', 'offset', 'equilibrium', 'metric', rateKey], 'Lyapunov target');
  const n = dimension(target.matrix, 'state dimension', 1);
  requireThat(Number.isSafeInteger(work) && work >= 0 && work <= 1_000_000, 'invalid Lyapunov work budget');
  // Charge the matrix products, both LDL replays and their scalar checks
  // before performing arithmetic. The same shape has the same work envelope.
  requireThat(n * n * (4 * n + 10) <= work, 'Lyapunov work budget exhausted', 'RESOURCE_LIMIT');
  const A = readMatrix(target.matrix, n, n, 'dynamics matrix');
  const b = readVector(target.offset, n, 'affine offset');
  const center = readVector(target.equilibrium, n, 'claimed equilibrium');
  const P = readSymmetricMatrix(target.metric, 'quadratic metric');
  requireThat(P.length === n, 'metric dimension mismatch');
  const rate = readRational(target[rateKey], rateKey);
  const { metricLdl, slackLdl } = record(witness, ['metricLdl', 'slackLdl'], 'Lyapunov certificate');
  if (discrete ? positive(negate(rate)) || !positive(subtract(ONE, rate)) : !positive(rate)) return false;
  const atCenter = vectorAdd(matrixVector(A, center), b);
  if (discrete ? !sameVector(atCenter, center) : !atCenter.every(zero)) return false;

  const columns = A.map((_, j) => A.map(row => row[j]));
  const transformed = columns.map(column => matrixVector(P, column));
  const energyRate = discrete ? multiply(rate, rate) : rate;
  const slack = P.map((row, i) => row.map((entry, j) => {
    const scaled = multiply(energyRate, entry);
    if (discrete) return subtract(scaled, dot(columns[i], transformed[j]));
    return subtract(negate(add(transformed[j][i], transformed[i][j])), scaled);
  }));
  try {
    verifyLdl(P, metricLdl);
    verifyLdl(slack, slackLdl, true);
  } catch (error) {
    if (error instanceof ProofError && error.code === 'INVALID_PROOF') return false;
    throw error;
  }
  return true;
}
