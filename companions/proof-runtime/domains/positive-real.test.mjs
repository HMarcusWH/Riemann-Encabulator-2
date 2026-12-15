import assert from 'node:assert/strict';
import test from 'node:test';
import { admitPositiveRealOptimum, admitProof, positiveRealPolicy } from '../admission.mjs';
import { planPositiveRealOptimum, positiveRealGoal } from '../planner.mjs';
import { encodeProof, verifyPositiveRealOptimum, verifyProof } from '../verify.mjs';
import { boundPositiveRealFilter, checkPositiveRealFilter } from './positive-real.mjs';

const bytes = x => Buffer.from(encodeProof(x));
const policy = positiveRealPolicy();
const problem = { kind: 'positiveRealHingeV1', rows: 2, columns: 2, rowMajor: ['2', '1', '-2', '1'], signs: ['-1', '1'] };
const witness = { a: ['1', '-1'], sign: '1', boundary: 'l1', lower: [
  { sign: '-1', box: [[1, '1']] }, { sign: '1', box: [[0, '1']] },
], value: '1' };
const goal = { type: 'positiveRealFilterOptimum', value: '1',
  problemSha256: '47cd74f5023c28b8b23cc49a2b638c63d58c5cf6ba00239d5e3b49a5e3d76143' };
const proof = planPositiveRealOptimum(problem, witness);
const admit = (candidate, p = policy, target = goal) => admitPositiveRealOptimum(bytes(target), bytes(candidate), p);

test('filter optimum requires an independent target and explicit closed policy', () => {
  assert.deepEqual(positiveRealGoal(problem, '1'), goal);
  assert.throws(() => verifyProof(proof, goal), /unknown rule/);
  assert.equal(admitProof(bytes(proof), bytes(goal)).status, 'unsupported');
  assert.equal(admitPositiveRealOptimum(bytes(goal), bytes(proof)).status, 'invalid_input');
  assert.equal(admit(proof, { ...policy, allowedRules: policy.allowedRules.slice(0, 1) }).status, 'rejected');
  assert.equal(admit(proof, { ...policy, allowedRules: [...policy.allowedRules, 'unknown'] }).status, 'unsupported');
  assert.equal(admit(proof, { ...policy, allowedAssumptions: ['conditional'] }).status, 'unsupported');
  const result = admit(proof);
  assert.equal(result.status, 'established');
  assert.deepEqual(result.statement, goal);
  assert.equal(result.work, 47);
  assert.equal(admit(proof, policy, { ...goal, value: '2' }).code, 'TARGET_MISMATCH');
  const swapped = positiveRealGoal({ ...problem, rowMajor: ['-2', '1', '2', '1'] }, '1');
  assert.equal(admit(proof, policy, swapped).code, 'TARGET_MISMATCH');
  const duplicate = bytes(proof).toString().replace('"rows": 2,', '"rows": 2, "rows": 2,');
  assert.equal(admitPositiveRealOptimum(bytes(goal), Buffer.from(duplicate), policy).status, 'invalid_input');
  assert.equal(admitPositiveRealOptimum(bytes(goal), Buffer.from([255]), policy).status, 'invalid_input');
});

test('filter certificate supports either winner, ties, singular PSD and a restricted sign set', () => {
  for (const [r, s, t, sign, q] of [[5, 9, 2, '1', '3'], [11, 6, 2, '-1', '4'], [2, 2, 1, '-1', '1']]) {
    const p = { ...problem, rowMajor: [r, t, -s, t].map(String) };
    const w = { ...witness, a: ['1', String(-Number(sign))], value: q, sign };
    assert.equal(checkPositiveRealFilter(p, w).upper, q);
    const packet = planPositiveRealOptimum(p, w);
    const target = positiveRealGoal(p, q);
    assert.deepEqual(verifyPositiveRealOptimum(packet, target, policy).statement, target);
  }
  const p = { ...problem, signs: ['1'] };
  const w = { ...witness, lower: witness.lower.slice(1) };
  assert.equal(checkPositiveRealFilter(p, w).status, 'established');
  assert.throws(() => checkPositiveRealFilter(problem, w), /missing/);
  assert.equal(boundPositiveRealFilter(problem, w).lower, null);
  const gap = boundPositiveRealFilter(problem, { ...witness, value: '1/2' });
  assert.equal(gap.status, 'open');
  assert.equal(gap.lower, '1/2');
  assert.equal(gap.upper, '1');
  const cross = { ...p, rows: 1, rowMajor: ['1', '1'] };
  assert.throws(() => checkPositiveRealFilter(cross, { ...w, a: ['1', '0'] }), /zero pivot/);
});

test('filter replay rejects malformed graph, signs, sparse indices, scalars and false claims', () => {
  for (const [status, mutate] of [
    ['invalid_input', p => { p.signs[0] = -1; }],
    ['invalid_input', p => { p.signs.reverse(); }],
    ['invalid_input', p => { p.rows = '2'; }],
    ['invalid_input', p => { p.extra = 0; }],
    ['invalid_input', p => { p.rowMajor[0] = '4/2'; }],
    ['invalid_input', (_, w) => { w.sign = 1; }],
    ['invalid_input', (_, w) => { w.lower[0].box.push([1, '1']); }],
    ['invalid_input', (_, w) => { w.lower[0].box[0][0] = 2; }],
    ['invalid_input', (_, w) => { w.lower[0].sign = -1; }],
    ['invalid_input', (_, w, doc) => { doc.steps[0].id = doc.steps[1].id; }],
    ['invalid_input', (_, w, doc) => { doc.steps.push({ ...doc.steps[0], id: 'unused' }); }],
    ['rejected', (_, w) => { w.a[0] = '0'; }],
    ['rejected', (_, w) => { w.a[1] = '2'; }],
    ['rejected', (_, w) => { w.lower.pop(); }],
    ['rejected', (_, w) => { w.lower.reverse(); }],
    ['rejected', (_, w) => { w.lower[0].box[0][1] = '0'; }],
    ['rejected', (_, w) => { w.lower[0].box = []; }],
    ['rejected', (_, w) => { w.lower[1].box = []; }],
    ['rejected', (_, w) => { w.value = '2'; }],
    ['rejected', (_, w, doc) => { doc.statement.value = '2'; }],
    ['unsupported', (_, w) => { w.boundary = 'sampled'; }],
  ]) {
    const bad = structuredClone(proof);
    mutate(bad.steps[0].witness, bad.steps[1].witness, bad);
    assert.equal(admit(bad).status, status, String(mutate));
  }
});

test('Chebyshev proof covers an entire interval and stops at unresolved zeros', () => {
  const p = { ...problem, rows: 1, columns: 3, rowMajor: ['0', '0', '0'] };
  const w = { ...witness, a: ['1', '1', '1/2'], value: '0', boundary: 'chebyshev',
    lower: p.signs.map(sign => ({ sign, box: [] })) };
  assert.equal(checkPositiveRealFilter(p, w).status, 'established');
  assert.throws(() => checkPositiveRealFilter(p, { ...w, boundary: 'l1' }), /l1/);
  assert.throws(() => checkPositiveRealFilter(p, { ...w, a: ['1', '0', '2'] }), /negative real/);
  assert.throws(() => checkPositiveRealFilter(p, { ...w, a: ['1', '0', '1'] }), { code: 'RESOURCE_LIMIT' });
});

test('filter limits cover the whole proof and final row of a 4096-row collection', () => {
  assert.equal(admit(proof, positiveRealPolicy({ maxWork: 47 })).status, 'established');
  for (const limits of [{ maxWork: 46 }, { maxDimension: 1 }, { maxWireBytes: bytes(proof).length - 1 },
    { maxSteps: 1 }, { maxDepth: 3 }, { maxNodes: 10 }, { maxComponentBits: 1 }]) {
    assert.equal(admit(proof, positiveRealPolicy(limits)).status, 'resource_limit');
  }
  assert.throws(() => positiveRealPolicy({ maxSteps: 65 }), /invalid filter limit/);
  const p = { ...problem, rows: 4096, rowMajor: ['2', '1', ...Array(4094 * 2).fill('0'), '-2', '1'] };
  const w = structuredClone(witness);
  w.lower[0].box[0][0] = 4095;
  const packet = planPositiveRealOptimum(p, w);
  const target = positiveRealGoal(p, '1');
  const result = admit(packet, policy, target);
  assert.equal(result.status, 'established');
  assert.equal(admit(packet, positiveRealPolicy({ maxWork: result.work - 1 }), target).status, 'resource_limit');
  packet.steps[0].witness.rowMajor[8190] = '0';
  assert.equal(admit(packet, policy, target).status, 'rejected');
  assert.throws(() => checkPositiveRealFilter({ ...p, rows: 4097 }, w), { code: 'RESOURCE_LIMIT' });
});
