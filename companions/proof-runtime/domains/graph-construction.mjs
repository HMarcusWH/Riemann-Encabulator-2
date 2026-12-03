import { array, record, requireThat } from '../exact.mjs';
import { verifyBipartiteMatching, verifyUndirectedConnectivity } from './finite.mjs';
import { graphWork, vertex } from './weighted-graphs.mjs';

function sideSize(value, minimum) {
  requireThat(Number.isSafeInteger(value) && value >= minimum, 'invalid vertex count');
  requireThat(value <= 512, 'vertex count exceeds graph capacity', 'RESOURCE_LIMIT');
}

function checkEdges(edges, left, right, charge) {
  requireThat(Array.isArray(edges), 'graph needs an edge inventory');
  requireThat(edges.length <= 2048, 'edge count exceeds graph capacity', 'RESOURCE_LIMIT');
  charge(edges.length + 1);
  array(edges, edges.length, 'graph edges');
  for (const pair of edges) {
    array(pair, 2, 'edge endpoints');
    vertex(pair[0], left, 'first endpoint');
    vertex(pair[1], right, 'second endpoint');
  }
}

/** Build a spanning tree or a complete separating cut on the given undirected multigraph. */
export function constructUndirectedConnectivity(graph, work) {
  const { vertices, edges } = record(graph, ['vertices', 'edges'], 'undirected graph');
  const charge = graphWork(work);
  sideSize(vertices, 1);
  checkEdges(edges, vertices, vertices, charge);
  charge(vertices + edges.length);
  const adjacent = Array.from({ length: vertices }, () => []);
  edges.forEach(([a, b], id) => { adjacent[a].push([b, id]); adjacent[b].push([a, id]); });
  const queue = [0], tree = [], cut = Array(vertices).fill(false);
  cut[0] = true;
  for (let cursor = 0; cursor < queue.length; cursor++) {
    charge();
    for (const [next, id] of adjacent[queue[cursor]]) {
      charge();
      if (cut[next]) continue;
      cut[next] = true;
      tree.push(id);
      queue.push(next);
    }
  }
  const connected = queue.length === vertices;
  const witness = connected ? { kind: 'connected', tree } : { kind: 'disconnected', cut };
  // Every tree edge introduces a fresh vertex. Reserve the existing
  // checker's worst-case number of parent traversals in this discovery order.
  const k = tree.length;
  charge(vertices + edges.length + (connected ? k * (k + 1) / 2 + 2 * k : 0));
  requireThat(verifyUndirectedConnectivity(graph, witness), 'constructed connectivity witness failed replay');
  return witness;
}

// From all exposed left vertices, follow unmatched L→R and matched R→L
// edges. On success flip the augmenting path. Otherwise return the cover
// (L minus reachable left vertices) union (reachable right vertices).
function augmentOrCover(adjacent, leftMate, rightMate, charge) {
  charge(leftMate.length + rightMate.length);
  const seen = leftMate.map(mate => mate < 0);
  const parent = Array(rightMate.length).fill(-1), queue = [];
  seen.forEach((start, i) => { if (start) queue.push(i); });
  for (let cursor = 0; cursor < queue.length; cursor++) {
    const left = queue[cursor];
    charge();
    for (const right of adjacent[left]) {
      charge();
      if (leftMate[left] === right || parent[right] >= 0) continue;
      parent[right] = left;
      const matched = rightMate[right];
      if (matched < 0) {
        let current = right;
        while (current >= 0) {
          charge();
          const previous = parent[current];
          const oldMate = leftMate[previous];
          rightMate[current] = previous;
          leftMate[previous] = current;
          current = oldMate;
        }
        return null;
      }
      if (!seen[matched]) {
        seen[matched] = true;
        queue.push(matched);
      }
    }
  }
  return { leftCover: seen.map(x => !x), rightCover: parent.map(x => x >= 0) };
}

/** Construct a maximum bipartite matching together with an equal-size vertex cover. */
export function constructBipartiteMatching(graph, work) {
  const { left, right, edges } = record(graph, ['left', 'right', 'edges'], 'bipartite graph');
  const charge = graphWork(work);
  sideSize(left, 0);
  sideSize(right, 0);
  checkEdges(edges, left, right, charge);
  charge(left + right + edges.length);
  const adjacent = Array.from({ length: left }, () => []);
  for (const [a, b] of edges) adjacent[a].push(b);
  const leftMate = Array(left).fill(-1), rightMate = Array(right).fill(-1);
  let cover;
  do {
    cover = augmentOrCover(adjacent, leftMate, rightMate, charge);
  } while (!cover);
  const matching = [];
  leftMate.forEach((b, a) => { if (b >= 0) matching.push([a, b]); });
  const witness = { matching, ...cover };
  charge(3 * (left + right + edges.length + matching.length));
  requireThat(verifyBipartiteMatching(graph, witness), 'constructed matching witness failed replay');
  return witness;
}
