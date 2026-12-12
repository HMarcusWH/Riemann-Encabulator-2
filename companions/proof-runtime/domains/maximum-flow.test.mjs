import assert from 'node:assert/strict';
import test from 'node:test';
import { verifyMaximumFlow } from './certificates.mjs';
import { constructMaximumFlow } from './maximum-flow.mjs';

const edge = (from, to, capacity = '1') => ({ from, to, capacity });

test('an augmenting path can cancel an earlier edge without crediting its antiparallel mate', () => {
  const graph = { vertices: 6, source: 0, sink: 5, edges: [
    edge(0, 1), edge(0, 2), edge(1, 3), edge(1, 4), edge(2, 3),
    edge(3, 5), edge(4, 5), edge(3, 1, '0'),
  ] };
  const certificate = constructMaximumFlow(graph);
  assert.deepEqual(certificate.flows, ['1','1','0','1','1','1','1','0']);
  assert.deepEqual(certificate.cut, [true,false,false,false,false,false]);
  assert.equal(verifyMaximumFlow(graph, certificate), true);
});

test('parallel capacities, loops, source inflows and fractional bottlenecks preserve edge identities', () => {
  const graph = { vertices: 3, source: 1, sink: 0, edges: [
    edge(1, 2, '1/3'), edge(1, 2, '1/2'), edge(2, 0, '3/4'),
    edge(2, 1, '10'), edge(0, 1, '5'), edge(2, 2, '7'),
  ] };
  const certificate = constructMaximumFlow(graph);
  assert.deepEqual(certificate, { flows:['1/3','5/12','3/4','0','0','0'], cut:[false,true,true] });
  assert.equal(verifyMaximumFlow(graph, certificate), true);
  const disconnected = { ...graph, edges: [edge(1, 2), edge(0, 2)] };
  assert.deepEqual(constructMaximumFlow(disconnected), { flows:['0','0'], cut:[false,true,true] });
});

test('malformed networks, exhaustion and output representability have typed outcomes', () => {
  const graph = { vertices: 2, source: 0, sink: 1, edges: [edge(0, 1)] };
  for (const change of [
    { source: 1 }, { sink: 2 }, { source:'0' }, { edges: Array(1) },
    { edges: [null] }, { edges: [edge(0, 2)] }, { edges: [edge(0, 1, '-1')] },
    { edges: [edge(0, 1, '2/4')] },
  ]) assert.throws(() => constructMaximumFlow({ ...graph, ...change }), { code:'INVALID_PROOF' });
  assert.throws(() => constructMaximumFlow(graph, 1), { code:'RESOURCE_LIMIT' });
  assert.throws(() => constructMaximumFlow({ ...graph, vertices: 513 }), { code:'RESOURCE_LIMIT' });
  assert.throws(() => constructMaximumFlow({ ...graph, edges: Array(2049) }), { code:'RESOURCE_LIMIT' });
  const n = 10n ** 160n;
  const wide = { vertices: 3, source: 0, sink: 2,
    edges: [edge(0, 1, `1/${n}`), edge(0, 1, `1/${n + 1n}`), edge(1, 2)] };
  assert.throws(() => constructMaximumFlow(wide), { code:'RESOURCE_LIMIT' });
});

test('seeded exhaustive minimum cuts and direct conservation agree on directed multigraphs', () => {
  let state = 0x77241aff;
  const random = maximum => {
    state = (Math.imul(state, 1664525) + 1013904223) >>> 0;
    return (state >>> 8) % maximum;
  };
  const half = value => value % 2 === 0 ? String(value / 2) : `${value}/2`;
  for (let trial = 0; trial < 120; trial++) {
    const vertices = 2 + random(5);
    const source = random(vertices);
    const sink = (source + 1 + random(vertices - 1)) % vertices;
    const units = Array.from({ length: random(15) }, () => random(10));
    const edges = units.map(value => edge(random(vertices), random(vertices), half(value)));
    const graph = { vertices, source, sink, edges };
    const certificate = constructMaximumFlow(graph);
    let min = Infinity;
    for (let mask = 0; mask < (1 << vertices); mask++) {
      if (!(mask & (1 << source)) || (mask & (1 << sink))) continue;
      const capacity = edges.reduce((total, { from, to }, i) =>
        total + ((mask & (1 << from)) && !(mask & (1 << to)) ? units[i] : 0), 0);
      min = Math.min(min, capacity);
    }
    const balance = Array(vertices).fill(0);
    for (const [i, flow] of certificate.flows.entries()) {
      const doubled = flow.endsWith('/2') ? Number(flow.slice(0, -2)) : 2 * Number(flow);
      assert.ok(Number.isInteger(doubled) && doubled >= 0 && doubled <= units[i]);
      balance[edges[i].from] += doubled;
      balance[edges[i].to] -= doubled;
    }
    assert.deepEqual(balance, balance.map((_, v) => v === source ? min : v === sink && min ? -min : 0));
    assert.equal(verifyMaximumFlow(graph, certificate), true);
  }
});

test('a single level graph handles parallel unit capacities within the default budget', () => {
  const edges = Array.from({ length: 2048 }, () => edge(0, 1));
  const graph = { vertices: 2, source: 0, sink: 1, edges };
  const witness = constructMaximumFlow(graph);
  assert.deepEqual(witness.flows, Array(edges.length).fill('1'));
  assert(verifyMaximumFlow(graph, witness));
});
