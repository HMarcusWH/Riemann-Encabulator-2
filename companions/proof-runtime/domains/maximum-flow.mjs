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

  const level = new Int32Array(vertices);
  const current = new Int32Array(vertices);
  const queue = new Int32Array(vertices);

  // The admissible residual graph is acyclic because levels strictly increase.
  function send(vertex, limit) {
    if (vertex === sink) return limit;
    while (current[vertex] < adjacent[vertex].length) {
      charge();
      const id = adjacent[vertex][current[vertex]];
      const forward = arcs[id];
      if (level[forward.to] === level[vertex] + 1 && positive(forward.residual)) {
        const available = forward.residual;
        const bottleneck = limit === null || available[0] * limit[1] < limit[0] * available[1]
          ? available : limit;
        const pushed = send(forward.to, bottleneck);
        if (positive(pushed)) {
          forward.residual = subtract(available, pushed);
          const reverse = arcs[id ^ 1];
          reverse.residual = add(reverse.residual, pushed);
          return pushed;
        }
      }
      current[vertex]++;
    }
    return ZERO;
  }

  while (true) {
    charge(vertices);
    level.fill(-1);
    level[source] = 0;
    queue[0] = source;
    let tail = 1;
    for (let head = 0; head < tail; head++) {
      const vertex = queue[head];
      if (level[sink] >= 0 && level[vertex] >= level[sink]) break;
      for (const id of adjacent[vertex]) {
        charge();
        const { to, residual } = arcs[id];
        if (level[to] !== -1 || !positive(residual)) continue;
        level[to] = level[vertex] + 1;
        queue[tail++] = to;
      }
    }

    if (level[sink] < 0) {
      charge(vertices + edges.length);
      const certificate = {
        flows: edges.map((_, i) => writeWireRational(arcs[2 * i + 1].residual, 'edge flow')),
        cut: Array.from(level, distance => distance >= 0),
      };
      requireThat(verifyMaximumFlow(network, certificate), 'constructed flow failed independent certificate replay');
      return certificate;
    }

    charge(vertices);
    current.fill(0);
    while (positive(send(source, null))) {
      // Continue until the entire level graph is blocked.
    }
  }
}
