import test from 'node:test';
import assert from 'node:assert/strict';
import { classifyPrimeRoles, verifyHeightLedger } from './height-ledger.mjs';

const factors = [[], [[2, 3]], [[3, 2]]];
const problem = { values: ['1', '8', '9'], primitiveSum: true, layers: [] };
const evidence = { factorizations: factors, radical: '6', layers: [] };

test('primitive sum requires distinct prime labels and complete valuations', () => {
  assert.equal(verifyHeightLedger(problem, evidence).maxBase, '9');
  assert.throws(() => verifyHeightLedger({ ...problem, values: ['2', '16', '18'] },
    { ...evidence, factorizations: [[[2, 1]], [[2, 4]], [[2, 1], [3, 2]]] }), /primitive/);
  assert.throws(() => classifyPrimeRoles(['8'], [[[8, 1]]]), /composite/);
  assert.throws(() => classifyPrimeRoles(['8'], [[[2, 1]]]), /incomplete/);
  const { roles } = classifyPrimeRoles(['8', '9', '10'], [factors[1], factors[2], [[2, 1], [5, 1]]]);
  assert.deepEqual(roles[0].positions, [[0, 3], [2, 1]]);
  assert.equal(roles[2].privateFirstPower, true);
});

test('each measurement is checked against its own source, scale and target', () => {
  const layers = [2, 3].map(x => ({ id: 'L' + x, target: 'T' + x, places: [x, 'infinity'],
    scale: String(x), measurements: ['-1', '1'] }));
  const proof = { ...evidence, layers: layers.map(({ measurements, ...f }) =>
    ({ ...f, charges: ['-' + f.scale, f.scale] })) };
  assert.equal(verifyHeightLedger({ ...problem, layers }, proof).balancedLayers, 2);
  proof.layers[0].target = 'T3';
  assert.throws(() => verifyHeightLedger({ ...problem, layers }, proof), /provenance/);
  proof.layers[0].target = 'T2';
  layers[0].measurements[1] = '3/2';
  layers[1].measurements[1] = '2/3';
  proof.layers[0].charges[1] = '3';
  proof.layers[1].charges[1] = '2';
  assert.throws(() => verifyHeightLedger({ ...problem, layers }, proof), /unbalanced/);
});
