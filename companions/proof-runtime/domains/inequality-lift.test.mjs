import test from 'node:test';
import assert from 'node:assert/strict';
import { planInequalityLift, verifyInequalityLift } from './inequality-lift.mjs';

test('inequality lift rechecks the original rows and sparse support', () => {
  const lp = { objective: ['2', '1'], constraints: [['1','1'],['1','0'],['0','1']],
    rhs: ['3','2','2'], free: [false, false] };
  const { witness } = planInequalityLift(lp);
  assert.deepEqual(witness, { kind:'optimal', primal:['2','1'], dual:[[0,'1'],[1,'1']] });
  assert(!verifyInequalityLift({ ...lp, rhs:['2','2','2'] }, witness));
  assert(!verifyInequalityLift(lp, { ...witness, dual:[[0,'1']] }));
  assert.throws(() => verifyInequalityLift(lp, { ...witness, dual:[[0,'1'],[0,'1']] }));
  assert.throws(() => verifyInequalityLift(lp, { ...witness, primal:['2','1','0'] }));
});

test('free variables, sparse infeasibility and unit-gain rays', () => {
  const lp = { objective:['2'], constraints:[['1'],['-1']], rhs:['0','-1'], free:[true] };
  const impossible = planInequalityLift(lp).witness;
  assert.equal(impossible.kind, 'infeasible');
  assert(!verifyInequalityLift(lp, { ...impossible, dual:[[1,'1']] }));
  const capped = { ...lp, constraints:[['1']], rhs:['-1'] };
  assert.deepEqual(planInequalityLift(capped).witness.primal, ['-1']);
  const free = { ...capped, constraints:[['-1']] };
  const { witness } = planInequalityLift(free);
  assert.equal(witness.kind, 'unbounded');
  assert.deepEqual(witness.ray,['1/2']);
  assert(!verifyInequalityLift(free, { ...witness, ray:['1'] }));
  assert(!verifyInequalityLift(free, { ...witness, primal:['0'] }));
  assert.equal(planInequalityLift({ ...lp, constraints:Array(24).fill(['1']), rhs:Array(24).fill('2') }).reason,
    'expanded-dimension');
});
