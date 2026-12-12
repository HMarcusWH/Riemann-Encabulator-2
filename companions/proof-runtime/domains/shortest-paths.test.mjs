import assert from 'node:assert/strict';
import test from 'node:test';
import { constructShortestPath, verifyShortestPath } from './shortest-paths.mjs';

const edge = (from, to, weight) => ({ from, to, weight: String(weight) });

test('nonnegative cyclic corridors avoid edge-order-dependent Bellman–Ford passes', () => {
  const vertices = 128;
  const graph = { vertices, edges: Array.from({ length: vertices }, (_, i) =>
    edge(i, (i + 1) % vertices, 1)).reverse() };
  const result = constructShortestPath(graph, 0, vertices - 1, 4_000);
  assert.equal(result.cost, '127');
  assert(verifyShortestPath(graph, 0, vertices - 1, result));
});

test('parallel edges, exact fractions, and negative cycles outside the query corridor', () => {
  const graph = { vertices: 5, edges: [edge(0, 1, 2), edge(0, 1, '1/3'), edge(1, 2, '-1/2'),
    edge(0, 2, 0), edge(0, 3, 0), edge(3, 3, -1), edge(4, 4, -2), edge(4, 2, 0)] };
  const w = constructShortestPath(graph, 0, 2);
  assert.deepEqual(w, { kind: 'shortest', path: [1, 2], cost: '-1/6', potential: ['0', '1/3', '-1/6', null, null] });
  assert(verifyShortestPath(graph, 0, 2, w));
  assert(!verifyShortestPath(graph, 0, 2, { ...w, path: [0, 2] }));
  assert(!verifyShortestPath(graph, 0, 2, { ...w, path: [3], cost: '0', potential: ['0', '1/3', '0', null, null] }));
  assert(!verifyShortestPath(graph, 0, 2, { ...w, potential: ['0', null, '-1/6', null, null] }));
  assert(!verifyShortestPath(graph, 0, 2, { ...w, potential: [...w.potential.slice(0, 4), '0'] }));
});

test('directed cut and reachable negative cycle must bind both endpoints', () => {
  const graph = { vertices: 4, edges: [edge(0, 1, 0), edge(1, 2, 1), edge(2, 1, -2), edge(2, 3, 4)] };
  const w = constructShortestPath(graph, 0, 3);
  assert.equal(w.kind, 'unbounded');
  assert(verifyShortestPath(graph, 0, 3, w));
  assert(!verifyShortestPath(graph, 0, 3, { ...w, entry: [] }));
  assert(!verifyShortestPath(graph, 0, 3, { ...w, exit: [] }));
  assert(!verifyShortestPath(graph, 0, 3, { ...w, cycle: [] }));
  const cut = constructShortestPath(graph, 1, 0);
  assert.deepEqual(cut, { kind: 'unreachable', cut: [false, true, true, true] });
  assert(!verifyShortestPath(graph, 1, 0, { ...cut, cut: [false, true, false, false] }));
});

test('zero-edge walks, negative self loops, malformed inventory, and budgets', () => {
  const graph = { vertices: 1, edges: [] };
  assert.deepEqual(constructShortestPath(graph, 0, 0), { kind: 'shortest', path: [], cost: '0', potential: ['0'] });
  assert.deepEqual(constructShortestPath({ vertices: 1, edges: [edge(0, 0, -1)] }, 0, 0),
    { kind: 'unbounded', entry: [], cycle: [0], exit: [] });
  assert.throws(() => constructShortestPath(graph, 0, 0, 0), { code: 'RESOURCE_LIMIT' });
  assert.throws(() => constructShortestPath({ vertices: 0, edges: [] }, 0, 0), { code: 'INVALID_PROOF' });
  assert.throws(() => constructShortestPath({ vertices: 2, edges: Array(1) }, 0, 1), { code: 'INVALID_PROOF' });
  assert.throws(() => constructShortestPath({ vertices: 2, edges: [edge(0, 2, 1)] }, 0, 1), { code: 'INVALID_PROOF' });
  assert.throws(() => constructShortestPath({ vertices: 129, edges: [] }, 0, 0), { code: 'RESOURCE_LIMIT' });
});

test('all signed simple directed graphs on three vertices agree with exact small Floyd–Warshall', () => {
  const arcs = [[0, 1], [1, 0], [1, 2], [2, 1], [2, 0], [0, 2]];
  for (let code = 0; code < 3 ** arcs.length; code++) {
    let mask = code;
    const graph = { vertices: 3, edges: [] };
    const dist = Array.from({ length: 3 }, (_, i) => Array.from({ length: 3 }, (_, j) => i === j ? 0 : Infinity));
    for (const [from, to] of arcs) {
      const state = mask % 3;
      mask = Math.floor(mask / 3);
      if (!state) continue;
      const weight = state === 1 ? -1 : 2;
      graph.edges.push(edge(from, to, weight));
      dist[from][to] = weight;
    }
    for (let k = 0; k < 3; k++) for (let i = 0; i < 3; i++) for (let j = 0; j < 3; j++) {
      dist[i][j] = Math.min(dist[i][j], dist[i][k] + dist[k][j]);
    }
    for (let s = 0; s < 3; s++) for (let t = 0; t < 3; t++) {
      const unbounded = [0, 1, 2].some(k => dist[s][k] < Infinity && dist[k][k] < 0 && dist[k][t] < Infinity);
      const expected = unbounded ? 'unbounded' : dist[s][t] === Infinity ? 'unreachable' : 'shortest';
      const w = constructShortestPath(graph, s, t);
      assert.equal(w.kind, expected, JSON.stringify({ code, s, t }));
      if (expected === 'shortest') assert.equal(w.cost, String(dist[s][t]));
      assert(verifyShortestPath(graph, s, t, w));
    }
  }
});
