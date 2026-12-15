import test from 'node:test';
import assert from 'node:assert/strict';
import { contractTensors } from './finite.mjs';
import { permuteTensorAxes } from './tensors.mjs';
import { constructBipartiteMatching } from './graph-construction.mjs';
import { projectSharedLabel, verifySharedProjection, swapInvariant, verifyActiveSlots } from './shared-labels.mjs';

test('SHARED synchronized signs, independent diagonal formula and one broken leg', () => {
  const x = { shape: [4, 4], entries: Array.from({ length: 16 }, (_, i) => String(i)) };
  const diagonal = v => ({ shape: [4, 4], entries: x.entries.map((_, i) => i % 5 === 0 ? v : '0') });
  assert.deepEqual(projectSharedLabel(x), diagonal('15/2'));
  // An extra sign in the second leg is a column flip before the common action.
  const damaged = { ...x, entries: x.entries.map((v, i) => i % 4 === 1 ? String(-Number(v)) : v) };
  const broken = projectSharedLabel(damaged);
  assert.deepEqual(broken, diagonal('5'));
  assert.equal(verifySharedProjection(x, broken), false);
  assert.throws(() => projectSharedLabel({shape: [7,7], entries: []}), {code:'RESOURCE_LIMIT'});
});

test('SWAP agrees with every tiny determinant and catches a whole-copy swap', () => {
  let yes = 0, no = 0, missed = 0;
  for (let index = 0; index < 81; index++) {
    const [a, b, c, d] = Array.from({ length: 4 }, (_, j) => Math.floor(index / 3 ** j) % 3 - 1);
    const x = { shape: [2, 2], entries: [a,b,c,d].map(String) };
    const accepted = swapInvariant(x);
    assert.equal(accepted, a*d === b*c);
    if (accepted) yes++;
    else {
      no++;
      const both = contractTensors(x, x, []);
      if (permuteTensorAxes(both, [2,3,0,1]).entries.join() === both.entries.join()) missed++;
    }
  }
  assert.deepEqual([yes,no,missed], [33,48,48]);
});

test('SHARED saturates all 22 small active sets, rejects slot reuse and a maximum shortfall', () => {
  const pairs = [[0,1],[0,2],[0,3],[1,2],[1,3],[2,3]];
  let count = 0;
  for (let mask = 0; mask < 64; mask++) {
    const choices = pairs.filter((_, i) => mask & (1 << i));
    if (choices.length > 2) continue;
    const g = {left: choices.length, right: 4, edges: choices.flatMap((xs, i) => xs.map(j => [i,j]))};
    const w = constructBipartiteMatching(g);
    assert(verifyActiveSlots(g, w));
    if (mask === 3) assert(!verifyActiveSlots(g, {...w, matching:[[0,0],[1,0]]}));
    count++;
  }
  assert.equal(count, 22);
  const graph = {left: 2, right: 1, edges:[[0,0],[1,0]]};
  assert(!verifyActiveSlots(graph, constructBipartiteMatching(graph)));
});
