import { array, readRational, record, requireThat } from '../exact.mjs';

export function vertex(value, count, label) {
  requireThat(Number.isSafeInteger(value) && value >= 0 && value < count, label + ' is outside the vertex set');
  return value;
}

/** Read the complete edge inventory. Positions distinguish parallel edges. */
export function readWeightedGraph(value) {
  const { vertices, edges } = record(value, ['vertices', 'edges'], 'weighted graph');
  requireThat(Number.isSafeInteger(vertices) && vertices >= 0, 'invalid vertex count');
  requireThat(Array.isArray(edges), 'expected an edge list');
  requireThat(vertices <= 128 && edges.length <= 1024, 'weighted graph limit exceeded', 'RESOURCE_LIMIT');
  array(edges, edges.length, 'edges');
  return { vertices, edges: edges.map(raw => {
    const { from, to, weight } = record(raw, ['from', 'to', 'weight'], 'weighted edge');
    return { from: vertex(from, vertices, 'edge source'), to: vertex(to, vertices, 'edge endpoint'),
      weight: readRational(weight, 'edge weight') };
  }) };
}

export function graphWork(work = 250_000) {
  requireThat(Number.isSafeInteger(work) && work >= 0 && work <= 1_000_000, 'invalid graph work budget');
  return (amount = 1) => {
    requireThat(amount <= work, 'weighted graph work exhausted', 'RESOURCE_LIMIT');
    work -= amount;
  };
}
