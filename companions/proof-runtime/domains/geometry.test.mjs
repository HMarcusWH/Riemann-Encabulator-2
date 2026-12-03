import assert from 'node:assert/strict';
import test from 'node:test';
import { convexHull, inCircle, segmentIntersection, segmentsIntersect, verifyConvexHull } from './finite.mjs';

const p = (x, y) => [String(x), String(y)];

test('segment witnesses cover crossing, overlap, touching, parallel and point segments', () => {
  const cases = [
    [[p(0, 0), p(1, 1), p(0, 1), p(1, 0)], { kind: 'point', point: p('1/2', '1/2') }],
    [[p(2, 0), p(-1, 0), p(3, 0), p(0, 0)], { kind: 'overlap', endpoints: [p(0, 0), p(2, 0)] }],
    [[p(0, 1), p(0, 3), p(0, 0), p(0, 1)], { kind: 'point', point: p(0, 1) }],
    [[p(0, 1), p(0, 1), p(0, 0), p(0, 3)], { kind: 'point', point: p(0, 1) }],
    [[p(0, 1), p(0, 1), p(0, 2), p(0, 2)], { kind: 'empty' }],
    [[p(0, 0), p(1, 2), p(0, 1), p(1, 3)], { kind: 'empty' }],
  ];
  for (const [[a, b, c, d], expected] of cases) {
    for (const order of [[a, b, c, d], [d, c, b, a], [b, a, c, d]]) {
      assert.deepEqual(segmentIntersection(...order), expected);
    }
  }
  const grid = [p(0, 0), p(0, 1), p(1, 0), p(1, 1)];
  for (const a of grid) for (const b of grid) for (const c of grid) for (const d of grid) {
    assert.equal(segmentIntersection(a, b, c, d).kind !== 'empty', segmentsIntersect(a, b, c, d));
  }
});

test('circle predicate fixes winding, exact ties and near-cocircular points', () => {
  const circle = [p(1, 0), p(0, 1), p(-1, 0)];
  for (const vertices of [circle, circle.slice().reverse()]) {
    assert.equal(inCircle(...vertices, p(0, 0)), 1);
    assert.equal(inCircle(...vertices, p(0, -1)), 0);
    assert.equal(inCircle(...vertices, p('10000000000000001/10000000000000000', 0)), -1);
  }
  assert.throws(() => inCircle(p(0, 0), p(1, 1), p(2, 2), p(0, 1)), /noncollinear/);
});

test('ordered hull certificates enforce both collinearity conventions and reject bad order', () => {
  const square = [p(0, 0), p(2, 0), p(2, 2), p(0, 2)];
  const both = [square[0], p(1, 0), ...square.slice(1)];
  const points = [p(1, 1), ...both.slice().reverse(), square[0]];
  assert.deepEqual(convexHull(points), square);
  assert.deepEqual(convexHull(points, 'boundary'), both);
  assert(verifyConvexHull(points, both, 'boundary'));
  for (const bad of [both, square.slice().reverse(), [square[0], square[2], square[1], square[3]],
    square.slice(0, -1), [...square, square[0]], [...square, p(3, 3)]]) {
    assert.equal(verifyConvexHull(points, bad), false);
  }
  assert.equal(verifyConvexHull(points, square, 'boundary'), false);
  for (const line of [[], [p(3, 0)], [p(2, 0), p(2, 0)], [p(3, 1), p(2, 1), p(1, 1)]]) {
    for (const mode of ['vertices', 'boundary']) assert(verifyConvexHull(line, convexHull(line, mode), mode));
  }
  assert.throws(() => convexHull(Array(25).fill(p(0, 0))), { code: 'RESOURCE_LIMIT' });
  assert.throws(() => convexHull(Array(2)), { code: 'INVALID_PROOF' });
});

test('all noncollinear subsets of a 3 by 3 grid agree with an exhaustive supporting-line oracle', () => {
  const grid = Array.from({ length: 9 }, (_, i) => [i % 3, Math.floor(i / 3)]);
  const area = (a, b, x) => (b[0]-a[0])*(x[1]-a[1]) - (b[1]-a[1])*(x[0]-a[0]);
  for (let mask = 1; mask < 512; mask++) {
    const points = grid.filter((_, i) => mask & (1 << i));
    if (points.length < 3 || points.every(x => area(points[0], points[1], x) === 0)) continue;
    const extreme = new Set(), boundary = new Set();
    for (const a of points) for (const b of points) {
      if (a === b || points.some(x => area(a, b, x) < 0)) continue;
      const face = points.filter(x => area(a, b, x) === 0).sort((u, v) => u[0]-v[0] || u[1]-v[1]);
      extreme.add(String(face[0])).add(String(face.at(-1)));
      for (const x of face) boundary.add(String(x));
    }
    const wire = points.map(x => p(...x));
    for (const [mode, expected] of [['vertices', extreme], ['boundary', boundary]]) {
      const result = convexHull(wire, mode);
      assert.deepEqual(new Set(result.map(String)), expected);
      assert(verifyConvexHull(wire, result, mode));
    }
  }
});
