import { createHash } from 'node:crypto';
import { ProofError, record, requireThat } from '../exact.mjs';

/** Authenticate the same immutable byte snapshot that supplies the mathematical input. */
export function readPinnedSource(source, admission, schema, fields) {
  requireThat(source instanceof Uint8Array, 'source must be bytes');
  requireThat(source.byteLength <= 16_384, 'source exceeds the byte budget', 'RESOURCE_LIMIT');
  const { id, sha256 } = record(admission, ['id', 'sha256'], 'source admission');
  requireThat(typeof id === 'string' && id.length > 0 && id.length <= 256, 'invalid source identity');
  requireThat(typeof sha256 === 'string' && /^[0-9a-f]{64}$/.test(sha256), 'invalid expected source digest');
  const snapshot = Buffer.from(source);
  requireThat(createHash('sha256').update(snapshot).digest('hex') === sha256, 'source digest mismatch');
  let raw, data;
  try {
    raw = new TextDecoder('utf-8', { fatal: true, ignoreBOM: true }).decode(snapshot);
    data = JSON.parse(raw);
  } catch {
    throw new ProofError('INVALID_PROOF', 'source must contain canonical UTF-8 JSON');
  }
  const keys = ['schema', 'id', ...fields];
  record(data, keys, 'authenticated source');
  requireThat(data.schema === schema && data.id === id, 'source identity mismatch');
  const canonical = Object.fromEntries(keys.map(key => [key, data[key]]));
  requireThat(raw === JSON.stringify(canonical), 'source must use the canonical encoding');
  return { data, source: { id, sha256 } };
}
