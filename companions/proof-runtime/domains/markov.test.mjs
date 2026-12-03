import assert from 'node:assert/strict';
import test from 'node:test';
import {
  markovStep, verifyMarkovConvergence, verifyStationaryDistribution, verifyUniqueStationaryDistribution,
} from './finite.mjs';

const mixing = [['1/2', '1/2'], ['1/4', '3/4']];
const stationary = ['1/3', '2/3'];
const twoCycle = [['0', '1'], ['1', '0']];

const certify = (transition, pi, power, contraction, work) =>
  verifyMarkovConvergence(transition, pi, { power, contraction }, work);

test('checks a stationary distribution and the complete normalized linear system', () => {
  assert.deepEqual(markovStep(stationary, mixing), stationary);
  assert.equal(verifyStationaryDistribution(mixing, stationary), true);
  assert.equal(verifyUniqueStationaryDistribution(mixing, stationary), true);
  assert.equal(verifyStationaryDistribution(mixing, ['1/2', '1/2']), false);
  assert.equal(verifyUniqueStationaryDistribution(mixing, ['1/2', '1/2']), false);
  const identity = [['1', '0'], ['0', '1']];
  assert.equal(verifyStationaryDistribution(identity, ['2/3', '1/3']), true);
  assert.equal(verifyUniqueStationaryDistribution(identity, ['2/3', '1/3']), false);
  assert.equal(certify(identity, ['2/3', '1/3'], 8, '999/1000'), false);
});

test('checks the exact claimed power and accepts equality in its contraction bound', () => {
  assert.equal(certify(mixing, stationary, 1, '1/4'), true);
  assert.equal(certify(mixing, stationary, 1, '1/5'), false);
  assert.equal(certify(mixing, stationary, 2, '1/16'), true);
  assert.equal(certify(mixing, stationary, 2, '1/17'), false);
  assert.equal(certify(mixing, stationary, 3, '1/64'), true);
  assert.equal(certify(mixing, stationary, 3, '1/65'), false);
  assert.equal(certify(mixing, ['1/2', '1/2'], 3, '1/64'), false);
});

test('a later power can certify convergence when one-step supports are disjoint', () => {
  const p = [
    ['1/2', '1/2', '0', '0'],
    ['0', '1/2', '1/2', '0'],
    ['0', '0', '1/2', '1/2'],
    ['1/2', '0', '0', '1/2'],
  ];
  const pi = Array(4).fill('1/4');
  assert.equal(certify(p, pi, 1, '999/1000'), false);
  assert.equal(certify(p, pi, 2, '1/2'), true);
  assert.equal(certify(p, pi, 2, '49/100'), false);
  assert.equal(certify(p, pi, 3, '1/2'), true);
});

test('periodicity allows unique stationarity but prevents a strict contraction certificate', () => {
  const pi = ['1/2', '1/2'];
  assert.equal(verifyStationaryDistribution(twoCycle, pi), true);
  assert.equal(verifyUniqueStationaryDistribution(twoCycle, pi), true);
  for (const power of [1, 2, 4, 17, 63, 64]) {
    assert.equal(certify(twoCycle, pi, power, '999/1000'), false);
  }
});

test('strict contraction can also hold without a positive transition power', () => {
  const absorbing = [['1', '0'], ['1/2', '1/2']];
  assert.equal(verifyUniqueStationaryDistribution(absorbing, ['1', '0']), true);
  assert.equal(certify(absorbing, ['1', '0'], 3, '1/8'), true);
  assert.equal(certify(absorbing, ['1', '0'], 3, '0'), false);
  assert.equal(certify([stationary, stationary], stationary, 1, '0'), true);
  assert.equal(verifyUniqueStationaryDistribution([['1']], ['1']), true);
  assert.equal(certify([['1']], ['1'], 64, '0'), true);
});

test('rejects malformed probability rows, laws and certificate records', () => {
  for (const p of [
    [],
    [mixing[0], ['1']],
    [mixing[0], ['-1/4', '5/4']],
    [mixing[0], ['1/2', '1/4']],
    [mixing[0], ['2/4', '1/2']],
    [mixing[0], Array(2)],
  ]) {
    assert.throws(() => verifyStationaryDistribution(p, ['1', '0']), { code: 'INVALID_PROOF' });
  }
  assert.throws(() => verifyStationaryDistribution(mixing, ['1/3', '1/3']), { code: 'INVALID_PROOF' });
  assert.throws(() => verifyStationaryDistribution(mixing, ['-1', '2']), { code: 'INVALID_PROOF' });
  assert.throws(() => verifyMarkovConvergence(mixing, stationary, { power: 1 }), { code: 'INVALID_PROOF' });
  assert.throws(() => verifyMarkovConvergence(mixing, stationary,
    { power: 1, contraction: '1/4', matrix: mixing }), { code: 'INVALID_PROOF' });
  assert.throws(() => certify(mixing, stationary, 0, '1/4'), { code: 'INVALID_PROOF' });
  assert.throws(() => certify(mixing, stationary, 1, '1'), { code: 'INVALID_PROOF' });
  assert.throws(() => certify(mixing, stationary, 1, '-1/4'), { code: 'INVALID_PROOF' });
});

test('reads indexed transition rows and law data even with an overridden map', () => {
  const p = twoCycle.map(row => row.slice());
  p.map = callback => mixing.map(callback);
  assert.equal(certify(p, ['1/2', '1/2'], 1, '1/4'), false);
  const wrongLaw = ['0', '1'];
  wrongLaw.map = callback => stationary.map(callback);
  assert.equal(verifyStationaryDistribution(mixing, wrongLaw), false);
  const badRow = ['0', '0'];
  badRow.map = callback => mixing[0].map(callback);
  assert.throws(() => verifyStationaryDistribution([badRow, mixing[1]], stationary), { code: 'INVALID_PROOF' });
});

test('enforces explicit work, state and power limits', () => {
  assert.throws(() => verifyStationaryDistribution(mixing, stationary, 0), { code: 'RESOURCE_LIMIT' });
  assert.throws(() => verifyUniqueStationaryDistribution(mixing, stationary, 20), { code: 'RESOURCE_LIMIT' });
  assert.throws(() => certify(mixing, stationary, 2, '1/4', 20), { code: 'RESOURCE_LIMIT' });
  assert.throws(() => verifyStationaryDistribution(Array(25), []), { code: 'RESOURCE_LIMIT' });
  assert.throws(() => certify(mixing, stationary, 65, '1/4'), { code: 'RESOURCE_LIMIT' });
  assert.throws(() => certify(mixing, stationary, 1, '1/4', 1_000_001), { code: 'INVALID_PROOF' });
  const denominator = 4n ** 64n;
  assert.equal(certify(mixing, stationary, 64, `1/${denominator}`), true);
  assert.equal(certify(mixing, stationary, 64, `1/${2n * denominator}`), false);
});
