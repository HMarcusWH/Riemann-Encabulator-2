import { ZERO, add, array, equal, positive, readRational, record, requireThat, subtract, writeWireRational } from '../exact.mjs';
import { graphWork, readWeightedGraph, vertex } from './weighted-graphs.mjs';

const less = (a, b) => positive(subtract(b, a));

function prepare(graph, source, target, charge) {
  const { vertices, edges } = readWeightedGraph(graph);
  vertex(source, vertices, 'source');
  vertex(target, vertices, 'target');
  charge(vertices + edges.length);
  const outgoing = Array.from({ length: vertices }, () => []);
  const incoming = Array.from({ length: vertices }, () => []);
  edges.forEach(({ from, to }, i) => { outgoing[from].push(i); incoming[to].push(i); });
  return { vertices, edges, source, target, outgoing, incoming };
}

// BFS includes the origin. A predecessor edge recovers a genuine directed walk.
function explore(g, origin, reverse, charge) {
  const covered = Array(g.vertices).fill(false), parents = Array(g.vertices).fill(-1);
  const queue = [origin];
  covered[origin] = true;
  for (let i = 0; i < queue.length; i++) {
    charge();
    const ids = reverse ? g.incoming[queue[i]] : g.outgoing[queue[i]];
    for (const id of ids) {
      charge();
      const next = reverse ? g.edges[id].from : g.edges[id].to;
      if (covered[next]) continue;
      covered[next] = true;
      parents[next] = id;
      queue.push(next);
    }
  }
  return { covered, parents };
}

function predecessorPath(g, parents, start, end, reverse, charge) {
  const ids = [];
  for (let v = end; v !== start;) {
    charge();
    const id = parents[v];
    requireThat(id >= 0 && ids.length < g.vertices, 'invalid internal path reconstruction');
    ids.push(id);
    v = reverse ? g.edges[id].to : g.edges[id].from;
  }
  return reverse ? ids : ids.reverse();
}

function walk(g, ids, start, charge) {
  requireThat(Array.isArray(ids) && ids.length <= g.vertices, 'invalid walk length');
  array(ids, ids.length, 'edge IDs');
  let end = start, cost = ZERO;
  for (const id of ids) {
    charge();
    requireThat(Number.isSafeInteger(id) && id >= 0 && id < g.edges.length, 'invalid walk edge ID');
    const edge = g.edges[id];
    if (edge.from !== end) return null;
    end = edge.to;
    cost = add(cost, edge.weight);
  }
  return { end, cost };
}

function verify(g, witness, charge) {
  requireThat(witness && typeof witness === 'object', 'expected a shortest-walk witness');
  if (witness.kind === 'unreachable') {
    const { cut } = record(witness, ['kind', 'cut'], 'nonreachability witness');
    array(cut, g.vertices, 'reachable side');
    requireThat(cut.every(x => typeof x === 'boolean'), 'cut entries must be Boolean');
    charge(g.vertices + g.edges.length);
    return cut[g.source] && !cut[g.target] && g.edges.every(e => !cut[e.from] || cut[e.to]);
  }
  if (witness.kind === 'unbounded') {
    const { entry, cycle, exit } = record(witness, ['kind', 'entry', 'cycle', 'exit'], 'negative cycle witness');
    const first = walk(g, entry, g.source, charge);
    if (!first) return false;
    const loop = walk(g, cycle, first.end, charge);
    return loop !== null && loop.end === first.end && less(loop.cost, ZERO)
      && walk(g, exit, first.end, charge)?.end === g.target;
  }
  requireThat(witness.kind === 'shortest', 'unknown shortest-walk witness');
  const { path, cost, potential } = record(witness, ['kind', 'path', 'cost', 'potential'], 'shortest path witness');
  const stated = readRational(cost, 'shortest cost');
  const traveled = walk(g, path, g.source, charge);
  if (traveled?.end !== g.target || !equal(traveled.cost, stated)) return false;
  const forward = explore(g, g.source, false, charge).covered;
  const backward = explore(g, g.target, true, charge).covered;
  array(potential, g.vertices, 'vertex potentials');
  const d = potential.map(p => p === null ? null : readRational(p, 'distance potential'));
  charge(g.vertices + g.edges.length);
  if (!d.every((p, i) => (p !== null) === (forward[i] && backward[i]))) return false;
  return equal(d[g.source], ZERO) && equal(d[g.target], stated)
    && g.edges.every(({ from, to, weight }) => d[from] === null || d[to] === null || !less(add(d[from], weight), d[to]));
}

/** Verify a finite minimum, nonreachability or unboundedness of directed s-to-t walks. */
export function verifyShortestPath(graph, source, target, witness, work) {
  const charge = graphWork(work);
  return verify(prepare(graph, source, target, charge), witness, charge);
}

function dijkstra(outgoing, source, distances, relax, charge) {
  const queue = [{ vertex: source, distance: ZERO }];
  function before(a, b) {
    charge();
    return equal(a.distance, b.distance) ? a.vertex < b.vertex : less(a.distance, b.distance);
  }
  function push(entry) {
    let i = queue.length;
    queue.push(entry);
    while (i > 0) {
      const parent = Math.floor((i - 1) / 2);
      if (!before(entry, queue[parent])) break;
      queue[i] = queue[parent];
      i = parent;
    }
    queue[i] = entry;
  }
  function pop() {
    const next = queue[0], last = queue.pop();
    if (queue.length) {
      let i = 0;
      while (2 * i + 1 < queue.length) {
        let child = 2 * i + 1;
        if (child + 1 < queue.length && before(queue[child + 1], queue[child])) child++;
        if (!before(queue[child], last)) break;
        queue[i] = queue[child];
        i = child;
      }
      queue[i] = last;
    }
    return next;
  }
  while (queue.length) {
    charge();
    const { vertex, distance } = pop();
    if (distance !== distances[vertex]) continue;
    for (const edge of outgoing[vertex]) {
      charge();
      if (relax(edge)) push({ vertex: edge.to, distance: distances[edge.to] });
    }
  }
}

function construct(g, charge) {
  const forward = explore(g, g.source, false, charge);
  if (!forward.covered[g.target]) return { kind: 'unreachable', cut: forward.covered };
  const backward = explore(g, g.target, true, charge);
  const corridor = forward.covered.map((seen, i) => seen && backward.covered[i]);
  const count = corridor.filter(Boolean).length;
  charge(g.edges.length + g.vertices);
  const eligible = g.edges.map((edge, id) => ({ ...edge, id })).filter(e => corridor[e.from] && corridor[e.to]);
  const d = Array(g.vertices).fill(null), parents = Array(g.vertices).fill(-1);
  d[g.source] = ZERO;
  function relax({ from, to, weight, id }) {
    if (d[from] === null) return false;
    const candidate = add(d[from], weight);
    if (d[to] !== null && !less(candidate, d[to])) return false;
    d[to] = candidate;
    parents[to] = id;
    return true;
  }

  charge(g.vertices + eligible.length);
  const outgoing = Array.from({ length: g.vertices }, () => []);
  const indegree = Array(g.vertices).fill(0);
  let nonnegative = true;
  for (const edge of eligible) {
    outgoing[edge.from].push(edge);
    indegree[edge.to]++;
    if (edge.weight[0] < 0n) nonnegative = false;
  }
  charge(g.vertices);
  const ordered = indegree.flatMap((degree, i) => corridor[i] && degree === 0 ? [i] : []);
  for (let i = 0; i < ordered.length; i++) {
    for (const { to } of outgoing[ordered[i]]) {
      charge();
      if (--indegree[to] === 0) ordered.push(to);
    }
  }

  let improved = -1;
  if (ordered.length === count) {
    for (const vertex of ordered) {
      for (const edge of outgoing[vertex]) {
        charge();
        relax(edge);
      }
    }
  } else if (nonnegative) {
    dijkstra(outgoing, g.source, d, relax, charge);
  } else {
    for (let pass = 0; pass < count; pass++) {
      improved = -1;
      for (const edge of eligible) {
        charge();
        if (relax(edge)) improved = edge.to;
      }
      if (improved < 0) break;
    }
  }
  if (improved < 0) {
    return { kind: 'shortest', path: predecessorPath(g, parents, g.source, g.target, false, charge),
      cost: writeWireRational(d[g.target]), potential: d.map(x => x === null ? null : writeWireRational(x)) };
  }
  // An improvement on the last pass has a negative predecessor cycle.
  let pivot = improved;
  for (let i = 0; i < count; i++) {
    charge();
    pivot = g.edges[parents[pivot]].from;
  }
  const cycle = [];
  let current = pivot;
  do {
    charge();
    const id = parents[current];
    cycle.push(id);
    current = g.edges[id].from;
  } while (current !== pivot && cycle.length <= count);
  requireThat(current === pivot, 'invalid internal negative-cycle reconstruction');
  return { kind: 'unbounded',
    entry: predecessorPath(g, forward.parents, g.source, pivot, false, charge),
    cycle: cycle.reverse(), exit: predecessorPath(g, backward.parents, g.target, pivot, true, charge) };
}

/** Bounded Bellmanâ€“Ford on exactly the vertices lying on some s-to-t walk. */
export function constructShortestPath(graph, source, target, work) {
  const charge = graphWork(work);
  const prepared = prepare(graph, source, target, charge);
  const candidate = construct(prepared, charge);
  requireThat(verify(prepared, candidate, charge), 'constructed shortest-walk witness failed replay');
  return candidate;
}
