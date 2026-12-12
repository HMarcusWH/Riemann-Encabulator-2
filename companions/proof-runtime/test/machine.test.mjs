import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';
import { handleMachineRequest, machineResponses, MAX_MACHINE_LINE_BYTES } from '@riemann-encabulator/proof-runtime/machine';
import { admitProof, encodeCanonicalGoal } from '../admission.mjs';
import { encodeProof } from '../verify.mjs';

const fixture = name => JSON.parse(readFileSync(new URL(`../examples/${name}`, import.meta.url), 'utf8'));
const input = fixture('signed-gram.input.json');
const target = fixture('signed-gram.goal.json');
const goal = encodeCanonicalGoal(target);
const plan = { id: 'request-1', command: 'plan', family: 'signed-gram', input, goal };
const encode = value => Buffer.from(JSON.stringify(value), 'utf8');
const request = value => handleMachineRequest(encode(value));

test('plan returns a canonical proof only after its exact external target is admitted', () => {
  const result = request(plan);
  assert.equal(result.status, 'established');
  assert.equal(result.id, plan.id);
  assert.deepEqual(result.statement, target);
  assert.deepEqual(result.assumptionsUsed, []);
  assert.deepEqual(result.openObligations, []);
  const admitted = admitProof(Buffer.from(result.proof), Buffer.from(goal));
  assert.equal(admitted.status, 'established');
  assert.equal(result.proofSha256, admitted.proofSha256);
  assert.equal(result.goalSha256, admitted.goalSha256);
  const replay = request({ id: 'request-2', command: 'admit', proof: result.proof, goal });
  assert.equal(replay.status, 'established');
  assert.equal(replay.proofSha256, result.proofSha256);
  assert.equal(replay.goalSha256, result.goalSha256);
  assert.equal(Object.hasOwn(replay, 'proof'), false);
});

test('plan and admit reject a different caller-owned goal and require canonical goal text', () => {
  const { proof } = request(plan);
  const changedGoal = encodeCanonicalGoal({ ...target, quadraticValue: '-3' });
  const forgeries = [
    { ...plan, goal: changedGoal },
    { id: 'replay', command: 'admit', proof, goal: changedGoal },
  ];
  for (const forged of forgeries) {
    const result = request(forged);
    assert.equal(result.status, 'rejected');
    assert.equal(result.code, 'TARGET_MISMATCH');
    assert.equal(Object.hasOwn(result, 'proof'), false);
    assert.equal(Object.hasOwn(result, 'statement'), false);
  }
  assert.equal(request({ ...plan, goal: JSON.stringify(target) }).status, 'invalid_input');
  assert.equal(request({ id: 'replay', command: 'admit', proof, goal: target }).status, 'invalid_input');
  assert.equal(request({ id: 'replay', command: 'admit', proof }).status, 'invalid_input');
  assert.equal(request({ ...plan, goal: undefined }).status, 'invalid_input');
});

test('machine display and receipt agree and the goal is validated before proof or planning', () => {
  const shown = request({ id:'display', command:'show-goal', goal });
  const planned = request(plan);
  const admit = { id:'replay', command:'admit', goal, proof:planned.proof };
  for (const result of [planned, request(admit)]) {
    assert.equal(result.formula, shown.formula);
    assert.equal(result.goalSha256, shown.goalSha256);
  }
  assert.equal(request({ ...admit, goal:goal + '\n', proof:'' }).phase, 'goal');
  assert.equal(request({ ...plan, goal:goal + '\n', family:'unknown' }).phase, 'goal');
  assert.equal(request({ ...admit, proof:'' }).phase, 'proof');
  const replayed = request(admit);
  assert.equal(replayed.status, 'established');
  assert.notEqual(replayed.statement, planned.statement);
});

test('unsupported, open, rejected, and resource outcomes remain distinct', () => {
  assert.equal(request({ id: 'unsupported', command: 'run-solver' }).code, 'UNSUPPORTED_COMMAND');
  assert.equal(request({ ...plan, family: 'unregistered' }).code, 'UNSUPPORTED_FAMILY');
  assert.equal(request({ ...plan, goal: encodeProof({ type: 'unregistered' }) }).status, 'unsupported');
  const open = request({ ...plan, input: { ...input, right: input.left } });
  assert.equal(open.status, 'open_obligation');
  assert.deepEqual(open.openObligations, [{ kind: 'certificateRequired', family: 'signed-gram' }]);
  assert.deepEqual(open.assumptionsUsed, []);
  assert.equal(Object.hasOwn(open, 'statement'), false);
  const rejected = request({ ...plan, input: { ...input, coefficient: '1/0' } });
  assert.equal(rejected.status, 'rejected');
  const exhausted = {
    objective: Array(24).fill('0'),
    // Two independent rows yield 276 possible primal bases. Every basic
    // point fails the first nonnegative equality before the 256-solve limit.
    constraints: [Array(24).fill('1'), Array.from({ length: 24 }, (_, i) => String(i))],
    rhs: ['-1', '0'],
  };
  const limited = request({ ...plan, family: 'linear-program', input: exhausted,
    goal: encodeCanonicalGoal({ type: 'linearProgramInfeasible', problem: exhausted }) });
  assert.equal(limited.status, 'resource_limit');
  assert.equal(limited.phase, 'planning');
  assert.equal(Object.hasOwn(limited, 'statement'), false);
});

test('request shape excludes assumptions, executable commands, and caller-supplied solver options', () => {
  assert.equal(request({ ...plan, assumptions: [target] }).code, 'INVALID_REQUEST');
  assert.equal(request({ ...plan, options: { systems: 4096 } }).code, 'INVALID_REQUEST');
  assert.equal(request({ ...plan, solver: 'any-program' }).code, 'INVALID_REQUEST');
  assert.equal(handleMachineRequest(plan).status, 'invalid_input');
  assert.equal(handleMachineRequest(Buffer.from([0xff])).code, 'INVALID_UTF8');
});

test('the byte limit uses the intrinsic view length before parsing a request', () => {
  const before = encode(plan);
  const storage = Buffer.alloc(before.length + 2, 0xff);
  before.copy(storage, 1);
  const view = storage.subarray(1, before.length + 1);
  Object.defineProperty(view, 'byteLength', { value: MAX_MACHINE_LINE_BYTES + 1 });
  assert.equal(handleMachineRequest(view).status, 'established');
  const oversized = new Uint8Array(MAX_MACHINE_LINE_BYTES + 1);
  Object.defineProperty(oversized, 'byteLength', { value: 1 });
  assert.equal(handleMachineRequest(oversized).code, 'REQUEST_TOO_LARGE');
});

test('the stream discards an oversized line and keeps following requests in order', async () => {
  async function* chunks() {
    const block = Buffer.alloc(65536, 0x78);
    for (let count = 0; count <= Math.floor(MAX_MACHINE_LINE_BYTES / block.length); count++) yield block;
    const next = encode({ ...plan, id: 'épreuve' });
    const split = next.indexOf(0xc3) + 1;
    yield Buffer.concat([Buffer.from('\n'), next.subarray(0, split)]);
    yield Buffer.concat([next.subarray(split), Buffer.from('\r\n'), encode({ id: 'last', command: 'unsupported' })]);
  }
  const results = [];
  for await (const result of machineResponses(chunks())) results.push(result);
  assert.deepEqual(results.map(result => [result.id, result.status]), [
    [null, 'resource_limit'], ['épreuve', 'established'], ['last', 'unsupported'],
  ]);
  assert.equal(results[0].code, 'REQUEST_TOO_LARGE');
});

test('the CLI emits one NDJSON response per line and continues after failure', () => {
  const cli = fileURLToPath(new URL('../cli.mjs', import.meta.url));
  const planned = request(plan);
  const admitCommand = { id: 'replay', command: 'admit', proof: planned.proof, goal };
  const wire = ['{', JSON.stringify(plan), JSON.stringify(admitCommand)].join('\n');
  const proc = spawnSync(process.execPath, [cli, 'machine'], { input: wire, encoding: 'utf8' });
  assert.equal(proc.status, 0, proc.stderr);
  assert.equal(proc.stderr, '');
  const responses = proc.stdout.trimEnd().split('\n').map(line => JSON.parse(line));
  assert.deepEqual(responses.map(result => [result.id, result.status]), [
    [null, 'invalid_input'], [plan.id, 'established'], ['replay', 'established'],
  ]);
  assert.equal(responses[1].proof, planned.proof);
  assert.equal(responses[2].proofSha256, planned.proofSha256);
});
