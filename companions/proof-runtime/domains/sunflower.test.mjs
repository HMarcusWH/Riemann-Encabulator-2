import assert from 'node:assert/strict';
import test from 'node:test';
import { findSunflowers, verifySunflower } from './sunflower.mjs';

const goal = { source:'pairs', family:[[0,1],[0,2],[0,3],[1,2]], petals:3, uniform:true };
test('FLOWER one triple, distinct IDs, true intersection and nonempty petals', () => {
  const w = {source:'pairs', indices:[0,1,2], core:[0]};
  assert.deepEqual(findSunflowers(goal), [w]);
  assert(verifySunflower(goal,w));
  for (const change of [{indices:[0,1,1]}, {indices:[0,1,3]}, {source:'other'}, {core:[]}])
    assert(!verifySunflower(goal,{...w,...change}));
  assert.throws(() => findSunflowers({...goal, family:[[1],[1]]}));
  assert.deepEqual(findSunflowers({...goal, uniform:false, family:[[0],[0,1],[0,2]]}), []);
});
test('FLOWER support pruning matches exhaustive pair intersections on all nonempty subsets of four symbols', () => {
  const family = Array.from({length:15}, (_,i) => [0,1,2,3].filter(j => (i+1) & (1<<j)));
  const hits = [];
  for (let a=1; a<=15; a++) for (let b=a+1; b<=15; b++) for (let c=b+1; c<=15; c++) {
    const core = a & b;
    if ((a&c) === core && (b&c) === core && ![a,b,c].includes(core)) hits.push([a-1,b-1,c-1]);
  }
  assert.deepEqual(findSunflowers({...goal, family, uniform:false}).map(x => x.indices), hits);
});
