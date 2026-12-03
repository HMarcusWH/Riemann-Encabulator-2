import test from 'node:test';
import assert from 'node:assert/strict';
import {
  contractTensors, expectation, markovStep, planarOrientation, polygonContainment, rationalBetti,
  segmentsIntersect, verifyAffineContraction, verifyAffineTrajectory, verifyBipartiteMatching, verifyUndirectedConnectivity,
} from './finite.mjs';

test('exact stochastic calculation and normalization checks', () => {
  assert.equal(expectation(['1/4', '3/4'], ['2', '-1']), '-1/4');
  assert.deepEqual(markovStep(['1/4', '3/4'], [['1/2', '1/2'], ['1/3', '2/3']]), ['3/8', '5/8']);
  assert.throws(() => expectation(['-1', '2'], ['2', '3']));
});

test('planar predicates include degenerate and boundary cases', () => {
  const polygon = [['0', '0'], ['2', '0'], ['2', '2'], ['0', '2']];
  assert.equal(planarOrientation(...polygon.slice(0, 3)), 1);
  assert.equal(polygonContainment(polygon, ['1', '1']), 'inside');
  assert.equal(polygonContainment(polygon, ['2', '1']), 'boundary');
  assert.equal(polygonContainment(polygon, ['3', '2']), 'outside');
  assert(segmentsIntersect(polygon[0], polygon[2], polygon[1], polygon[3]));
  assert(!segmentsIntersect(polygon[0], polygon[1], polygon[2], polygon[3]));
  assert(segmentsIntersect(polygon[0], polygon[0], polygon[1], polygon[0]));
});

test('rational homology checks the chain relation', () => {
  const boundary = [['-1', '0', '1'], ['1', '-1', '0'], ['0', '1', '-1']];
  assert.equal(rationalBetti({ lower: 3, current: 3, upper: 0, boundary, nextBoundary: [[], [], []] }), 1);
  assert.equal(rationalBetti({ lower: 3, current: 3, upper: 1, boundary, nextBoundary: [['1'], ['1'], ['1']] }), 0);
  assert.throws(() => rationalBetti({ lower: 3, current: 3, upper: 1, boundary, nextBoundary: [['1'], ['1'], ['0']] }));
});

test('finite trajectory replay and a checked uniform contraction rate', () => {
  assert(verifyAffineTrajectory([['1/2']], ['1'], ['0'], [['1'], ['3/2'], ['7/4']]));
  assert(!verifyAffineTrajectory([['1/2']], ['1'], ['0'], [['1'], ['2']]));
  assert(verifyAffineContraction([['1/2']], ['1'], ['2'], '1/2'));
  assert(!verifyAffineContraction([['1/2']], ['1'], ['2'], '1/4'));
});

test('tensor contraction handles scalars and matrix multiplication', () => {
  const a = { shape: [2, 2], entries: ['1', '2', '3', '4'] };
  const b = { shape: [2, 2], entries: ['5', '6', '7', '8'] };
  assert.deepEqual(contractTensors(a, b, [[1, 0]]), { shape: [2, 2], entries: ['19', '22', '43', '50'] });
  assert.deepEqual(contractTensors(a, b, [[0, 0], [1, 1]]), { shape: [], entries: ['70'] });
  assert.throws(() => contractTensors(a, b, [[0, 0], [0, 1]]));
});

test('tensor contraction distinguishes empty free axes, empty summation and scalar shape', () => {
  const left = { shape: [2, 0], entries: [] }, right = { shape: [0, 3], entries: [] };
  assert.deepEqual(contractTensors(left, right, [[1, 0]]), { shape: [2, 3], entries: Array(6).fill('0') });
  assert.deepEqual(contractTensors(left, right, []), { shape: [2, 0, 0, 3], entries: [] });
  const vector = { shape: [0], entries: [] };
  assert.deepEqual(contractTensors(vector, vector, [[0, 0]]), { shape: [], entries: ['0'] });
  assert.deepEqual(contractTensors(vector, { shape: [], entries: ['9'] }, []), vector);
  assert.throws(() => contractTensors({ ...left, entries: ['0'] }, right, [[1, 0]]));
  assert.throws(() => contractTensors(left, right, [[1, 1]]));
  assert.throws(() => contractTensors({ shape: [24, 24, 24, 0], entries: [] }, vector, [[3, 0]]),
    { code: 'RESOURCE_LIMIT' });
});

test('matching certificate requires disjoint edges and complete cover', () => {
  const g = { left: 3, right: 2, edges: [[0, 0], [1, 0], [2, 0], [2, 1]] };
  const witness = { matching: [[0, 0], [2, 1]], leftCover: [false, false, true], rightCover: [true, false] };
  assert(verifyBipartiteMatching(g, witness));
  assert(!verifyBipartiteMatching(g, { ...witness, matching: [[0, 0], [1, 0]] }));
  assert(!verifyBipartiteMatching(g, { ...witness, leftCover: [true, false, false] }));
});

test('a missing matching edge cannot certify an impossible matching', () => {
  const graph = { left: 1, right: 1, edges: [] };
  const witness = { matching: Array(1), leftCover: [true], rightCover: [false] };
  assert.throws(() => verifyBipartiteMatching(graph, witness), /position 0/);
  const large = '9'.repeat(256);
  assert.throws(() => contractTensors({ shape: [], entries: [large] }, { shape: [], entries: [large] }, []),
    { code: 'RESOURCE_LIMIT' });
});

test('bipartite matching rejects missing endpoints in graph and witness edges', () => {
  const graph = { left: 1, right: 1, edges: [[0, 0]] };
  const witness = { matching: [[0, 0]], leftCover: [true], rightCover: [false] };
  const missingLeft = Array(2);
  missingLeft[1] = 0;
  const missingRight = [0];
  missingRight.length = 2;

  for (const edge of [missingLeft, missingRight]) {
    const malformedWitness = { ...witness, matching: [edge] };
    assert.throws(() => verifyBipartiteMatching({ ...graph, edges: [edge] }, malformedWitness), /invalid edge list/);
    assert.throws(() => verifyBipartiteMatching(graph, malformedWitness), /invalid matching/);
  }
});

test('connectivity and disconnection witnesses bind every graph vertex and edge', () => {
  const g = { vertices: 3, edges: [[0, 1], [1, 2], [0, 2]] };
  assert(verifyUndirectedConnectivity(g, { kind: 'connected', tree: [1, 2] }));
  assert(!verifyUndirectedConnectivity(g, { kind: 'connected', tree: [0, 0] }));
  assert(!verifyUndirectedConnectivity(g, { kind: 'disconnected', cut: [true, true, false] }));
  assert(verifyUndirectedConnectivity({ ...g, edges: [[0, 1]] }, { kind: 'disconnected', cut: [true, true, false] }));
});
