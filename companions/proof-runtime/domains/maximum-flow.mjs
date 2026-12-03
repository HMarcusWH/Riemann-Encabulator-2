import { add, array, positive, readRational, requireThat, subtract, writeWireRational, ZERO } from '../exact.mjs';
import { verifyMaximumFlow } from './certificates.mjs';
import { graphWork, vertex } from './weighted-graphs.mjs';

// Each pair of arcs belongs to one original edge, even for parallel or
// antiparallel edges. Its reverse residual equals the flow on that edge.
/** Construct a directed maximum flow and its source-side minimum cut. */
export function constructMaximumFlow(network, work) {
  const charge = graphWork(work);
  requireThat(network !== null && typeof network === 'object', 'expected a flow network');
  const { vertices, source, sink, edges } = network;
  requireThat(Number.isSafeInteger(vertices) && vertices >= 2, 'invalid vertex count');
  requireThat(vertices <= 512, 'maximum-flow vertex limit exceeded', 'RESOURCE_LIMIT');
  vertex(source, vertices, 'source');
  vertex(sink, vertices, 'sink');
  requireThat(source !== sink, 'source and sink must differ');
  requireThat(Array.isArray(edges), 'expected a directed edge list');
  requireThat(edges.length <= 2048, 'maximum-flow edge limit exceeded', 'RESOURCE_LIMIT');
  charge(vertices + edges.length);
  array(edges, edges.length, 'flow edges');
  const adjacent = Array.from({ length: vertices }, () => []);
  const arcs = [];
  for (const edge of edges) {
    requireThat(edge !== null && typeof edge === 'object', 'expected a flow edge');
    const from = vertex(edge.from, vertices, 'edge source');
    const to = vertex(edge.to, vertices, 'edge endpoint');
    const capacity = readRational(edge.capacity, 'edge capacity');
    requireThat(capacity[0] >= 0n, 'negative capacity');
    const forward = arcs.length;
    adjacent[from].push(forward);
    adjacent[to].push(forward + 1);
    arcs.push({ to, residual: capacity }, { to: from, residual: ZERO });
  }

  const parent = new Int32Array(vertices);
  const queue = new Int32Array(vertices);
  while (true) {
    charge(vertices);
    parent.fill(-1);
    parent[source] = -2;
    queue[0] = source;
    let tail = 1;
    for (let head = 0; head < tail && parent[sink] < 0; head++) {
      for (const id of adjacent[queue[head]]) {
        charge();
        const { to, residual } = arcs[id];
        if (parent[to] !== -1 || !positive(residual)) continue;
        parent[to] = id;
        queue[tail++] = to;
        if (to === sink) break;
      }
    }

    if (parent[sink] < 0) {
      charge(vertices + edges.length);
      const certificate = {
        flows: edges.map((_, i) => writeWireRational(arcs[2 * i + 1].residual, 'edge flow')),
        cut: Array.from(parent, id => id !== -1),
      };
      requireThat(verifyMaximumFlow(network, certificate), 'constructed flow failed independent certificate replay');
      return certificate;
    }

    let bottleneck = arcs[parent[sink]].residual;
    for (let v = sink; v !== source; v = arcs[parent[v] ^ 1].to) {
      charge();
      const available = arcs[parent[v]].residual;
      if (available[0] * bottleneck[1] < bottleneck[0] * available[1]) bottleneck = available;
    }
    for (let v = sink; v !== source; v = arcs[parent[v] ^ 1].to) {
      charge();
      const forward = arcs[parent[v]];
      const reverse = arcs[parent[v] ^ 1];
      forward.residual = subtract(forward.residual, bottleneck);
      reverse.residual = add(reverse.residual, bottleneck);
    }
  }
}
