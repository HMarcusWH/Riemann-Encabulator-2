# Constructing flow, matching and connectivity witnesses

Each constructor accepts a finite graph and an optional integer work limit
(default 250,000, maximum 1,000,000). It validates the complete edge list,
uses deterministic input order, and returns a witness rechecked against the
original graph. Reaching the workload or representation limit raises
`RESOURCE_LIMIT`. Each edge list contains at most 2,048 entries.

| Constructor | Input and witness |
| --- | --- |
| `constructMaximumFlow(network, work?)` in `domains/maximum-flow` | Supply `{ vertices, source, sink, edges }` on 2–512 vertices, with distinct terminals and directed `{ from, to, capacity }` edges. Capacities are nonnegative canonical rational strings. Exact Edmonds–Karp returns `{ flows, cut }`, one rational flow per original edge and Boolean source-side membership for every vertex. |
| `constructBipartiteMatching(graph, work?)` in `domains/graph-construction` | Supply `{ left, right, edges }` with 0–512 vertices per side and ordered `[leftIndex, rightIndex]` pairs. Deterministic augmenting paths yield `{ matching, leftCover, rightCover }`. The matching consists of disjoint original endpoint pairs and the Boolean cover has equal size. |
| `constructUndirectedConnectivity(graph, work?)` in `domains/graph-construction` | Supply `{ vertices, edges }` with 1–512 vertices and undirected endpoint pairs. Breadth-first traversal returns `{ kind: 'connected', tree }` with original edge positions or `{ kind: 'disconnected', cut }` with Boolean membership for the component of vertex zero. |

```js
import assert from 'node:assert/strict';
import { constructMaximumFlow } from '@riemann-encabulator/proof-runtime/domains/maximum-flow';
import { verifyMaximumFlow } from '@riemann-encabulator/proof-runtime/domains/certificates';

const network = { vertices: 2, source: 0, sink: 1, edges: [
  { from: 0, to: 1, capacity: '1/3' }, { from: 0, to: 1, capacity: '1/2' },
] };
const witness = constructMaximumFlow(network);
assert.deepEqual(witness.flows, ['1/3', '1/2'], 'Both parallel edges should be saturated');
assert.deepEqual(witness.cut, [true, false], 'Only the source belongs on the source side');
assert.equal(verifyMaximumFlow(network, witness), true, 'Flow and cut failed replay');
```

Parallel or antiparallel directed edges retain separate capacity and flow.
Each edge has its own reverse residual arc, so an augmenting path can cancel
earlier flow. Individual output flows must fit the checker's 256-digit
scalar-component limit. In the bipartite graph duplicate pairs represent the
same matching choice. For undirected connectivity self loops and parallel
edges preserve their original positions. Use `verifyBipartiteMatching` and
`verifyUndirectedConnectivity` from `domains/finite` to replay the other
witnesses. All vertex labels and edge positions are zero-based.
