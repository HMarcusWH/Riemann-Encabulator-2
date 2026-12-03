import assert from 'node:assert/strict';
import test from 'node:test';
import { verifyBipartiteMatching, verifyUndirectedConnectivity } from './finite.mjs';
import { constructBipartiteMatching, constructUndirectedConnectivity } from './graph-construction.mjs';

test('matching can replace a previous pair and handles duplicates and isolated vertices', () => {
  const graph = { left: 3, right: 3, edges: [[0, 0], [0, 0], [0, 1], [1, 0]] };
  const witness = constructBipartiteMatching(graph);
  assert.deepEqual(witness.matching, [[0, 1], [1, 0]]);
  assert(verifyBipartiteMatching(graph, witness));
  assert(!verifyBipartiteMatching(graph, { ...witness, matching: [[0, 0], [1, 0]] }));
  for (const [left, right] of [[0, 0], [3, 0], [0, 3]]) {
    const empty = { left, right, edges: [] };
    assert.deepEqual(constructBipartiteMatching(empty), { matching: [],
      leftCover: Array(left).fill(false), rightCover: Array(right).fill(false) });
  }
  assert.throws(() => constructBipartiteMatching(graph, 1), { code: 'RESOURCE_LIMIT' });
  assert.throws(() => constructBipartiteMatching({ ...graph, edges: [Array(2)] }), { code: 'INVALID_PROOF' });
});

test('all 512 three-by-three bipartite graphs agree with exhaustive independent edge-subset search', () => {
  for (let mask = 0; mask < 512; mask++) {
    const edges = [];
    for (let i = 0; i < 9; i++) if (mask & (1 << i)) edges.push([Math.floor(i / 3), i % 3]);
    let best = 0;
    for (let subset = 0; subset < 2 ** edges.length; subset++) {
      const picked = edges.filter((_, j) => subset & (1 << j));
      if (picked.length > best && new Set(picked.map(e => e[0])).size === picked.length
          && new Set(picked.map(e => e[1])).size === picked.length) best = picked.length;
    }
    const graph = { left: 3, right: 3, edges };
    const result = constructBipartiteMatching(graph);
    assert.equal(result.matching.length, best);
    assert(verifyBipartiteMatching(graph, result));
  }
});

test('every simple undirected graph on five vertices agrees with exact separation by subset enumeration', () => {
  const all = [];
  for (let a = 0; a < 5; a++) for (let b = a + 1; b < 5; b++) all.push([a, b]);
  for (let mask = 0; mask < 1024; mask++) {
    const edges = all.filter((_, i) => mask & (1 << i));
    const graph = { vertices: 5, edges };
    const witness = constructUndirectedConnectivity(graph);
    let disconnected = false;
    for (let side = 1; side < 31; side += 2) {
      if (edges.every(([a, b]) => ((side >> a) & 1) === ((side >> b) & 1))) disconnected = true;
    }
    assert.equal(witness.kind, disconnected ? 'disconnected' : 'connected');
    assert(verifyUndirectedConnectivity(graph, witness));
  }
});

test('connectivity preserves input edge IDs including parallel, reversed and self edges', () => {
  const graph = { vertices: 3, edges: [[0, 0], [1, 0], [0, 1], [1, 2]] };
  assert.deepEqual(constructUndirectedConnectivity(graph), { kind: 'connected', tree: [1, 3] });
  assert.deepEqual(constructUndirectedConnectivity({ vertices: 1, edges: [] }), { kind: 'connected', tree: [] });
  assert.throws(() => constructUndirectedConnectivity({ vertices: 0, edges: [] }), { code: 'INVALID_PROOF' });
  assert.throws(() => constructUndirectedConnectivity({ ...graph, edges: [[1, 5]] }), { code: 'INVALID_PROOF' });
  assert.throws(() => constructUndirectedConnectivity(graph, 1), { code: 'RESOURCE_LIMIT' });
});
