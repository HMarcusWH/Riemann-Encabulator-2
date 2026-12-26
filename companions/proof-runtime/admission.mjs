import { createHash } from 'node:crypto';
import { types } from 'node:util';
import {
  MAX_LINEAR_DIMENSION, MAX_RATIONAL_DIGITS, ProofError, array, divide, problem, readRational, readSymmetricMatrix,
  readVector, record, requireThat, withDimensionLimit, writeRational,
} from './exact.mjs';
import { readProofLinearSystem, readProofPolynomial } from './finite-certificate-rules.mjs';
import { FORMAT, MAX_WIRE_BYTES, decodeProof, encodeProof, verifyLinearProof, verifyProof, verifyPositiveRealBounds, verifyPositiveRealOptimum } from './verify.mjs';
export { positiveRealBoundsPolicy, positiveRealPolicy } from './positive-real-rules.mjs';
import { readProofLinearProgram } from './linear-program-rules.mjs';
import { readStoppingTreeProblem } from './stopping-tree-rules.mjs';

// Each exact proof-v1 intermediate component is strictly smaller than 2^16384.
// The decimal cap bounds parsing work, while divide enforces the actual bit cap.
const RESULT_DECIMAL_DIGITS = 4_933;
const RESULT_TEXT = /^(0|-?[1-9][0-9]*)(?:\/([1-9][0-9]*))?$/;
const decoder = new TextDecoder('utf-8', { fatal: true, ignoreBOM: true });
const byteLengthOf = Object.getOwnPropertyDescriptor(Object.getPrototypeOf(Uint8Array.prototype), 'byteLength').get;

function readResultScalar(value, label) {
  requireThat(typeof value === 'string', `${label} must be a rational string`);
  requireThat(value.length <= 2 * RESULT_DECIMAL_DIGITS + 2,
    `${label} exceeds the proof result budget`, 'RESOURCE_LIMIT');
  const match = RESULT_TEXT.exec(value);
  requireThat(match !== null, `${label} is not a canonical rational`);
  const [, numerator, denominator = '1'] = match;
  requireThat(numerator.replace('-', '').length <= RESULT_DECIMAL_DIGITS
    && denominator.length <= RESULT_DECIMAL_DIGITS,
  `${label} exceeds the proof result budget`, 'RESOURCE_LIMIT');
  const result = divide([BigInt(numerator), 1n], [BigInt(denominator), 1n]);
  requireThat(writeRational(result) === value, `${label} must be reduced with a positive denominator`);
}

function validateGoal(goal) {
  requireThat(goal !== null && typeof goal === 'object' && !Array.isArray(goal)
    && Object.hasOwn(goal, 'type') && typeof goal.type === 'string',
  'expected goal must be an object with a proposition type');
  switch (goal.type) {
    case 'uniqueGlobalMinimum': {
      const { problem: input, point, value } = record(goal, ['type', 'problem', 'point', 'value'], 'minimum goal');
      const { variables } = problem(input);
      readVector(point, variables, 'goal minimizer');
      readResultScalar(value, 'goal minimum value');
      break;
    }
    case 'notPositiveSemidefinite': {
      const { matrix, witness, quadraticValue } = record(goal,
        ['type', 'matrix', 'witness', 'quadraticValue'], 'negative form goal');
      const M = readSymmetricMatrix(matrix, 'goal matrix');
      array(witness, M.length, 'goal witness').forEach(value => readResultScalar(value, 'goal witness coordinate'));
      readResultScalar(quadraticValue, 'goal quadratic value');
      break;
    }
    case 'positiveDefinite': {
      const { matrix } = record(goal, ['type', 'matrix'], 'positive definite goal');
      readSymmetricMatrix(matrix, 'goal matrix');
      break;
    }
    case 'matrixLowerBound': {
      const { matrix, lowerBound } = record(goal, ['type', 'matrix', 'lowerBound'], 'matrix lower bound goal');
      readSymmetricMatrix(matrix, 'goal matrix');
      readRational(lowerBound, 'goal lower bound');
      break;
    }
    case 'linearProgramOptimal': {
      const { problem: input, point, value } = record(goal, ['type', 'problem', 'point', 'value'], 'LP minimum goal');
      const { variables } = readProofLinearProgram(input);
      readVector(point, variables, 'goal minimizer');
      readResultScalar(value, 'goal minimum value');
      break;
    }
    case 'linearProgramInfeasible':
    case 'linearProgramUnbounded': {
      const { problem: input } = record(goal, ['type', 'problem'], 'LP disposition goal');
      readProofLinearProgram(input);
      break;
    }
    case 'linearSystemInconsistent': {
      const { system } = record(goal, ['type', 'system'], 'linear inconsistency goal');
      readProofLinearSystem(system);
      break;
    }
    case 'polynomialNonnegative': {
      const { coefficients } = record(goal, ['type', 'coefficients'], 'polynomial nonnegativity goal');
      readProofPolynomial(coefficients);
      break;
    }
    case 'stoppingCoverExists':
    case 'strictHighPathExists': {
      const { problem: tree } = record(goal, ['type', 'problem'], 'stopping tree goal');
      readStoppingTreeProblem(tree);
      break;
    }
    default:
      throw new ProofError('UNSUPPORTED_GOAL', 'unsupported proof-v1 proposition type');
  }
}

const snapshots = new WeakMap();

/** Hold one checked, private byte copy for a provider pin and its eventual replay. */
export function captureProofWire(bytes, label, ceiling = MAX_WIRE_BYTES) {
  requireThat(types.isUint8Array(bytes), `${label} must be supplied as UTF-8 bytes`, 'INVALID_INPUT');
  const length = byteLengthOf.call(bytes);
  requireThat(length <= Math.min(ceiling, MAX_WIRE_BYTES), `${label} exceeds the wire size budget`, 'RESOURCE_LIMIT');
  // Use the preflight length even for a view on a growable backing buffer.
  const snapshot = Buffer.alloc(length);
  try {
    snapshot.set(bytes);
  } catch {
    throw new ProofError('INVALID_INPUT', `${label} could not be copied at its checked size`);
  }
  const capture = Object.freeze({ byteLength: length, sha256: digest(snapshot) });
  snapshots.set(capture, snapshot);
  return capture;
}

function parseWire(capture, label) {
  const snapshot = snapshots.get(capture);
  requireThat(snapshot !== undefined, `${label} must be captured before replay`, 'INVALID_INPUT');
  let text;
  try {
    text = decoder.decode(snapshot);
  } catch {
    throw new ProofError('INVALID_UTF8', `${label} is not valid UTF-8`);
  }
  return { text, value: decodeProof(text) };
}

function parseGoal(capture) {
  const goal = parseWire(capture, 'expected goal');
  validateGoal(goal.value);
  return { ...goal, sha256: capture.sha256 };
}

function freezeData(value) {
  if (value !== null && typeof value === 'object') {
    Object.values(value).forEach(freezeData);
    Object.freeze(value);
  }
  return value;
}

/** Encode a separately authored exact proposition using the proof-v1 JSON codec. */
export function encodeCanonicalGoal(statement) {
  const encoded = encodeProof(statement);
  validateGoal(JSON.parse(encoded));
  return encoded;
}

/** Parse and validate an independently supplied canonical goal byte sequence. */
export function parseCanonicalGoal(goalBytes) {
  return freezeData(parseGoal(captureProofWire(goalBytes, 'expected goal')).value);
}

/** Bind display and replay to one private snapshot. Only the proof is supplied at replay. */
export function prepareCanonicalGoal(goalBytes) {
  const goal = parseGoal(captureProofWire(goalBytes, 'expected goal'));
  return Object.freeze({
    statement: freezeData(goal.value),
    goalSha256: goal.sha256,
    admit: proofBytes => admit(() => captureProofWire(proofBytes, 'proof'), () => goal),
  });
}

const digest = value => createHash('sha256').update(value).digest('hex');
const failure = (status, code, phase, message) => ({ status, code, phase, message });

function assessFailure(error, phase) {
  if (!(error instanceof ProofError)) {
    return failure('internal_fault', 'INTERNAL_FAULT', phase, 'unexpected admission failure');
  }
  let status = 'invalid_input';
  if (error.code === 'RESOURCE_LIMIT') status = 'resource_limit';
  else if (['UNSUPPORTED_GOAL', 'UNSUPPORTED_PROOF_FORMAT', 'UNSUPPORTED_LIMIT'].includes(error.code)) status = 'unsupported';
  else if (phase === 'replay') status = 'rejected';
  return failure(status, error.code, phase, error.message);
}

/** Admit a proof-v1 proposition only against explicitly supplied goal bytes. */
function admit(loadProof, loadGoal, replayProof = proof => verifyProof(proof)) {
  let phase = 'goal';
  try {
    const goal = loadGoal();
    phase = 'proof';
    const proofCapture = loadProof();
    const proof = parseWire(proofCapture, 'proof');
    const format = proof.value?.format;
    if (typeof format === 'string' && format !== FORMAT) {
      throw new ProofError('UNSUPPORTED_PROOF_FORMAT', 'unsupported proof wire format');
    }
    phase = 'replay';
    const statement = replayProof(proof.value, goal.value);
    if (encodeProof(statement) !== goal.text) {
      return failure('rejected', 'TARGET_MISMATCH', phase, 'verified conclusion differs from the independently supplied goal');
    }
    return Object.freeze({
      status: 'established',
      format: FORMAT,
      statement: freezeData(statement),
      proofSha256: proofCapture.sha256,
      goalSha256: goal.sha256,
    });
  } catch (error) {
    return assessFailure(error, phase);
  }
}

export function admitProof(proofBytes, goalBytes) {
  return admit(() => captureProofWire(proofBytes, 'proof'), () => parseGoal(captureProofWire(goalBytes, 'expected goal')));
}

/** Admit a closed linear proof under an explicit version 2 policy (see verifyLinearProof). */
export function admitLinearProof(proofBytes, goalBytes, policy) {
  // The goal is read under the version 2 ceiling; the policy's own limits apply on replay.
  return admit(() => captureProofWire(proofBytes, 'proof'),
    () => withDimensionLimit(MAX_LINEAR_DIMENSION, () => parseGoal(captureProofWire(goalBytes, 'expected goal'))),
    (proof, goal) => verifyLinearProof(proof, goal, policy));
}

/** Admit on captures previously checked against provider pins. */
export function admitCapturedProof(proof, goal) {
  return admit(() => proof, () => parseGoal(goal));
}

/** Check a canonical result scalar for reuse as a proof-v1 input literal. */
export function checkScalarImport(value) {
  const phase = 'scalar_import';
  try {
    readResultScalar(value, 'result scalar');
    const components = value.split('/');
    if (components.some(component => component.replace('-', '').length > MAX_RATIONAL_DIGITS)) {
      return failure('resource_limit', 'SCALAR_IMPORT_LIMIT', phase,
        `result scalar exceeds the proof-v1 input budget of ${MAX_RATIONAL_DIGITS} digits per component`);
    }
    return { status: 'importable', value };
  } catch (error) {
    return assessFailure(error, phase);
  }
}

/** Independently pinned goal bytes come first. The ordinary admission route remains closed. */
export function admitPositiveRealOptimum(goalBytes, proofBytes, policy) {
  return admitFilter(goalBytes, proofBytes, policy, verifyPositiveRealOptimum);
}

/** Establish the supplied interval only. Equal endpoints certify an exact value. */
export function admitPositiveRealBounds(goalBytes, proofBytes, policy) {
  return admitFilter(goalBytes, proofBytes, policy, verifyPositiveRealBounds);
}

function admitFilter(goalBytes, proofBytes, policy, verify) {
  let phase = 'goal';
  try {
    const target = captureProofWire(goalBytes, 'filter goal');
    const goal = parseWire(target, 'filter goal').value;
    phase = 'proof';
    const packet = captureProofWire(proofBytes, 'filter proof');
    const proof = parseWire(packet, 'filter proof').value;
    if (proof?.format !== FORMAT) throw new ProofError('UNSUPPORTED_PROOF_FORMAT', 'expected a closed proof-v1');
    phase = 'replay';
    const { statement, work } = verify(proof, goal, policy);
    return Object.freeze({ status: 'established', format: FORMAT, statement: freezeData(statement),
      proofSha256: packet.sha256, goalSha256: target.sha256, work });
  } catch (error) {
    if (error instanceof ProofError) {
      if (error.code === 'REJECTED' || error.code === 'TARGET_MISMATCH') {
        return failure('rejected', error.code, phase, error.message);
      }
      if (error.code === 'INVALID_PROOF' || error.code === 'INVALID_INPUT') {
        return failure('invalid_input', error.code, phase, error.message);
      }
    }
    return assessFailure(error, phase);
  }
}
