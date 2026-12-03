import {
  ONE, ZERO, add, array, dimension, divide, dot, equal, matrixVector, multiply, negate, positive, readMatrix,
  readRational, readVector, requireThat, sameVector, subtract, writeWireRational, zero,
} from '../exact.mjs';

const nonnegative = value => !positive(negate(value));
const abs = value => nonnegative(value) ? value : negate(value);
const sum = values => values.reduce(add, ZERO);
const lt = (left, right) => positive(subtract(right, left));

function distribution(probabilities, size) {
  const values = readVector(probabilities, size, 'probabilities');
  requireThat(values.every(nonnegative) && equal(sum(values), ONE), 'invalid probability distribution');
  return values;
}

/** Exact expectation for a finite distribution. */
export function expectation(probabilities, outcomes) {
  const n = dimension(outcomes, 'outcomes', 1);
  return writeWireRational(dot(distribution(probabilities, n), readVector(outcomes, n, 'outcomes')));
}

/** Exact distribution after one transition with a row-stochastic matrix. */
export function markovStep(probabilities, transition) {
  const n = dimension(transition, 'transition rows', 1);
  const p = distribution(probabilities, n);
  const matrix = transition.map(row => distribution(row, n));
  return Array.from({ length: n }, (_, j) => writeWireRational(dot(p, matrix.map(row => row[j]))));
}

function point(value) {
  return readVector(value, 2, 'point');
}

const minus = (left, right) => left.map((coordinate, i) => subtract(coordinate, right[i]));
const cross = (left, right) => subtract(multiply(left[0], right[1]), multiply(left[1], right[0]));
const sign = value => zero(value) ? 0 : positive(value) ? 1 : -1;
const onSegment = (p, a, b) => zero(cross(minus(p, a), minus(b, a)))
  && nonnegative(negate(dot(minus(p, a), minus(p, b))));

export function planarOrientation(a, b, c) {
  const origin = point(a);
  return sign(cross(minus(point(b), origin), minus(point(c), origin)));
}

/** Closed segments intersect at a point or along their shared collinear segment. */
export function segmentsIntersect(a, b, c, d) {
  const [p, q, r, s] = [a, b, c, d].map(point);
  const pq = minus(q, p);
  const rs = minus(s, r);
  const pqr = sign(cross(pq, minus(r, p)));
  const pqs = sign(cross(pq, minus(s, p)));
  const rsp = sign(cross(rs, minus(p, r)));
  const rsq = sign(cross(rs, minus(q, r)));
  return (pqr * pqs < 0 && rsp * rsq < 0)
    || (pqr === 0 && onSegment(r, p, q))
    || (pqs === 0 && onSegment(s, p, q))
    || (rsp === 0 && onSegment(p, r, s))
    || (rsq === 0 && onSegment(q, r, s));
}

/** Classify a point by the odd-even fill rule, with an explicit boundary result. */
export function polygonContainment(vertices, query) {
  const n = dimension(vertices, 'polygon vertices', 3);
  const polygon = vertices.map(point);
  const p = point(query);
  let inside = false;
  for (let i = 0; i < n; i++) {
    const a = polygon[i];
    const b = polygon[(i + 1) % n];
    if (onSegment(p, a, b)) return 'boundary';
    if (lt(p[1], a[1]) === lt(p[1], b[1])) continue;
    const crossing = add(a[0], divide(
      multiply(subtract(p[1], a[1]), subtract(b[0], a[0])), subtract(b[1], a[1])));
    if (lt(p[0], crossing)) inside = !inside;
  }
  return inside ? 'inside' : 'outside';
}

function matrixRank(matrix, columns) {
  const rows = matrix.map(row => row.slice());
  let pivot = 0;
  for (let j = 0; j < columns && pivot < rows.length; j++) {
    const next = rows.findIndex((row, i) => i >= pivot && !zero(row[j]));
    if (next === -1) continue;
    [rows[pivot], rows[next]] = [rows[next], rows[pivot]];
    for (let i = pivot + 1; i < rows.length; i++) {
      if (zero(rows[i][j])) continue;
      const scale = divide(rows[i][j], rows[pivot][j]);
      for (let k = j; k < columns; k++) rows[i][k] = subtract(rows[i][k], multiply(scale, rows[pivot][k]));
    }
    pivot++;
  }
  return pivot;
}

/** Compute dim H_k over the rationals for two adjacent boundary maps. */
export function rationalBetti({ lower, current, upper, boundary, nextBoundary }) {
  for (const n of [lower, current, upper]) {
    requireThat(Number.isSafeInteger(n) && n >= 0 && n <= 24, 'invalid chain group dimension');
  }
  const out = readMatrix(boundary, lower, current, 'boundary');
  const into = readMatrix(nextBoundary, current, upper, 'next boundary');
  for (let j = 0; j < upper; j++) {
    const column = into.map(row => row[j]);
    requireThat(matrixVector(out, column).every(zero), 'consecutive boundaries do not compose to zero');
  }
  return current - matrixRank(out, current) - matrixRank(into, upper);
}

function dynamics(matrix, offset) {
  const n = dimension(matrix, 'transition matrix', 1);
  return { n, A: readMatrix(matrix, n, n, 'transition matrix'), b: readVector(offset, n, 'offset') };
}

/** Replay every step of x_(k+1) = A x_k + b on exact rational vectors. */
export function verifyAffineTrajectory(matrix, offset, initial, trajectory) {
  const { n, A, b } = dynamics(matrix, offset);
  requireThat(Array.isArray(trajectory) && trajectory.length <= 2048, 'invalid trajectory length');
  let previous = readVector(initial, n, 'initial state');
  for (const state of trajectory) {
    const next = readVector(state, n, 'trajectory state');
    if (!sameVector(matrixVector(A, previous).map((value, i) => add(value, b[i])), next)) return false;
    previous = next;
  }
  return true;
}

/** Prove attraction to a supplied fixed point with a uniform infinity-norm rate. */
export function verifyAffineContraction(matrix, offset, fixedPoint, rate) {
  const { n, A, b } = dynamics(matrix, offset);
  const x = readVector(fixedPoint, n, 'fixed point');
  const q = readRational(rate, 'contraction rate');
  return nonnegative(q) && lt(q, ONE)
    && sameVector(matrixVector(A, x).map((value, i) => add(value, b[i])), x)
    && A.every(row => !lt(q, sum(row.map(abs))));
}

function shape(value) {
  requireThat(Array.isArray(value) && value.length <= 6, 'invalid tensor rank');
  array(value, value.length, 'tensor shape');
  requireThat(value.every(n => Number.isSafeInteger(n) && n >= 1 && n <= 24), 'invalid tensor shape');
  return value;
}

const size = dims => dims.reduce((a, b) => a * b, 1);
const sameAxis = (dims, axis) => Number.isSafeInteger(axis) && 0 <= axis && axis < dims.length;

function indexOf(coordinates, dims) {
  return coordinates.reduce((index, coordinate, i) => index * dims[i] + coordinate, 0);
}

function coordinatesOf(index, dims) {
  const coordinates = [];
  for (let i = dims.length - 1; i >= 0; i--) {
    coordinates[i] = index % dims[i];
    index = Math.floor(index / dims[i]);
  }
  return coordinates;
}

/** Contract corresponding axes of two row-major rational tensors. */
export function contractTensors(left, right, axes) {
  const a = shape(left.shape);
  const b = shape(right.shape);
  requireThat(size(a) <= 4096 && size(b) <= 4096, 'tensor size budget exceeded', 'RESOURCE_LIMIT');
  requireThat(Array.isArray(axes) && axes.length <= Math.min(a.length, b.length), 'invalid contraction axes');
  const ai = new Set();
  const bi = new Set();
  for (const pair of axes) {
    requireThat(Array.isArray(pair) && pair.length === 2, 'invalid axis pair');
    const [i, j] = pair;
    requireThat(sameAxis(a, i) && sameAxis(b, j) && a[i] === b[j], 'incompatible contraction axes');
    requireThat(!ai.has(i) && !bi.has(j), 'duplicate contraction axis');
    ai.add(i);
    bi.add(j);
  }
  const dimensions = [...a.filter((_, i) => !ai.has(i)), ...b.filter((_, i) => !bi.has(i))];
  const contraction = axes.map(([i]) => a[i]);
  const outputs = size(dimensions);
  const inner = size(contraction);
  requireThat(dimensions.length <= 6 && outputs <= 4096 && outputs * inner <= 65_536,
    'tensor contraction exceeds the work budget', 'RESOURCE_LIMIT');
  const l = readVector(left.entries, size(a), 'left tensor');
  const r = readVector(right.entries, size(b), 'right tensor');
  const entries = Array.from({ length: outputs }, (_, index) => {
    const out = coordinatesOf(index, dimensions);
    let used = 0;
    const ca = a.map((_, i) => ai.has(i) ? 0 : out[used++]);
    const cb = b.map((_, i) => bi.has(i) ? 0 : out[used++]);
    let value = ZERO;
    for (let k = 0; k < inner; k++) {
      const by = coordinatesOf(k, contraction);
      axes.forEach(([i, j], t) => { ca[i] = by[t]; cb[j] = by[t]; });
      value = add(value, multiply(l[indexOf(ca, a)], r[indexOf(cb, b)]));
    }
    return writeWireRational(value);
  });
  return { shape: dimensions, entries };
}

/** Verify maximum bipartite matching by an equal-size vertex cover. */
export function verifyBipartiteMatching(graph, witness) {
  const { left, right, edges } = graph;
  requireThat([left, right].every(n => Number.isSafeInteger(n) && n >= 0 && n <= 512), 'invalid partition size');
  const edge = value => Array.isArray(value) && value.length === 2
    && Object.hasOwn(value, 0) && Object.hasOwn(value, 1)
    && value.every((i, side) => Number.isSafeInteger(i) && i >= 0 && i < (side === 0 ? left : right));
  requireThat(Array.isArray(edges) && edges.length <= 2048 && edges.every(edge), 'invalid edge list');
  array(edges, edges.length, 'edges');
  const pairs = new Set(edges.map(e => e.join(',')));
  const { matching, leftCover, rightCover } = witness;
  requireThat(Array.isArray(matching) && matching.length <= Math.min(left, right) && matching.every(edge), 'invalid matching');
  requireThat(Array.isArray(leftCover) && leftCover.length === left && leftCover.every(x => typeof x === 'boolean')
    && Array.isArray(rightCover) && rightCover.length === right && rightCover.every(x => typeof x === 'boolean'), 'invalid cover');
  array(matching, matching.length, 'matching');
  array(leftCover, left, 'left cover');
  array(rightCover, right, 'right cover');
  return new Set(matching.map(e => e[0])).size === matching.length
    && new Set(matching.map(e => e[1])).size === matching.length
    && matching.every(e => pairs.has(e.join(',')))
    && edges.every(([a, b]) => leftCover[a] || rightCover[b])
    && leftCover.filter(Boolean).length + rightCover.filter(Boolean).length === matching.length;
}

/** Verify connectivity by a spanning tree, or disconnection by a separating cut. */
export function verifyUndirectedConnectivity(graph, witness) {
  const { vertices, edges } = graph;
  requireThat(Number.isSafeInteger(vertices) && vertices >= 1 && vertices <= 512, 'invalid vertex count');
  requireThat(Array.isArray(edges) && edges.length <= 2048, 'invalid edge count');
  array(edges, edges.length, 'edges');
  for (const edge of edges) {
    array(edge, 2, 'edge');
    requireThat(edge.every(i => Number.isSafeInteger(i) && 0 <= i && i < vertices), 'invalid endpoint');
  }
  if (witness.kind === 'disconnected') {
    const side = array(witness.cut, vertices, 'cut');
    requireThat(side.every(x => typeof x === 'boolean'), 'cut entries must be Boolean');
    return side.some(x => x) && side.some(x => !x) && edges.every(([a, b]) => side[a] === side[b]);
  }
  requireThat(witness.kind === 'connected', 'unknown connectivity witness');
  const indices = array(witness.tree, vertices - 1, 'tree edge indices');
  const parent = Array.from({ length: vertices }, (_, i) => i);
  const root = i => {
    while (parent[i] !== i) i = parent[i];
    return i;
  };
  for (const index of indices) {
    requireThat(Number.isSafeInteger(index) && 0 <= index && index < edges.length, 'invalid tree edge index');
    const [a, b] = edges[index].map(root);
    if (a === b) return false;
    parent[a] = b;
  }
  return true;
}
