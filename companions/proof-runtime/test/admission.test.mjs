import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import {
  admitProof, checkScalarImport, encodeCanonicalGoal, parseCanonicalGoal, prepareCanonicalGoal,
} from '../admission.mjs';
import { planProof, planQuadratic } from '../planner.mjs';
import { FORMAT, MAX_WIRE_BYTES, encodeProof, verifyProof } from '../verify.mjs';

const readExample = (family, role) =>
  JSON.parse(readFileSync(new URL(`../examples/${family}.${role}.json`, import.meta.url), 'utf8'));
const wireProof = proof => Buffer.from(encodeProof(proof), 'utf8');
const wireGoal = goal => Buffer.from(encodeCanonicalGoal(goal), 'utf8');
const hash = data => createHash('sha256').update(data).digest('hex');

function example(family) {
  return {
    proof: planProof(family, readExample(family, 'input')),
    goal: readExample(family, 'goal'),
  };
}

test('all four proof-v1 family encodings admit a separately authored typed goal', () => {
  for (const family of ['affine-quadratic', 'positive-definite', 'signed-gram', 'spectral-core-shift']) {
    const { proof, goal } = example(family);
    const proofBytes = wireProof(proof);
    const goalBytes = wireGoal(goal);
    assert.deepEqual(parseCanonicalGoal(goalBytes), goal);
    const accepted = admitProof(proofBytes, goalBytes);
    assert.deepEqual(accepted, {
      status: 'established', format: FORMAT, statement: goal,
      proofSha256: hash(proofBytes), goalSha256: hash(goalBytes),
    });
    assert(Object.isFrozen(accepted.statement));
    assert(Object.isFrozen(accepted.statement.matrix ?? accepted.statement.problem.hessian));
  }
});

test('admission requires external byte input even though legacy replay can inspect a proof alone', () => {
  const { proof, goal } = example('positive-definite');
  const proofBytes = wireProof(proof);
  assert.deepEqual(verifyProof(proof), goal);
  for (const received of [undefined, goal, encodeCanonicalGoal(goal)]) {
    const result = admitProof(proofBytes, received);
    assert.equal(result.phase, 'goal');
    assert.equal(result.status, 'invalid_input');
    assert.equal(result.code, 'INVALID_INPUT');
  }
});

test('a prepared goal owns immutable bytes and replays every proof independently', () => {
  const { proof, goal } = example('signed-gram');
  const target = wireGoal(goal);
  const candidate = wireProof(proof);
  const expected = admitProof(candidate, target);
  const prepared = prepareCanonicalGoal(target);
  target.fill(0);
  assert.throws(() => prepareCanonicalGoal(target), { code: 'INVALID_PROOF' });
  assert.throws(() => { prepared.statement.matrix[0][0] = '1'; }, TypeError);
  assert.throws(() => { prepared.goalSha256 = '0'.repeat(64); }, TypeError);
  assert.deepEqual(prepared.admit(candidate), expected);
  const replay = prepared.admit.call({ statement: {} }, candidate);
  assert.deepEqual(replay, expected);
  assert.notEqual(replay.statement, prepared.statement);
  candidate.fill(0);
  const invalid = prepared.admit(candidate);
  assert.equal(invalid.phase, 'proof');
  assert.equal(invalid.status, 'invalid_input');
  assert.equal(prepared.admit(wireProof(example('positive-definite').proof)).code, 'TARGET_MISMATCH');
});

test('separately authored same-shape goal substitution fails after the candidate conclusion is replayed', () => {
  const { proof, goal } = example('affine-quadratic');
  const substituted = { ...goal, problem: { ...goal.problem, rhs: ['2', '4'] } };
  const result = admitProof(wireProof(proof), wireGoal(substituted));
  assert.equal(result.phase, 'replay');
  assert.equal(result.status, 'rejected');
  assert.equal(result.code, 'TARGET_MISMATCH');
  assert.equal(Object.hasOwn(result, 'statement'), false);

  proof.statement.value = '1';
  const falseClaim = admitProof(wireProof(proof), wireGoal(goal));
  assert.equal(falseClaim.status, 'rejected');
  assert.equal(falseClaim.code, 'INVALID_PROOF');
});

test('goal bytes reject noncanonical JSON, forged shape, and invalid UTF-8 before proof replay', () => {
  const { proof, goal } = example('signed-gram');
  const proofBytes = wireProof(proof);
  const canonical = wireGoal(goal).toString('utf8');
  const duplicate = canonical.replace('  "type":', '  "type": "shadow",\n  "type":');
  const forgedShape = encodeProof({ ...goal, matrix: [['0', '1'], ['2', '0']] });
  const conditional = encodeProof({ ...goal, assumptions: [] });
  for (const text of [JSON.stringify(goal), duplicate, forgedShape, conditional, `\uFEFF${canonical}`]) {
    const result = admitProof(proofBytes, Buffer.from(text));
    assert.equal(result.status, 'invalid_input');
    assert.equal(result.phase, 'goal');
  }
  const invalidUtf8 = admitProof(proofBytes, Uint8Array.from([0xc3, 0x28]));
  assert.equal(invalidUtf8.status, 'invalid_input');
  assert.equal(invalidUtf8.code, 'INVALID_UTF8');
});

test('wire limits and unsupported types have typed outcomes', () => {
  const { proof, goal } = example('positive-definite');
  const proofBytes = wireProof(proof);
  const goalBytes = wireGoal(goal);
  assert.equal(admitProof(proofBytes, Buffer.alloc(MAX_WIRE_BYTES + 1)).status, 'resource_limit');
  const hugeProof = admitProof(Buffer.alloc(MAX_WIRE_BYTES + 1), goalBytes);
  assert.equal(hugeProof.status, 'resource_limit');
  assert.equal(hugeProof.phase, 'proof');
  assert.equal(admitProof(wireProof({ ...proof, format: 'future-proof' }), goalBytes).code, 'UNSUPPORTED_PROOF_FORMAT');
  const unknownGoal = admitProof(proofBytes, Buffer.from(encodeProof({ type: 'future-proposition' })));
  assert.equal(unknownGoal.status, 'unsupported');
  assert.equal(unknownGoal.code, 'UNSUPPORTED_GOAL');
});

test('wire limits and digests use a byte view’s intrinsic length and exact range', () => {
  const { proof, goal } = example('positive-definite');
  const expected = wireGoal(goal);
  const padded = Buffer.concat([Buffer.from('x'), expected, Buffer.from('y')]);
  const view = padded.subarray(1, padded.length - 1);
  Object.defineProperty(view, 'byteLength', { value: MAX_WIRE_BYTES + 1 });
  const result = admitProof(wireProof(proof), view);
  assert.equal(result.status, 'established');
  assert.equal(result.goalSha256, hash(expected));

  const huge = Buffer.alloc(MAX_WIRE_BYTES + 1);
  Object.defineProperty(huge, 'byteLength', { value: 1 });
  assert.equal(admitProof(wireProof(proof), huge).code, 'RESOURCE_LIMIT');
});

test('a valid wide exact quadratic result remains established and has a typed literal-import refusal', () => {
  const n = '9'.repeat(256);
  const input = { hessian: [[n]], linear: ['0'], constraints: [['1']], rhs: [n] };
  const exact = `${BigInt(n) ** 3n}/2`;
  const proof = planQuadratic(input);
  const goal = { type: 'uniqueGlobalMinimum', problem: input, point: [n], value: exact };
  const result = admitProof(wireProof(proof), wireGoal(goal));
  assert.equal(result.status, 'established');
  assert.equal(result.statement.value, exact);
  assert.equal(exact.split('/')[0].length, 768);
  assert.equal(checkScalarImport(exact).status, 'resource_limit');
  assert.equal(checkScalarImport(exact).code, 'SCALAR_IMPORT_LIMIT');
  assert.deepEqual(checkScalarImport(n), { status: 'importable', value: n });
});

test('result scalar checks preserve strict work bounds and distinguish malformed literals', () => {
  const limit = 1n << 16_384n;
  assert.equal(checkScalarImport(String(limit)).code, 'RESOURCE_LIMIT');
  assert.equal(checkScalarImport(String(limit - 1n)).code, 'SCALAR_IMPORT_LIMIT');
  for (const value of ['1/1', '2/2', '1/-2', '0/3', '-0', '0/0', '+1', 42]) {
    assert.equal(checkScalarImport(value).status, 'invalid_input');
  }
  assert.deepEqual(checkScalarImport('-3/7'), { status: 'importable', value: '-3/7' });
});
