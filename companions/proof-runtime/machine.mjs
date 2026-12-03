import { types } from 'node:util';
import { admitProof } from './admission.mjs';
import { ProofError, requireThat } from './exact.mjs';
import { planProof, supportsPlanningFamily } from './planner.mjs';
import { MAX_WIRE_BYTES, encodeProof } from './verify.mjs';
import { buildTypedGoal, inspectGoal } from './domains/typed-target.mjs';

// A normal JSON envelope can escape both canonical wire documents, each of
// which can consume the full proof-v1 byte budget.
export const MAX_MACHINE_LINE_BYTES = 4 * MAX_WIRE_BYTES + 1024;
const typedArray = Object.getPrototypeOf(Uint8Array.prototype);
const byteLengthOf = Object.getOwnPropertyDescriptor(typedArray, 'byteLength').get;
const byteOffsetOf = Object.getOwnPropertyDescriptor(typedArray, 'byteOffset').get;
const backingBufferOf = Object.getOwnPropertyDescriptor(typedArray, 'buffer').get;
const utf8 = new TextDecoder('utf-8', { fatal: true, ignoreBOM: true });

function response(id, outcome, openObligations = []) {
  return { id, ...outcome, assumptionsUsed: [], openObligations };
}

function failure(id, status, code, phase, message, openObligations) {
  return response(id, { status, code, phase, message }, openObligations);
}

function oversizedLine() {
  return failure(null, 'resource_limit', 'REQUEST_TOO_LARGE', 'request', 'machine request exceeds the line byte budget');
}

function wireBytes(value, name) {
  requireThat(typeof value === 'string', `${name} must be canonical proof-v1 text`, 'INVALID_REQUEST');
  requireThat(Buffer.byteLength(value, 'utf8') <= MAX_WIRE_BYTES, `${name} exceeds the wire size budget`, 'RESOURCE_LIMIT');
  return Buffer.from(value, 'utf8');
}

function classifyError(error, id, phase, family) {
  if (!(error instanceof ProofError)) {
    return failure(id, 'internal_fault', 'INTERNAL_FAULT', phase, 'unexpected machine request failure');
  }
  const { code, message } = error;
  if (code === 'RESOURCE_LIMIT') return failure(id, 'resource_limit', code, phase, message);
  if (code === 'UNSUPPORTED_GOAL') return failure(id, 'unsupported', code, phase, message);
  if (phase === 'planning' && code === 'NO_CERTIFICATE') {
    return failure(id, 'open_obligation', code, phase, message, [{ kind: 'certificateRequired', family }]);
  }
  return failure(id, phase === 'planning' ? 'rejected' : 'invalid_input', code, phase, message);
}

function executeLine(bytes) {
  let text;
  try {
    text = utf8.decode(bytes);
  } catch {
    return failure(null, 'invalid_input', 'INVALID_UTF8', 'request', 'machine request is not valid UTF-8');
  }
  let request;
  try {
    request = JSON.parse(text);
  } catch {
    return failure(null, 'invalid_input', 'INVALID_REQUEST', 'request', 'machine request is not valid JSON');
  }

  const validId = typeof request?.id === 'string' && request.id.length > 0 && request.id.length <= 64;
  const id = validId ? request.id : null;
  let phase = 'request';
  try {
    requireThat(id !== null && typeof request.command === 'string',
      'machine request requires a command and an ID of 1 to 64 characters', 'INVALID_REQUEST');
    if (request.command === 'build-goal' || request.command === 'show-goal') {
      const build = request.command === 'build-goal';
      const arg = build ? 'expression' : 'goal';
      requireThat(Object.keys(request).length === 3 && Object.hasOwn(request,arg),
        `machine command requires exactly id, command, ${arg}`, 'INVALID_REQUEST');
      phase = 'goal';
      return response(id, build ? { status:'constructed', ...buildTypedGoal(request.expression) }
        : { status:'inspected', ...inspectGoal(wireBytes(request.goal,'goal')) });
    }
    if (request.command !== 'plan' && request.command !== 'admit') {
      return failure(id, 'unsupported', 'UNSUPPORTED_COMMAND', phase, 'machine command is unsupported');
    }
    const planning = request.command === 'plan';
    const fields = planning ? ['id', 'command', 'family', 'input', 'goal'] : ['id', 'command', 'proof', 'goal'];
    requireThat(Object.keys(request).length === fields.length && fields.every(field => Object.hasOwn(request, field)),
      `machine command requires exactly ${fields.join(', ')}`, 'INVALID_REQUEST');
    if (planning) requireThat(typeof request.family === 'string', 'planner family must be a string', 'INVALID_REQUEST');

    phase = 'goal';
    const goal = wireBytes(request.goal, 'goal');
    const display = inspectGoal(goal);
    if (!planning) {
      phase = 'proof';
      const admitted = admitProof(wireBytes(request.proof, 'proof'), goal);
      return response(id, admitted.status === 'established' ? { ...admitted, formula:display.formula } : admitted);
    }
    phase = 'planning';
    if (!supportsPlanningFamily(request.family)) {
      return failure(id, 'unsupported', 'UNSUPPORTED_FAMILY', phase, 'planner family is unsupported');
    }
    const proof = encodeProof(planProof(request.family, request.input));
    const admitted = admitProof(Buffer.from(proof, 'utf8'), goal);
    return response(id, admitted.status === 'established' ? { ...admitted, proof, formula:display.formula } : admitted);
  } catch (error) {
    return classifyError(error, id, phase, request?.family);
  }
}

/** Execute one bounded NDJSON request body supplied as UTF-8 bytes. */
export function handleMachineRequest(bytes) {
  if (!types.isUint8Array(bytes)) {
    return failure(null, 'invalid_input', 'INVALID_REQUEST', 'request', 'machine request must be UTF-8 bytes');
  }
  const length = byteLengthOf.call(bytes);
  if (length > MAX_MACHINE_LINE_BYTES) return oversizedLine();
  const snapshot = Buffer.alloc(length);
  try {
    snapshot.set(bytes);
  } catch {
    return failure(null, 'invalid_input', 'INVALID_REQUEST', 'request', 'machine request could not be copied at its checked size');
  }
  return executeLine(snapshot);
}

/** Process NDJSON from a byte stream, yielding each result before reading the next line. */
export async function* machineResponses(chunks) {
  const line = Buffer.allocUnsafe(MAX_MACHINE_LINE_BYTES);
  let length = 0;
  let overflow = false;
  for await (const bytes of chunks) {
    if (!types.isUint8Array(bytes)) throw new TypeError('machine stream requires byte chunks');
    const chunk = Buffer.from(backingBufferOf.call(bytes), byteOffsetOf.call(bytes), byteLengthOf.call(bytes));
    let start = 0;
    while (start < chunk.length) {
      const newline = chunk.indexOf(10, start);
      const end = newline === -1 ? chunk.length : newline;
      if (!overflow && end - start <= MAX_MACHINE_LINE_BYTES - length) {
        length += chunk.copy(line, length, start, end);
      } else {
        overflow = true;
        length = 0;
      }
      if (newline === -1) break;
      yield overflow ? oversizedLine() : executeLine(line.subarray(0, length));
      start = newline + 1;
      length = 0;
      overflow = false;
    }
  }
  if (overflow || length > 0) yield overflow ? oversizedLine() : executeLine(line.subarray(0, length));
}
