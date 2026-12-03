import { createHash } from 'node:crypto';
import { types } from 'node:util';
import { admitProof } from './admission.mjs';
import { ProofError, array, record, requireThat } from './exact.mjs';
import { MAX_WIRE_BYTES } from './verify.mjs';

export const PROVIDER_FORMAT = 'riemann-encabulator/proof-providers-v1';
const MAX_PROVIDERS = 16;
const MAX_REPLAY_WIRE_BYTES = 8 * MAX_WIRE_BYTES;
const ID = /^[A-Za-z][A-Za-z0-9_-]{0,47}$/;
const SHA256 = /^[0-9a-f]{64}$/;
const byteLengthOf = Object.getOwnPropertyDescriptor(Object.getPrototypeOf(Uint8Array.prototype), 'byteLength').get;

const digest = value => createHash('sha256').update(value).digest('hex');

function readId(value, label) {
  requireThat(typeof value === 'string' && ID.test(value), `${label} must be a provider identifier`);
  return value;
}

function readLimits(options) {
  requireThat(options !== null && typeof options === 'object' && !Array.isArray(options), 'replay limits must be an object');
  const limits = { maxReplays: 8, maxWireBytes: 4 * MAX_WIRE_BYTES, ...options };
  record(limits, ['maxReplays', 'maxWireBytes'], 'replay limits');
  for (const [field, maximum] of [['maxReplays', MAX_PROVIDERS], ['maxWireBytes', MAX_REPLAY_WIRE_BYTES]]) {
    const value = limits[field];
    requireThat(Number.isSafeInteger(value) && value >= 0 && value <= maximum, `${field} must be between 0 and ${maximum}`);
  }
  return limits;
}

function readSelection(manifest, maxReplays) {
  record(manifest, ['format', 'root', 'providers'], 'provider manifest');
  requireThat(manifest.format === PROVIDER_FORMAT, 'unsupported provider manifest format', 'UNSUPPORTED_PROVIDER_FORMAT');
  const root = readId(manifest.root, 'root');
  requireThat(Array.isArray(manifest.providers), 'provider manifest must list providers');
  requireThat(manifest.providers.length <= maxReplays, 'provider replay count exceeds the reserved budget', 'RESOURCE_LIMIT');
  array(manifest.providers, manifest.providers.length, 'providers');

  const providers = new Map();
  for (const source of manifest.providers) {
    const { id, goalSha256, proofSha256, requires } = record(source,
      ['id', 'goalSha256', 'proofSha256', 'requires'], 'provider pin');
    readId(id, 'provider id');
    requireThat(!providers.has(id), `duplicate provider id ${id}`);
    requireThat([goalSha256, proofSha256].every(pin => typeof pin === 'string' && SHA256.test(pin)),
      `provider ${id} requires canonical SHA-256 pins`);
    requireThat(Array.isArray(requires) && requires.length <= manifest.providers.length,
      `provider ${id} has an invalid dependency list`);
    const dependencies = array(requires, requires.length, `provider ${id} dependencies`)
      .map(dependency => readId(dependency, 'dependency'));
    requireThat(new Set(dependencies).size === dependencies.length, `provider ${id} has a duplicate dependency`);
    providers.set(id, { goalSha256, proofSha256, dependencies });
  }

  const active = new Set();
  const ordered = new Set();
  function visit(id) {
    if (ordered.has(id)) return;
    requireThat(!active.has(id), `provider dependency cycle at ${id}`, 'CYCLIC_PROVIDER');
    requireThat(providers.has(id), `provider ${id} has no pinned entry`, 'MISSING_PROVIDER');
    active.add(id);
    providers.get(id).dependencies.forEach(visit);
    active.delete(id);
    ordered.add(id);
  }
  visit(root);
  requireThat(ordered.size === providers.size, 'provider manifest must contain exactly the selected dependency closure');
  return { root, providers, ordered };
}

function readArtifacts(artifacts, providers) {
  const byId = new Map();
  for (const artifact of array(artifacts, providers.size, 'provider artifacts')) {
    const { id, goalBytes, proofBytes } = record(artifact, ['id', 'goalBytes', 'proofBytes'], 'provider artifact');
    requireThat(providers.has(id) && !byId.has(id), 'provider artifact IDs must match the pinned closure');
    byId.set(id, { goalBytes, proofBytes });
  }
  return byId;
}

function snapshot(bytes, label, budget) {
  requireThat(types.isUint8Array(bytes), `${label} must be supplied as UTF-8 bytes`);
  const length = byteLengthOf.call(bytes);
  requireThat(length <= MAX_WIRE_BYTES && length <= budget.remaining,
    `${label} exceeds the reserved wire budget`, 'RESOURCE_LIMIT');
  const copied = Buffer.alloc(length);
  try {
    copied.set(bytes);
  } catch {
    throw new ProofError('INVALID_INPUT', `${label} could not be copied at its checked size`);
  }
  budget.remaining -= length;
  return copied;
}

function selectionFailure(error) {
  const phase = 'provider_selection';
  if (!(error instanceof ProofError)) {
    return { status: 'internal_fault', code: 'INTERNAL_FAULT', phase, message: 'unexpected provider replay failure' };
  }
  const { code, message } = error;
  let status = 'invalid_input';
  if (code === 'RESOURCE_LIMIT') status = 'resource_limit';
  else if (code === 'UNSUPPORTED_PROVIDER_FORMAT') status = 'unsupported';
  else if (['CYCLIC_PROVIDER', 'STALE_PROVIDER', 'PROVIDER_TARGET_MISMATCH'].includes(code)) status = 'rejected';
  return { status, code, phase, message };
}

/** Replay the pinned provider closure against an independently supplied root goal. */
export function replayProviders(goalBytes, manifest, artifacts, options = {}) {
  try {
    const { maxReplays, maxWireBytes } = readLimits(options);
    const { root, providers, ordered } = readSelection(manifest, maxReplays);
    const files = readArtifacts(artifacts, providers);
    const budget = { remaining: maxWireBytes };
    const target = snapshot(goalBytes, 'external goal', budget);
    requireThat(digest(target) === providers.get(root).goalSha256,
      'root provider belongs to a different external goal', 'PROVIDER_TARGET_MISMATCH');

    const copied = new Map();
    for (const id of ordered) {
      const { goalBytes, proofBytes } = files.get(id);
      const goal = snapshot(goalBytes, `provider ${id} goal`, budget);
      const proof = snapshot(proofBytes, `provider ${id} proof`, budget);
      const { goalSha256, proofSha256 } = providers.get(id);
      requireThat(digest(goal) === goalSha256 && digest(proof) === proofSha256,
        `provider ${id} bytes differ from the selected pins`, 'STALE_PROVIDER');
      copied.set(id, { goal, proof });
    }

    const receipts = [];
    let admission;
    for (const id of ordered) {
      const { goal, proof } = copied.get(id);
      const checked = admitProof(proof, id === root ? target : goal);
      if (checked.status !== 'established') return { ...checked, providerId: id };
      receipts.push(Object.freeze({ providerId: id, goalSha256: checked.goalSha256, proofSha256: checked.proofSha256 }));
      if (id === root) admission = checked;
    }
    return Object.freeze({
      status: 'established', admission, receipts: Object.freeze(receipts), wireBytes: maxWireBytes - budget.remaining,
    });
  } catch (error) {
    return selectionFailure(error);
  }
}
