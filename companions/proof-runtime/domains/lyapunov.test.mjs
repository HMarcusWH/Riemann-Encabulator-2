import assert from 'node:assert/strict';
import test from 'node:test';
import { verifyQuadraticLyapunov } from './lyapunov.mjs';

const factor = (lower, diagonal) => ({ lower, diagonal });
const id = [['1','0'],['0','1']];
const discrete = {
  kind:'discrete', matrix:[['1/2','1'],['0','1/2']], offset:['-3/2','1'],
  equilibrium:['1','2'], metric:[['1','0'],['0','16']], normFactor:'3/4',
};
const dc = { metricLdl:factor(id,['1','16']), slackLdl:factor([['1','0'],['-8/5','1']],['5/16','16/5']) };
const continuous = {
  kind:'continuous', matrix:[['-1','2'],['0','-1']], offset:['0','1'],
  equilibrium:['2','1'], metric:[['1','0'],['0','4']], decayRate:'1',
};
const cc = { metricLdl:factor(id,['1','4']), slackLdl:factor([['1','0'],['-2','1']],['1','0']) };

test('discrete weighted decay admits a nonnormal step with Euclidean transient growth', () => {
  assert.equal(verifyQuadraticLyapunov(discrete, dc), true);
  assert.equal(1**2+(1/2)**2, 1.25);
  // Independent original-coordinate identity for 16(q² V - V_next).
  for (let x = -6; x <= 6; x++) for (let y = -6; y <= 6; y++) {
    const weighted = x*x + 16*y*y;
    const nextTimes4 = (x+2*y)**2 + 16*y*y;
    assert.equal(9*weighted - 4*nextTimes4, 5*x*x - 16*x*y + 64*y*y);
  }
  assert.equal(verifyQuadraticLyapunov({ ...discrete, offset:['0','0'] }, dc), false);
  assert.equal(verifyQuadraticLyapunov({ ...discrete, matrix:[['1/2','0'],['1','1/2']] }, dc), false);
  assert.equal(verifyQuadraticLyapunov(discrete, { ...dc, slackLdl:factor(id,['1','7']) }), false);
});

test('continuous affine equilibrium and semidefinite decay slack are checked independently', () => {
  assert.equal(verifyQuadraticLyapunov(continuous, cc), true);
  // dV/dt + V = -(x-2y)^2 in centered coordinates, including equality directions.
  for (let x = -6; x <= 6; x++) for (let y = -6; y <= 6; y++) {
    const derivative = 2*x*(-x+2*y) + 8*y*(-y);
    assert.ok(derivative + x*x + 4*y*y === -((x-2*y)**2));
  }
  assert.equal(verifyQuadraticLyapunov({ ...continuous, equilibrium:['0','0'] }, cc), false);
  assert.equal(verifyQuadraticLyapunov({ ...continuous, decayRate:'2' }, cc), false);
});

test('strict energy rates, positive metrics and exact time conventions are required', () => {
  for (const normFactor of ['1','2','-1/4']) {
    assert.equal(verifyQuadraticLyapunov({ ...discrete, normFactor }, dc), false);
  }
  for (const decayRate of ['0','-1']) {
    assert.equal(verifyQuadraticLyapunov({ ...continuous, decayRate }, cc), false);
  }
  assert.equal(verifyQuadraticLyapunov({ ...continuous, metric:[['0','0'],['0','4']] },
    { ...cc, metricLdl:factor(id,['0','4']) }), false);
  const one = factor([['1']], ['1']), nul = factor([['1']], ['0']);
  const reset = { kind:'discrete', matrix:[['0']], offset:['2'], equilibrium:['2'], metric:[['1']], normFactor:'0' };
  assert.equal(verifyQuadraticLyapunov(reset, { metricLdl:one, slackLdl:nul }), true);
  assert.throws(() => verifyQuadraticLyapunov({ ...continuous, kind:'discrete' }, cc), {code:'INVALID_PROOF'});
  assert.throws(() => verifyQuadraticLyapunov(discrete, dc, 0), {code:'RESOURCE_LIMIT'});
});

test('a nondiagonal metric and its slack retain every cross coefficient', () => {
  const P = [['2','1'],['1','1']];
  const L = [['1','0'],['1/2','1']];
  const target = { ...discrete, matrix:[['1/2','0'],['0','1/2']], offset:['0','0'],
    equilibrium:['0','0'], metric:P, normFactor:'3/4' };
  const cert = { metricLdl:factor(L,['2','1/2']), slackLdl:factor(L,['5/8','5/32']) };
  assert.equal(verifyQuadraticLyapunov(target, cert), true);
  assert.equal(verifyQuadraticLyapunov({ ...target, metric:[['2','-1'],['-1','1']] }, cert), false);
  assert.throws(() => verifyQuadraticLyapunov({ ...target, metric:[['2','0'],['1','1']] }, cert),
    {code:'INVALID_PROOF'});
});

test('a valid energy factor cannot substitute for the requested norm factor', () => {
  const target = { kind:'discrete', matrix:[['4/5']], offset:['0'], equilibrium:['0'], metric:[['1']], normFactor:'3/4' };
  // (4/5)² < 3/4, and 3/4 - (4/5)² = 11/100. The induced norm is 4/5 > 3/4.
  assert.equal(verifyQuadraticLyapunov(target, { metricLdl:factor([['1']],['1']),
    slackLdl:factor([['1']],['11/100']) }), false);
});
