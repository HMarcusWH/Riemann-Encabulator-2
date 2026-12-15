import test from 'node:test';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { encodeProof } from '../verify.mjs';
import {
  admitProof, admitPositiveRealBounds, admitPositiveRealOptimum,
  positiveRealBoundsPolicy, positiveRealPolicy,
} from '../admission.mjs';

const wire = x => Buffer.from(encodeProof(x));
const policy = positiveRealBoundsPolicy();
function envelope(input, witness) {
  const goal = {
    type: 'positiveRealFilterBoundsV1',
    problemSha256: createHash('sha256').update(wire(input)).digest('hex'),
    lower: witness.value, upper: witness.upper,
  };
  return {
    format: 'riemann-encabulator/proof-v1', conclusion: 'Q', statement: goal,
    steps: [
      { id: 'P', rule: 'positiveRealFilterProblem', premises: [], witness: input },
      { id: 'Q', rule: goal.type, premises: ['P'], witness },
    ],
  };
}
const boundary = (residual, opts = {}) => ({
  kind: 'bernsteinV1', left: 0, right: 0, square: ['1'], residual, tree: '0', ...opts,
});
const strict = envelope({
  kind: 'positiveRealHingeV1', rows: 2, columns: 2, signs: ['-1', '1'], rowMajor: ['2', '1', '-2', '1'],
}, {
  a: ['1', '0'], sign: '1', value: '1', upper: '2', boundary: boundary(['1', '0'], { tree: '100' }),
  lower: [
    { sign: '-1', box: [[1, '1']], contacts: [['-1', '1']], value: '1' },
    { sign: '1', box: [[0, '1']], contacts: [['1', '1']], value: '1' },
  ],
});
const admit = (proof, settings = policy, goal = proof.statement) =>
  admitPositiveRealBounds(wire(goal), wire(proof), settings);
const zero = (a, b) => envelope({
  kind: 'positiveRealHingeV1', rows: 1, columns: a.length, signs: ['1'], rowMajor: a.map(() => '0'),
}, { a, sign: '1', value: '0', upper: '0', boundary: b,
  lower: [{ sign: '1', box: [], contacts: [], value: '0' }] });

test('an interval is a standalone opt-in conclusion with exact endpoints', () => {
  const result = admit(strict);
  assert.equal(result.status, 'established');
  assert.deepEqual(result.statement, strict.statement);
  assert.equal(result.work, 87);
  assert.equal(admit(strict, positiveRealBoundsPolicy({ maxWork: 86 })).status, 'resource_limit');
  assert.equal(admit(strict, positiveRealPolicy()).status, 'rejected');
  assert.notEqual(admitProof(wire(strict), wire(strict.statement)).status, 'established');
  assert.notEqual(admitPositiveRealOptimum(wire(strict.statement), wire(strict), policy).status, 'established');
  assert.equal(admit(strict, policy, { ...strict.statement, upper: '1' }).status, 'rejected');
});

test('factor identities certify both endpoint roots and an interior double root', () => {
  for (const packet of [
    zero(['1', '-1'], boundary(['1'], { right: 1 })),
    zero(['1', '1'], boundary(['1'], { left: 1 })),
    zero(['1', '0', '1'], boundary(['2'], { square: ['0', '1'] })),
    zero(['1', '0', '1'], boundary(['0', '0', '2'], { tree: '100' })),
  ]) assert.equal(admit(packet).status, 'established');
  assert.equal(admit(zero(['1', '0', '1'], boundary(['0', '0', '2']))).status, 'rejected');
  assert.equal(admit(zero(['1', '1'], boundary(['1', '1'])),
    positiveRealBoundsPolicy({ maxComponentBits: 1 })).status, 'resource_limit');
});

test('invalid support, factors, claims and missing or surplus leaves fail closed', () => {
  for (const mutate of [
    w => { w.upper = '1'; }, w => { w.value = '2'; }, w => { w.lower.pop(); }, w => { w.lower.reverse(); },
    w => { w.lower[0].value = '0'; }, w => { w.lower[0].box[0][1] = '2'; },
    w => { w.lower[0].contacts[0][0] = '2'; }, w => { w.lower[1].contacts[0][1] = '-1'; },
    w => { w.lower[0].contacts = [['-1', '1/2'], ['-1', '1/2']]; },
    w => { w.boundary.left = '1'; }, w => { w.boundary.square = ['0']; },
    w => { w.boundary.residual = ['1', '1']; }, w => { w.boundary.kind = 'grid'; },
    w => { w.a = ['1', '1/2']; }, w => { w.extra = 1; },
    ...['', '10', '1000', 'x', '1'.repeat(31) + '0'.repeat(32), '0'.repeat(4096)]
      .map(tree => w => { w.boundary.tree = tree; }),
  ]) {
    const packet = structuredClone(strict);
    mutate(packet.steps[1].witness);
    assert.notEqual(admit(packet).status, 'established', String(mutate));
  }
});
