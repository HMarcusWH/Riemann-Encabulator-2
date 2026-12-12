# Exact weighted graphs

Supply a complete graph as `{ vertices, edges }` with vertex labels from
zero through `vertices - 1`. Every edge has `{ from, to, weight }`. An edge ID
is its position in that array, so parallel edges remain distinct. Weights,
potentials, and total costs use canonical rational strings. Bounds are
128 vertices, 1,024 edges, 256 decimal digits per input scalar component,
and the shared exact arithmetic limits. Work defaults to 250,000 units,
with an optional integer limit between zero and 1,000,000. Resource
exhaustion raises `RESOURCE_LIMIT`.

Shortest-walk distances and potentials must fit the scalar input limit for
independent replay. Spanning witnesses may report a wider total weight:
the verifier recomputes the sum and compares its canonical encoding directly.

## Directed shortest walks

```js
import assert from 'node:assert/strict';
import { constructShortestPath, verifyShortestPath } from '@riemann-encabulator/proof-runtime/domains/shortest-paths';

const graph = { vertices: 3, edges: [
  { from: 0, to: 1, weight: '1/3' },
  { from: 1, to: 2, weight: '-1/2' },
  { from: 0, to: 2, weight: '1' },
] };
const witness = constructShortestPath(graph, 0, 2);
assert.equal(witness.kind, 'shortest', 'Expected a finite shortest walk');
assert.deepEqual(witness.path, [0, 1], 'The shortest walk should use the first two edges');
assert.equal(witness.cost, '-1/6', 'Expected cost 1/3 − 1/2');
assert.equal(verifyShortestPath(graph, 0, 2, witness), true, 'Path and potential failed replay');
```

Both functions accept a work limit as their last optional argument.
`constructShortestPath` uses Bellman–Ford on exactly those vertices reachable
from the source that can also reach the target. Each returned witness passes
the checker within the constructor's work budget. The checker validates
the full submitted graph and handles three claim types.

| Witness | Checked proposition |
| --- | --- |
| `{ kind: 'shortest', path, cost, potential }` | The directed edge IDs form a source-to-target walk with the stated cost. A rational potential on every vertex in the query corridor bounds all such walk costs from below. Potential entries outside the corridor must be `null`. |
| `{ kind: 'unreachable', cut }` | A Boolean vertex set contains the source, excludes the target, and is closed under every outgoing edge. |
| `{ kind: 'unbounded', entry, cycle, exit }` | A directed entry walk reaches a strictly negative closed walk. A directed exit walk from the same vertex reaches the target. Repeating the cycle proves that costs are unbounded below. |

The empty walk has zero cost. A negative cycle outside the query corridor
cannot affect the answer. Each witness walk has at most as many edges as
there are vertices. Verification returns `false` on wrong mathematical
evidence. Invalid object shapes or indices raise a typed input error.

## Undirected spanning trees and forests

Import `constructMinimumSpanningForest`, `constructMinimumSpanningTree`,
`verifyMinimumSpanningForest`, and `verifyMinimumSpanningTree` from
`@riemann-encabulator/proof-runtime/domains/spanning-trees`. Edges are
undirected here. A witness has `{ edgeIds, weight }`. Forests span every
connected component of the supplied graph, including isolated vertices.
The tree constructor returns `null` for disconnected or empty graphs. The
empty graph has an empty forest of weight zero. Each verifier
takes the graph, a witness, and an optional work limit.

Prim's algorithm constructs candidates with exact rational comparisons and
breaks ties by the original edge ID. It starts again at the least unseen
vertex when a component ends.
The checker verifies the submitted edges, total cost, spanning property
and acyclicity. For each additional non-loop edge it tests the cycle
inequality on the unique tree path. Equal edge weights permit multiple
minimizers. A repeated input edge ID cannot be counted twice.
