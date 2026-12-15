// Run from a fresh prefix with only the packed runtime installed.
import assert from 'node:assert/strict';
import { readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { createHash } from 'node:crypto';
import { encodeProof } from '@riemann-encabulator/proof-runtime';
import { planProof } from '@riemann-encabulator/proof-runtime/planner';
import { admitProof, admitPositiveRealOptimum, positiveRealPolicy, admitPositiveRealBounds, positiveRealBoundsPolicy } from '@riemann-encabulator/proof-runtime/admission';
import { signedPrefixProblem } from '@riemann-encabulator/proof-runtime/domains/signed-prefix';
import { evaluateWordSum, verifyWordSum } from '@riemann-encabulator/proof-runtime/domains/word-compression';
const [mode, dir] = process.argv.slice(2);
const read = name => readFileSync(join(dir, name));
const wire = data => Buffer.from(encodeProof(data));
const digest = data => createHash('sha256').update(data).digest('hex');
const rows = [];
if (mode === 'filters') {
  const cells = JSON.parse(read('source.json'));
  for (let h = 16; h <= cells.length; h *= 2) {
    const target = read(h + '.goal.json');
    const packet = read(h + '.proof.json');
    const proof = JSON.parse(packet);
    const input = signedPrefixProblem(cells.slice(0, h));
    assert.deepEqual(input, proof.steps[0].witness);
    assert.equal(digest(wire(input)), JSON.parse(target).problemSha256);
    const policy = positiveRealPolicy();
    const result = admitPositiveRealOptimum(target, packet, policy);
    assert.equal(result.status, 'established', JSON.stringify(result));
    assert.deepEqual(result.statement, JSON.parse(target));
    assert.equal(result.goalSha256, digest(target));
    assert.equal(result.proofSha256, digest(packet));
    assert.notEqual(admitProof(packet, target).status, 'established');
    const wrong = wire({ ...result.statement, value: '0' });
    assert.equal(admitPositiveRealOptimum(wrong, packet, policy).status, 'rejected');
    for (const sign of [0, 1]) {
      const bad = JSON.parse(packet);
      bad.steps[1].witness.lower[sign].box = [];
      assert.equal(admitPositiveRealOptimum(target, wire(bad), policy).status, 'rejected');
    }
    rows.push({ rows: h, goalSha256: digest(target), proofSha256: digest(packet), work: result.work });
  }
} else if (mode === 'words') {
  const goal = JSON.parse(read('words.json'));
  const supplied = JSON.parse(read('words.proof')).proof.certificate;
  assert.equal(verifyWordSum(goal, supplied), true);
  const { route, words, terms, prefixes, value } = evaluateWordSum(goal);
  assert.equal(route, 'slot_sum_words');
  assert.equal(words, 2**20);
  assert.equal(terms, 40);
  assert.deepEqual({ prefixes, value }, supplied);
  supplied.prefixes[0][0] = '0';
  assert.equal(verifyWordSum(goal, supplied), false);
  console.log(JSON.stringify({ prefixes, value }));
} else if (mode === 'stream' || mode === 'train') {
  const goal = JSON.parse(read(mode + '.json'));
  const opts = { work: mode === 'stream' ? 10_000_000 : 1_000_000 };
  if (mode === 'stream') opts.weightsFile = join(dir, 'weights.txt');
  const proof = JSON.parse(read(mode + '.proof')).proof;
  assert.equal(verifyWordSum(goal, proof.certificate, opts), true);
  const { route, statePrefixes, value, split, words } = evaluateWordSum(goal, opts);
  assert.equal(route, mode === 'train' ? 'state_sum_words' : 'stream_sum_words');
  assert.equal(route, proof.rule);
  assert.equal(words, 2 ** 20);
  console.log(JSON.stringify({ statePrefixes, split, value }));
} else if (mode === 'panel') {
  for (const id of JSON.parse(read('panel-index.json'))) {
    const target = read(id + '.goal'), packet = read(id + '.packet');
    const goal = JSON.parse(target);
    const interval = goal.type === 'positiveRealFilterBoundsV1';
    const admit = interval ? admitPositiveRealBounds : admitPositiveRealOptimum;
    const policy = interval ? positiveRealBoundsPolicy() : positiveRealPolicy();
    const result = admit(target, packet, policy);
    assert.equal(result.status, 'established', id + ' ' + JSON.stringify(result));
    assert.deepEqual(result.statement, goal);
    assert.notEqual(admitProof(packet, target).status, 'established');
    const select = interval ? positiveRealBoundsPolicy : positiveRealPolicy;
    assert.equal(admit(target, packet, select({ maxWork: result.work })).status, 'established');
    assert.equal(admit(target, packet, select({ maxWork: result.work - 1 })).status, 'resource_limit');
    const bad = JSON.parse(packet);
    bad.steps[1].witness.lower.pop();
    assert.equal(admit(target, wire(bad), policy).status, 'rejected');
    rows.push({ id, work: result.work, proofSha256: digest(packet), goalSha256: digest(target) });
  }
} else if (mode === 'discovered') {
  for (const id of ['23', '37', '29', 'multitie']) {
    const prefix = 'fresh-' + id;
    const goal = read(prefix + '.goal');
    const proof = read(prefix + '.packet');
    const { dimension, ...problem } = JSON.parse(read(prefix + '.input'));
    assert.equal(dimension, problem.columns);
    assert.deepEqual(JSON.parse(proof).steps[0].witness, problem);
    const policy = positiveRealPolicy();
    const accepted = admitPositiveRealOptimum(goal, proof, policy);
    assert.equal(accepted.status, 'established');
    assert.equal(admitPositiveRealOptimum(read(prefix + '.wrong'), proof, policy).status, 'rejected');
    assert.notEqual(admitProof(proof, goal).status, 'established');
    rows.push({ goalSha256: digest(goal), proofSha256: digest(proof),
      value: accepted.statement.value, work: accepted.work });
  }
} else if (mode === 'lp') {
  for (const goal of JSON.parse(read('goals.json'))) {
    const target = wire(goal);
    const proof = planProof('linear-program', goal.problem);
    const packet = wire(proof);
    const result = admitProof(packet, target);
    assert.equal(result.status, 'established', JSON.stringify(result));
    assert.deepEqual(result.statement, goal);
    const wrong = wire({ ...goal, value: '999' });
    assert.equal(admitProof(packet, wrong).code, 'TARGET_MISMATCH');
    const bad = JSON.parse(packet);
    bad.steps.at(-1).witness.primal[0] = '2';
    assert.equal(admitProof(wire(bad), target).status, 'rejected');
    rows.push(proof);
  }
  writeFileSync(join(dir, 'proofs.json'), JSON.stringify(rows));
} else {
  throw Error('unknown replay mode');
}
if (!['words', 'stream', 'train'].includes(mode)) {
  assert.ok(rows.length);
  console.log(JSON.stringify({ count: rows.length, filters: mode === 'lp' ? [] : rows }));
}
