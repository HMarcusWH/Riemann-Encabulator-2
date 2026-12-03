import assert from 'node:assert/strict';
import test from 'node:test';
import { conditionDistribution, finiteMoments, jointMarginals, markovAbsorption, verifyMarkovAbsorption } from './finite.mjs';

test('target probability and time to either boundary in a chain with a loop', () => {
  const P = [['1/2','1/4','1/4'], ['0','1','0'], ['0','0','1']];
  const kinds = ['transient','target','other'];
  const witness = { targetProbability: ['1/2','1','0'], meanTimeToBoundary: ['2','0','0'] };
  assert.deepEqual(markovAbsorption(P, kinds), witness);
  assert(verifyMarkovAbsorption(P, kinds, witness));
  assert.equal(verifyMarkovAbsorption(P, kinds, { ...witness, meanTimeToBoundary: ['4','0','0'] }), false);
  assert.equal(verifyMarkovAbsorption(P, ['transient','other','target'], witness), false);
  assert.throws(() => markovAbsorption(P, kinds, 1), { code: 'RESOURCE_LIMIT' });
});

test('unbiased gambler’s ruin agrees with closed-form probabilities and mean times', () => {
  for (let n = 2; n <= 10; n++) {
    const kinds = Array.from({ length: n + 1 }, (_, i) => i === 0 ? 'other' : i === n ? 'target' : 'transient');
    const P = kinds.map((kind, i) => kinds.map((_, j) =>
      kind === 'transient' ? (Math.abs(i-j) === 1 ? '1/2' : '0') : (i === j ? '1' : '0')));
    const { targetProbability, meanTimeToBoundary } = markovAbsorption(P, kinds);
    for (let i = 0; i <= n; i++) {
      const [a, b = 1] = targetProbability[i].split('/').map(Number);
      assert.equal(a * n, b * i);
      assert.equal(meanTimeToBoundary[i], String(i * (n-i)));
    }
  }
});

test('absorption premises reject hidden recurrent classes, moving terminals and invalid rows', () => {
  assert.throws(() => markovAbsorption([['1','0'],['0','1']], ['transient','target']), /closed class/);
  assert.throws(() => markovAbsorption([['0','1'],['0','1']], ['other','target']), /absorbing/);
  assert.throws(() => markovAbsorption([['2','-1'],['0','1']], ['transient','target']), /distribution/);
  assert.deepEqual(markovAbsorption([['1']], ['other']),
    {targetProbability: ['0'], meanTimeToBoundary: ['0']});
});

test('complete probability tables, conditional events and signed covariance', () => {
  assert.deepEqual(finiteMoments(['1/4','3/4'], ['-1','3'], ['4','0']),
    {meanLeft: '2', meanRight: '1', varianceLeft: '3', varianceRight: '3', covariance: '-3'});
  assert.deepEqual(jointMarginals([['1/6','1/3'],['1/6','1/3']]),
    {left: ['1/2','1/2'], right: ['1/3','2/3'], independent: true});
  assert.equal(jointMarginals([['1/2','0'],['0','1/2']]).independent, false);
  assert.deepEqual(conditionDistribution(['1/4','1/4','1/2'], [true,false,true]), ['1/3','0','2/3']);
  assert.throws(() => conditionDistribution(['0','1'], [true,false]), /zero event/);
  assert.throws(() => jointMarginals([['1','-1'],['0','1']]), /distribution/);
});
