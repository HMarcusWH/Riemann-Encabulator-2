# Exact rational plane geometry

Import these functions from `@riemann-encabulator/proof-runtime/domains/finite`. A point is a pair of reduced rational strings in one Cartesian coordinate system. Counterclockwise orientation is positive.

```js
import assert from 'node:assert/strict';
import { segmentIntersection, convexHull, verifyConvexHull, inCircle } from '@riemann-encabulator/proof-runtime/domains/finite';

const points = [['0', '0'], ['2', '0'], ['0', '2'], ['1', '0']];
const vertices = convexHull(points);
assert.deepEqual(vertices, points.slice(0, 3), 'The hull should omit the collinear midpoint');
assert.equal(verifyConvexHull(points, vertices), true, 'Convex hull failed verification');
const crossing = segmentIntersection(['0','0'], ['1','1'], ['0','1'], ['1','0']);
assert.deepEqual(crossing, { kind: 'point', point: ['1/2', '1/2'] }, 'Diagonals should meet at the center');
assert.equal(inCircle(points[0], points[1], points[2], ['1', '1']), 1, 'Expected a point inside the circle');
```

`segmentIntersection(a,b,c,d)` covers two closed segments, including point segments. It returns `{ kind: 'empty' }`, a unique point, or `{ kind: 'overlap', endpoints: [first,last] }` in ascending lexicographic order. The existing `segmentsIntersect` returns the Boolean predicate. `inCircle(a,b,c,x)` returns 1 inside, 0 on and −1 outside the circle through three distinct noncollinear points. Reversing the triangle preserves the verdict. A degenerate defining triangle raises an input error.

`convexHull(points, mode)` constructs the hull of up to 24 input points. In the default `vertices` mode it omits collinear intermediate vertices. The `boundary` mode includes each supplied boundary point once. The result begins at the lexicographically least coordinate, follows counterclockwise order and omits the duplicate closing vertex. A fully collinear input gives the sorted endpoints or all distinct points according to mode. The empty set has an empty hull.

`verifyConvexHull(points,candidate,mode)` checks the claimed vertices belong to the input, their order, and the supporting halfplane of every edge against every point. It also checks the chosen collinear convention. The two inclusions prove equality of convex hulls. Malformed coordinates raise an input error. Oversized inputs and unrepresentable wire outputs raise a resource error. From the companion root run `node --test domains/geometry.test.mjs` to reproduce the exhaustive small-grid supporting-line comparison.
