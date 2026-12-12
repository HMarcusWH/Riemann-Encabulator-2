import assert from 'node:assert/strict';
import test from 'node:test';
import { verifyConvexQuadraticMinimum } from './certificates.mjs';
import { planConvexQuadraticMinimum } from './quadratic-program.mjs';

const scalarFactor = diagonal => ({ lower: [['1']], diagonal: [String(diagonal)] });
const bounds = (lower, upper, curvature = 2, linear = 0) => ({
  hessian: [[String(curvature)]], linear: [String(linear)], equalities: [], equalityBounds: [],
  inequalities: [['-1'], ['1']], inequalityBounds: [String(-lower), String(upper)],
});

test('drops a wrongly active constraint before exhausting a three-system budget', () => {
  const factor = { lower: [['1', '0'], ['0', '1']], diagonal: ['1', '1'] };
  const problem = {
    hessian: factor.lower, linear: ['0', '0'], equalities: [], equalityBounds: [],
    inequalities: [['-1', '0'], ['-1', '-1']], inequalityBounds: ['-1', '-3'],
  };
  const result = planConvexQuadraticMinimum(problem, factor, { systems: 3 });
  assert.equal(result.status, 'verified');
  assert.deepEqual(result.witness.point, ['3/2', '3/2']);
  assert(verifyConvexQuadraticMinimum(problem, result.witness));
});

test('active-set construction agrees with exhaustive exact half-lattice minimization on 210 intervals', () => {
  let cases = 0;
  for (const curvature of [0, 2]) {
    for (let linear = -3; linear <= 3; linear++) {
      for (let lower = -2; lower <= 2; lower++) {
        for (let upper = lower; upper <= 2; upper++) {
          const program = bounds(lower, upper, curvature, linear);
          const result = planConvexQuadraticMinimum(program, scalarFactor(curvature));
          assert.equal(result.status, 'verified', `${lower},${upper},${curvature},${linear}`);
          assert(verifyConvexQuadraticMinimum(program, result.witness));

          // For this input family an exact minimizer lies on the half-lattice.
          // At x = t/2, eight times the objective is H*t^2 + 4*c*t.
          const values = [];
          for (let t = 2 * lower; t <= 2 * upper; t++) values.push(curvature * t * t + 4 * linear * t);
          const [numerator, denominator = 1n] = result.witness.point[0].split('/').map(BigInt);
          assert.equal(2n * numerator % denominator, 0n);
          const chosen = Number(2n * numerator / denominator) - 2 * lower;
          assert.equal(values[chosen], Math.min(...values));
          cases++;
        }
      }
    }
  }
  assert.equal(cases, 210);
});

test('finds a point on a nonunique minimum face after rejecting the free zero assignment', () => {
  const problem = {
    hessian: [['2', '0'], ['0', '0']], linear: ['-2', '0'], equalities: [], equalityBounds: [],
    inequalities: [['-1', '0'], ['1', '0'], ['0', '-1'], ['0', '1']], inequalityBounds: ['1', '3', '-2', '4'],
  };
  const factor = { lower: [['1', '0'], ['0', '1']], diagonal: ['2', '0'] };
  const result = planConvexQuadraticMinimum(problem, factor);
  assert.equal(result.status, 'verified');
  assert.deepEqual(result.witness.point, ['1', '2']);
  assert.deepEqual(result.witness.inequalityMultipliers, ['0', '0', '0', '0']);
  assert(result.systemsTried > 1);
  assert(verifyConvexQuadraticMinimum(problem, { ...result.witness, point: ['1', '4'] }));
  assert(!verifyConvexQuadraticMinimum(problem, { ...result.witness, point: ['1', '0'] }));
});

test('replays a singular KKT solution with redundant affine rows and dependent active inequalities', () => {
  const problem = {
    hessian: [['2', '0'], ['0', '0']], linear: ['0', '0'],
    equalities: [['0', '1'], ['0', '2'], ['0', '0']], equalityBounds: ['1', '2', '0'],
    inequalities: [['-1', '0'], ['-2', '0'], ['1', '0']], inequalityBounds: ['-2', '-4', '3'],
  };
  const factor = { lower: [['1', '0'], ['0', '1']], diagonal: ['2', '0'] };
  const outcome = planConvexQuadraticMinimum(problem, factor);
  assert.equal(outcome.status, 'verified');
  assert.deepEqual(outcome.witness.point, ['2', '1']);
  assert(verifyConvexQuadraticMinimum(problem, outcome.witness));
  assert(!verifyConvexQuadraticMinimum({ ...problem, equalityBounds: ['1', '3', '0'] }, outcome.witness));
});

test('solves a nondiagonal rational KKT system with both kinds of constraint', () => {
  const problem = {
    hessian: [['4', '2'], ['2', '4']], linear: ['-5', '-4'],
    equalities: [['-1', '1']], equalityBounds: ['0'],
    inequalities: [['1', '0'], ['0', '-1']], inequalityBounds: ['1/2', '0'],
  };
  const factor = { lower: [['1', '0'], ['1/2', '1']], diagonal: ['4', '3'] };
  const result = planConvexQuadraticMinimum(problem, factor);
  assert.equal(result.status, 'verified');
  assert.deepEqual(result.witness, {
    point: ['1/2', '1/2'], equalityMultipliers: ['1'], inequalityMultipliers: ['3', '0'], factor,
  });
});

test('rejects negative multipliers, inactive nonzero multipliers and a stale Hessian factor', () => {
  const factor = scalarFactor(2);
  const nonstationaryBoundary = bounds(0, 2, 2, -1);
  assert(!verifyConvexQuadraticMinimum(nonstationaryBoundary, {
    point: ['0'], equalityMultipliers: [], inequalityMultipliers: ['-1', '0'], factor,
  }));
  const interior = bounds(0, 2, 2, -2);
  assert(!verifyConvexQuadraticMinimum(interior, {
    point: ['1'], equalityMultipliers: [], inequalityMultipliers: ['1', '1'], factor,
  }));
  assert.throws(() => planConvexQuadraticMinimum({ ...interior, hessian: [['-2']] }, factor), /reconstruct/);
  assert.throws(() => planConvexQuadraticMinimum(interior, scalarFactor(-2)), /negative pivot/);
});

test('solve, system-order and exact-wire exhaustion never return a witness', () => {
  const factor = scalarFactor(2);
  const boundary = bounds(2, 3);
  assert.deepEqual(planConvexQuadraticMinimum(boundary, factor, { systems: 0 }), {
    status: 'resource_limit', reason: 'system-budget', systemsTried: 0,
  });
  assert.deepEqual(planConvexQuadraticMinimum(boundary, factor, { systems: 1 }), {
    status: 'resource_limit', reason: 'system-budget', systemsTried: 1,
  });
  assert.equal(planConvexQuadraticMinimum(boundary, factor, { systems: 2 }).status, 'verified');

  const hessian = Array.from({ length: 24 }, (_, i) => Array.from({ length: 24 }, (_, j) => i === j ? '1' : '0'));
  const linear = Array(24).fill('0');
  const tooLarge = { hessian, linear, equalities: [linear], equalityBounds: ['0'], inequalities: [], inequalityBounds: [] };
  assert.deepEqual(planConvexQuadraticMinimum(tooLarge, { lower: hessian, diagonal: Array(24).fill('1') }), {
    status: 'resource_limit', reason: 'system-order', systemsTried: 0,
  });

  const large = '9'.repeat(250);
  const tiny = `1/${large}`;
  const widePoint = { hessian: [[tiny]], linear: [`-${large}`], equalities: [], equalityBounds: [],
    inequalities: [], inequalityBounds: [] };
  assert.deepEqual(planConvexQuadraticMinimum(widePoint, scalarFactor(tiny)), {
    status: 'resource_limit', reason: 'exact-resource-budget', systemsTried: 1,
  });
});

test('unresolved search returns no infeasibility or unboundedness verdict', () => {
  const infeasible = planConvexQuadraticMinimum(bounds(2, 1), scalarFactor(2));
  assert.deepEqual(infeasible, { status: 'unresolved', reason: 'no-candidate-verified', systemsTried: 4 });
  const unbounded = { hessian: [['0']], linear: ['-1'], equalities: [], equalityBounds: [],
    inequalities: [], inequalityBounds: [] };
  assert.deepEqual(planConvexQuadraticMinimum(unbounded, scalarFactor(0)), {
    status: 'unresolved', reason: 'no-candidate-verified', systemsTried: 1,
  });
});

test('tries the violated set before enumerating active subsets', () => {
  const size = 10;
  const diagonal = Array(size).fill('1');
  const matrix = value => Array.from({ length: size }, (_, i) =>
    Array.from({ length: size }, (_, j) => i === j ? value : '0'));
  const problem = {
    hessian: matrix('1'), linear: Array(size).fill('0'),
    equalities: [], equalityBounds: [],
    inequalities: matrix('-1'), inequalityBounds: Array(size).fill('-1'),
  };
  const result = planConvexQuadraticMinimum(problem, { lower: matrix('1'), diagonal }, { systems: 2 });
  assert.equal(result.status, 'verified');
  assert(verifyConvexQuadraticMinimum(problem, result.witness));
});
