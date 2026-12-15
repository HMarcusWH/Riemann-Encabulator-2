import { isDeepStrictEqual as same } from 'node:util';
import { array, record, requireThat } from '../exact.mjs';

function familyOf(goal) {
  const { source, family, petals, uniform } = record(goal, ['source','family','petals','uniform'], 'sunflower goal');
  requireThat(typeof source === 'string' && source.length > 0 && source.length <= 128, 'bad source ID');
  requireThat(Array.isArray(family) && family.length <= 16, 'family size', 'RESOURCE_LIMIT');
  array(family, family.length, 'family');
  requireThat(Number.isInteger(petals) && petals >= 2 && petals <= 16, 'invalid petal count');
  requireThat(typeof uniform === 'boolean', 'uniformity flag required');
  const keys = new Set();
  return family.map(member => {
    requireThat(Array.isArray(member) && member.length > 0 && member.length <= 64, 'bad member size');
    array(member, member.length, 'member');
    requireThat(member.every((x,i) => Number.isSafeInteger(x) && x >= 0 && (!i || member[i-1] < x)),
      'members must be sorted sets of natural numbers');
    requireThat(!uniform || member.length === family[0].length, 'nonuniform family');
    const key = member.join(',');
    requireThat(!keys.has(key), 'repeated member');
    keys.add(key);
    return new Set(member);
  });
}

function flower(goal, sets, indices) {
  const core = [...sets[indices[0]]].filter(x => indices.every(i => sets[i].has(x)));
  const residual = new Set();
  for (const i of indices) {
    if (sets[i].size === core.length) return null;
    for (const x of sets[i]) if (!core.includes(x)) {
      if (residual.has(x)) return null;
      residual.add(x);
    }
  }
  return { source: goal.source, indices, core };
}

export function verifySunflower(goal, witness) {
  const sets = familyOf(goal);
  const { indices } = record(witness, ['source','indices','core'], 'sunflower witness');
  array(indices, goal.petals, 'indices');
  if (!indices.every((x,i) => Number.isInteger(x) && x >= 0 && x < sets.length && (!i || indices[i-1] < x))) return false;
  return same(flower(goal, sets, indices), witness);
}

/** Enumerate unordered subfamilies. The first pair fixes the common intersection. */
export function findSunflowers(goal) {
  const sets = familyOf(goal);
  const results = [];
  function visit(indices, core) {
    if (indices.length === goal.petals) {
      const candidate = flower(goal, sets, indices);
      if (candidate) results.push(candidate);
      return;
    }
    for (let i = (indices.at(-1) ?? -1) + 1; i <= sets.length - goal.petals + indices.length; i++) {
      const common = j => [...sets[i]].filter(x => sets[j].has(x));
      if (core && !indices.every(j => same(common(j), core))) continue;
      visit([...indices, i], indices.length === 1 ? common(indices[0]) : core);
    }
  }
  visit([], null);
  return results;
}
