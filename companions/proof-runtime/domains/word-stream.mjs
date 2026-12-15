// The descriptor binds data identity. Only the caller supplies the file location.
import { createHash } from 'node:crypto';
import { closeSync, fstatSync, openSync, readSync, statSync } from 'node:fs';
import { readRational, record, requireThat } from '../exact.mjs';

const MAX_LINE = 515;
const MAX_SIZE = 64 * 1024 * 1024;
const MAX_CELLS = 32768;
const MAX_CACHED_WEIGHTS = 256;

export function streamLayout(spec,count,slots,n) {
  const {encoding,order,bytes,sha256} =
    record(spec,['encoding','order','count','bytes','sha256'],'weight stream');
  requireThat(encoding === 'rational-lines-v1' && order === 'lexicographic', 'unknown weight stream');
  requireThat(spec.count === count && Number.isSafeInteger(bytes) && bytes >= 2*count &&
    bytes <= Math.min(MAX_SIZE,MAX_LINE*count), 'invalid weight count or size');
  requireThat(typeof sha256 === 'string' && /^[a-f0-9]{64}$/.test(sha256), 'invalid weight digest');
  let p = 1, cost = Infinity, split, size;
  for (const [t,mask] of slots.entries()) {
    p *= mask.length;
    const s = count/p;
    if (s*n <= MAX_CELLS && (p+s < cost || (p+s === cost && s < size))) {
      split = t+1;
      size = s;
      cost = p+s;
    }
  }
  return {split,size,count,bytes,sha256};
}

// Hash exactly the consumed bytes. A canonical record is an ASCII rational and LF.
// Latin-1 keeps bytes above 127 visible to the strict rational parser.
export function readStream(spec,path,charge,consume) {
  requireThat(typeof path === 'string' && statSync(path).isFile(), 'expected a regular weightsFile');
  const fd = openSync(path,'r');
  try {
    const info = fstatSync(fd);
    requireThat(info.isFile() && info.size === spec.bytes,'weight file size mismatch');
    const buf = Buffer.alloc(65536);
    const digest = createHash('sha256');
    // Reuse only exact, previously validated spellings within this one pass.
    // Every record is still read, hashed and charged, including cache hits.
    const weights = new Map();
    let chunk;
    let pos = 0, end = 0, size = 0, seen = 0;
    function next() {
      charge(1);
      requireThat(++seen <= spec.count,'unexpected weight');
      let line = '';
      for (;;) {
        if (pos === end) {
          pos = 0;
          end = readSync(fd,buf,0,Math.min(buf.length,spec.bytes-size),null);
          requireThat(end > 0,'missing weight record or final LF');
          chunk = buf.subarray(0,end);
          digest.update(chunk);
          size += end;
        }
        // Search only the initialized segment, with no copy of prior records.
        const lf = chunk.indexOf(10,pos);
        const stop = lf < 0 ? end : lf;
        requireThat(line.length+stop-pos < MAX_LINE,'weight record too long');
        line += buf.toString('latin1',pos,stop);
        pos = stop;
        if (lf >= 0) {
          pos++;
          charge(Math.floor((line.length+1)/64));
          const cached = weights.get(line);
          if (cached !== undefined) return cached;
          const weight = readRational(line,'stream weight');
          if (weights.size < MAX_CACHED_WEIGHTS) weights.set(line,Object.freeze(weight));
          return weight;
        }
      }
    }
    consume(next);
    requireThat(seen === spec.count && pos === end && size === spec.bytes &&
      readSync(fd,buf,0,1,null) === 0, 'weight coverage or trailing bytes');
    requireThat(digest.digest('hex') === spec.sha256,'weight file digest mismatch');
  } finally {
    closeSync(fd);
  }
}
