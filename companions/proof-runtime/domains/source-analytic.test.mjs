import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import test from 'node:test';
import { enclosePinnedSourceIntegral, verifyPinnedSourceIntegral } from './source.mjs';

const digest = bytes => createHash('sha256').update(bytes).digest('hex');
function pin(data) {
  const bytes = Buffer.from(JSON.stringify(data));
  return [bytes, { id:data.id, sha256:digest(bytes) }];
}
const cellData = { schema:'encabulator-rational-cells/v1', id:'cells/a', knots:['-1','1','3'],
  coefficients:[['1','-4','4'],['4','6']] };
const cells = pin(cellData);
const window = { kind:'piecewise-cell-integral', lower:'0', upper:'2' };
const pole = terms => pin({ schema:'encabulator-real-higher-poles/v1', id:'poles/a', terms });
const poleWindow = { kind:'higher-pole-integral', knots:['0','1/2','1'] };
const norm = pin({ schema:'encabulator-shifted-monic-laguerre/v1', id:'laguerre/a', degree:2, delta:'1' });
const tail = { kind:'shifted-monic-laguerre-norm', start:'1/2', terms:2 };

test('clipped finite cells reproduce an independently integrated discontinuous function', () => {
  // On the left this is x². On the right it is 1+3x.
  const result = enclosePinnedSourceIntegral(...cells, window);
  assert.deepEqual(result.enclosure, ['35/6','35/6']);
  assert.equal(verifyPinnedSourceIntegral(...cells, window, result), true);
  assert.equal(verifyPinnedSourceIntegral(...cells, { ...window, upper:'1' }, result), false);
  assert.deepEqual(enclosePinnedSourceIntegral(...cells, { ...window, lower:'1', upper:'1' }).enclosure, ['0','0']);
  assert.throws(() => enclosePinnedSourceIntegral(...cells, { ...window, lower:'-2' }), { code:'INVALID_PROOF' });
});

test('independent Simpson rule checks 40 signed cubic cell integrals exactly', () => {
  for (let i = 0; i < 40; i++) {
    const c = [i-7, 2*i-13, 3-i, i%7-4];
    const source = pin({ ...cellData, knots:['-2','22'], coefficients:[c.map(String)] });
    const at0 = c[0], at1 = c.reduce((a,b) => a+b, 0);
    const midpointTimes8 = 8*c[0] + 4*c[1] + 2*c[2] + c[3];
    const simpson = 4*(at0+at1) + 2*midpointTimes8;
    assert.deepEqual(enclosePinnedSourceIntegral(...source, { ...window, lower:'-2', upper:'22' }).enclosure,
      [String(simpson),String(simpson)]);
  }
});

test('grouped pole orders retain signs and check every closed-cell pole and endpoint', () => {
  const terms = [['2',1,'1'],['2',2,'1'],['1/2',2,'3'],['1/2',2,'-3']];
  const result = enclosePinnedSourceIntegral(...pole(terms), poleWindow);
  // Simple pole gives [7/12, 5/6]; the double pole integrates to precisely 1/2.
  assert.deepEqual(result.enclosure, ['13/12','4/3']);
  assert.deepEqual(enclosePinnedSourceIntegral(...pole([['2',1,'-1']]), poleWindow).enclosure, ['-5/6','-7/12']);
  assert.deepEqual(enclosePinnedSourceIntegral(...pole([['-1',3,'2']]), poleWindow).enclosure, ['-3/4','-3/4']);
  for (const p of ['0','1/2','1']) {
    assert.throws(() => enclosePinnedSourceIntegral(...pole([[p,1,'2']]), poleWindow), /pole on/);
  }
  assert.throws(() => enclosePinnedSourceIntegral(...pole(terms), { ...poleWindow, knots:['0','1','1/2'] }), /increase/);
});

test('shifted degree-two monic norm includes the integral over the full infinite tail', () => {
  // For rate 2 the translated monic polynomial is y²-2y+1/2. Squaring and
  // integrating its monomials by k!/2^(k+1) gives a zero-start norm of 1/8.
  assert.deepEqual(enclosePinnedSourceIntegral(...norm, { ...tail, start:'0' }).enclosure, ['1/8','1/8']);
  assert.deepEqual(enclosePinnedSourceIntegral(...norm, tail).enclosure, ['9/196','1/20']);
  assert.deepEqual(enclosePinnedSourceIntegral(...norm, { ...tail, start:'2' }).enclosure, ['0','1/104']);
  assert.throws(() => enclosePinnedSourceIntegral(...norm, { ...tail, terms:65 }), { code:'RESOURCE_LIMIT' });
});

test('replay rejects changed source bytes, schema, claimed result, UTF-8 and duplicate fields', () => {
  const [bytes, admission] = cells;
  assert.throws(() => enclosePinnedSourceIntegral(Buffer.concat([bytes, Buffer.from(' ')]), admission, window), /digest/);
  for (const bad of [Buffer.from(bytes.toString().replace('"knots":','"id":"cells/a","knots":')),
    Buffer.concat([Buffer.from([0xef,0xbb,0xbf]), bytes]), Buffer.from([255])]) {
    assert.throws(() => enclosePinnedSourceIntegral(bad, { ...admission, sha256:digest(bad) }, window),
      { code:'INVALID_PROOF' });
  }
  assert.throws(() => enclosePinnedSourceIntegral(...cells, poleWindow), { code:'INVALID_PROOF' });
  const result = enclosePinnedSourceIntegral(...cells, window);
  assert.equal(verifyPinnedSourceIntegral(...cells, window, { ...result, enclosure:['0','35/6'] }), false);
  assert.equal(verifyPinnedSourceIntegral(...cells, window, { toJSON: () => result }), false);
});
