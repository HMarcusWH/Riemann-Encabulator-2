import { add, array, record, requireThat, writeRational, ZERO } from '../exact.mjs';
import { graphWork, readWeightedGraph, vertex } from './weighted-graphs.mjs';

// Each input numerator and denominator is bounded by the graph parser.
const less = ([a, b], [c, d]) => a * d < c * b;

function adjacency(vertices, edges, ids, charge) {
  const adjacent = Array.from({ length: vertices }, () => []);
  for (const id of ids) {
    charge();
    const { from, to } = edges[id];
    adjacent[from].push([to, id]);
    adjacent[to].push([from, id]);
  }
  return adjacent;
}

function totalWeight(edges, selected, charge) {
  let total = ZERO;
  for (let id = 0; id < edges.length; id++) {
    charge();
    if (selected.has(id)) total = add(total, edges[id].weight);
  }
  return writeRational(total);
}

function construct(graph, tree, work) {
  const charge = graphWork(work);
  const { vertices, edges } = readWeightedGraph(graph);
  const adjacent = adjacency(vertices, edges, edges.keys(), charge);
  const visited = new Uint8Array(vertices);
  const best = new Int32Array(vertices).fill(-1);
  const selected = new Set();
  const cheaper = (id, other) => other < 0 || less(edges[id].weight, edges[other].weight)
    || (!less(edges[other].weight, edges[id].weight) && id < other);

  // Prim's algorithm restarts at the smallest unseen vertex of each component.
  for (let count = 0; count < vertices; count++) {
    let first = -1;
    let next = -1;
    for (let v = 0; v < vertices; v++) {
      charge();
      if (visited[v]) continue;
      if (first < 0) first = v;
      if (best[v] >= 0 && (next < 0 || cheaper(best[v], best[next]))) next = v;
    }
    if (next < 0) {
      if (tree && count > 0) return null;
      next = first;
    } else {
      selected.add(best[next]);
    }
    visited[next] = 1;
    for (const [v, id] of adjacent[next]) {
      charge();
      if (!visited[v] && cheaper(id, best[v])) best[v] = id;
    }
  }
  if (tree && vertices === 0) return null;
  return { edgeIds: [...selected], weight: totalWeight(edges, selected, charge) };
}

export function constructMinimumSpanningForest(graph, work) {
  return construct(graph, false, work);
}

export function constructMinimumSpanningTree(graph, work) {
  return construct(graph, true, work);
}

// Discover the components of the submitted forest independently of construction.
// The parent edge ID distinguishes parallel edges from a reverse traversal.
function forestComponents(adjacent, charge) {
  const component = new Int32Array(adjacent.length).fill(-1);
  for (let root = 0; root < adjacent.length; root++) {
    charge();
    if (component[root] >= 0) continue;
    component[root] = root;
    const pending = [[root, -1]];
    while (pending.length) {
      const [node, parentEdge] = pending.pop();
      for (const [next, id] of adjacent[node]) {
        charge();
        if (id === parentEdge) continue;
        if (component[next] >= 0) return null;
        component[next] = root;
        pending.push([next, id]);
      }
    }
  }
  return component;
}

function verify(graph, witness, tree, work) {
  const charge = graphWork(work);
  const { vertices, edges } = readWeightedGraph(graph);
  const { edgeIds, weight } = record(witness, ['edgeIds', 'weight'], 'spanning witness');
  requireThat(typeof weight === 'string', 'spanning weight must be a rational string');
  requireThat(Array.isArray(edgeIds), 'spanning edge IDs must be an array');
  if (edgeIds.length > Math.max(vertices - 1, 0) || (tree && edgeIds.length !== vertices - 1)) return false;
  array(edgeIds, edgeIds.length, 'spanning edge IDs');
  for (const id of edgeIds) {
    charge();
    vertex(id, edges.length, 'spanning edge ID');
  }
  const selected = new Set(edgeIds);
  if (selected.size !== edgeIds.length || weight !== totalWeight(edges, selected, charge)) return false;
  const adjacent = adjacency(vertices, edges, selected, charge);
  const component = forestComponents(adjacent, charge);
  if (!component) return false;

  // Every omitted edge must have a path in the submitted forest, with every
  // path edge no heavier than the omitted edge (the fundamental cycle test).
  const queries = Array.from({ length: vertices }, () => []);
  for (let id = 0; id < edges.length; id++) {
    charge();
    const { from, to } = edges[id];
    if (component[from] !== component[to]) return false;
    if (!selected.has(id) && from !== to) queries[from].push(id);
  }
  const maximum = Array(vertices);
  for (let root = 0; root < vertices; root++) {
    charge();
    if (!queries[root].length) continue;
    maximum[root] = null;
    const pending = [[root, -1]];
    while (pending.length) {
      const [node, parentEdge] = pending.pop();
      for (const [next, id] of adjacent[node]) {
        charge();
        if (id === parentEdge) continue;
        const weight = edges[id].weight;
        maximum[next] = maximum[node] === null || less(maximum[node], weight) ? weight : maximum[node];
        pending.push([next, id]);
      }
    }
    for (const id of queries[root]) {
      charge();
      if (less(edges[id].weight, maximum[edges[id].to])) return false;
    }
  }
  return true;
}

export function verifyMinimumSpanningForest(graph, witness, work) {
  return verify(graph, witness, false, work);
}

export function verifyMinimumSpanningTree(graph, witness, work) {
  return verify(graph, witness, true, work);
}
