// Optional cross-check of the independent Python comparison fixtures.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { verifyTensorCPDecomposition } from '../../../companions/proof-runtime/domains/tensors.mjs';
import { constructShortestPath, verifyShortestPath } from '../../../companions/proof-runtime/domains/shortest-paths.mjs';

const { terms, entries, edges } = JSON.parse(readFileSync(0, 'utf8'));
const target = { shape:[4, 4, 4], entries: entries.map(String) };
const factors = terms.map(term => term.map(row => row.map(String)));
assert.equal(verifyTensorCPDecomposition(target, factors), true);
factors[0][2][0] = '0';
assert.equal(verifyTensorCPDecomposition(target, factors), false);

const graph = { vertices: 8, edges: edges.map(([from, to]) => ({ from, to, weight: '1' })) };
for (let s = 0; s < 8; s++) {
  for (let t = 0; t < 8; t++) {
    if (s === t) continue;
    const witness = constructShortestPath(graph, s, t);
    assert.equal(witness.cost, String((s ^ t).toString(2).replaceAll('0', '').length));
    assert.equal(verifyShortestPath(graph, s, t, witness), true);
    assert.equal(verifyShortestPath(graph, s, t, { ...witness, cost: '512' }), false);
  }
}
