import assert from 'node:assert/strict';
import test from 'node:test';
import {
  constructMinimumSpanningForest, constructMinimumSpanningTree,
  verifyMinimumSpanningForest, verifyMinimumSpanningTree,
} from './spanning-trees.mjs';

const edge = (from, to, weight) => ({ from, to, weight });
const graph = { vertices: 5, edges: [
  edge(0, 0, '-99'), edge(0, 1, '1/3'), edge(1, 0, '1/3'),
  edge(1, 2, '-1'), edge(0, 2, '1/2'), edge(4, 3, '0'),
] };

test('spans each component, ignores loops, and accepts any equal-weight parallel choice', () => {
  const forest = constructMinimumSpanningForest(graph);
  assert.deepEqual(forest, { edgeIds: [1, 3, 5], weight: '-2/3' });
  assert.equal(verifyMinimumSpanningForest(graph, forest), true);
  assert.equal(verifyMinimumSpanningForest(graph, { ...forest, edgeIds: [5, 3, 2] }), true);
  assert.equal(constructMinimumSpanningTree(graph), null);
  assert.equal(verifyMinimumSpanningTree(graph, forest), false);
  for (const bad of [
    { edgeIds: [1, 2, 5], weight: '2/3' }, { edgeIds: [3, 4, 5], weight: '-1/2' },
    { edgeIds: [1, 3], weight: '-2/3' }, { edgeIds: [1, 1, 5], weight: '2/3' },
    { edgeIds: [0, 3, 5], weight: '-100' }, { ...forest, weight: '0' },
  ]) assert.equal(verifyMinimumSpanningForest(graph, bad), false);
});

test('empty forest and singleton tree have exact zero weight; an empty tree is unavailable', () => {
  const empty = { vertices: 0, edges: [] };
  const singleton = { vertices: 1, edges: [edge(0, 0, '-4')] };
  const witness = { edgeIds: [], weight: '0' };
  assert.deepEqual(constructMinimumSpanningForest(empty), witness);
  assert.equal(verifyMinimumSpanningForest(empty, witness), true);
  assert.equal(constructMinimumSpanningTree(empty), null);
  assert.equal(verifyMinimumSpanningTree(empty, witness), false);
  assert.deepEqual(constructMinimumSpanningTree(singleton), witness);
  assert.equal(verifyMinimumSpanningTree(singleton, witness), true);
});

test('bounded construction and verification reject invalid graph and witness representations', () => {
  for (const build of [constructMinimumSpanningForest, constructMinimumSpanningTree]) {
    assert.throws(() => build(graph, 1), { code: 'RESOURCE_LIMIT' });
    assert.throws(() => build({ vertices: 129, edges: [] }), { code: 'RESOURCE_LIMIT' });
    assert.throws(() => build({ vertices: 2, edges: [edge(0, 2, '1')] }), { code: 'INVALID_PROOF' });
  }
  const connected = { vertices: 3, edges: [edge(0, 1, '1'), edge(1, 2, '1')] };
  const witness = constructMinimumSpanningTree(connected);
  for (const verify of [verifyMinimumSpanningTree, verifyMinimumSpanningForest]) {
    assert.throws(() => verify(connected, witness, 1), { code: 'RESOURCE_LIMIT' });
    for (const edgeIds of [[0, 2], [0, -1], [0, '1'], Array(2)]) {
      assert.throws(() => verify(connected, { ...witness, edgeIds }), { code: 'INVALID_PROOF' });
    }
  }
});

test('large exact rationals preserve order and support an output wider than a graph weight', () => {
  const N = 10n ** 255n;
  const p = (N - 1n).toString();
  const q = N.toString();
  const precision = { vertices: 3, edges: [
    edge(0, 1, `${p}/${q}`), edge(0, 2, '1'), edge(1, 2, `${p}/${q}`),
  ] };
  assert.deepEqual(constructMinimumSpanningTree(precision).edgeIds, [0, 2]);
  const weight = '9'.repeat(256);
  const large = { vertices: 3, edges: [edge(0, 1, weight), edge(1, 2, weight)] };
  const witness = constructMinimumSpanningTree(large);
  assert.equal(witness.weight, (BigInt(weight) * 2n).toString());
  assert.equal(witness.weight.length, 257);
  assert.equal(verifyMinimumSpanningTree(large, witness), true);
});

// Independent subset oracle: transitive closure determines the original
// components. A spanning subset with V-C edges is a forest.
function partition(vertices, edges) {
  const reachable = Array.from({ length: vertices }, (_, i) =>
    Array.from({ length: vertices }, (_, j) => i === j));
  for (const { from, to } of edges) reachable[from][to] = reachable[to][from] = true;
  for (let k = 0; k < vertices; k++) {
    for (let i = 0; i < vertices; i++) {
      for (let j = 0; j < vertices; j++) reachable[i][j] ||= reachable[i][k] && reachable[k][j];
    }
  }
  return reachable.map(row => row.indexOf(true));
}

const half = numerator => numerator % 2 === 0 ? String(numerator / 2) : `${numerator}/2`;

test('seeded exhaustive subset oracle checks connected and disconnected multigraphs with ties', () => {
  let state = 0xe7d31ac5;
  const random = bound => {
    state = (Math.imul(state, 1664525) + 1013904223) >>> 0;
    return (state >>> 8) % bound;
  };
  for (let trial = 0; trial < 80; trial++) {
    const vertices = 1 + random(5);
    const costs = Array.from({ length: random(8) }, () => random(9) - 4);
    const edges = costs.map(cost => edge(random(vertices), random(vertices), half(cost)));
    const input = { vertices, edges };
    const components = partition(vertices, edges);
    const count = new Set(components).size;
    const candidates = Array.from({ length: 1 << edges.length }, (_, mask) => {
      const edgeIds = edges.flatMap((_, i) => mask & (1 << i) ? [i] : []);
      const forest = edgeIds.length === vertices - count && partition(vertices, edgeIds.map(i => edges[i]))
        .every((label, i) => label === components[i]);
      return { edgeIds, forest, cost: edgeIds.reduce((sum, i) => sum + costs[i], 0) };
    });
    const minimum = Math.min(...candidates.filter(candidate => candidate.forest).map(candidate => candidate.cost));
    const built = constructMinimumSpanningForest(input);
    assert.equal(built.weight, half(minimum));
    assert.equal(verifyMinimumSpanningForest(input, built), true);
    assert.deepEqual(constructMinimumSpanningTree(input), count === 1 ? built : null);
    for (const { edgeIds, forest, cost } of candidates) {
      const witness = { edgeIds, weight: half(cost) };
      assert.equal(verifyMinimumSpanningForest(input, witness), forest && cost === minimum);
      assert.equal(verifyMinimumSpanningTree(input, witness), count === 1 && forest && cost === minimum);
    }
  }
});
