import { isDeepStrictEqual as same } from 'node:util';
import {
  ONE, ZERO, add, array, equal, matrixVector, multiply, readMatrix, readRational,
  readVector, record, requireThat, sameMatrix, writeWireRational,
} from '../exact.mjs';

const bounded = (x, max) => Number.isSafeInteger(x) && x >= 1 && x <= max;
const factorial = n => n ? BigInt(n) * factorial(n - 1) : 1n;

function parse(input) {
  const fields = ['kind','dimension','operators','initial','masks'];
  if (input && Object.hasOwn(input, 'weights')) fields.push('weights');
  const {kind, dimension: n, operators, initial, masks, weights} = record(input, fields, 'word problem');
  requireThat(kind === 'orderedWordSumV1' && bounded(n,24), 'invalid word dimension or kind');
  for (const list of [operators, masks]) {
    requireThat(Array.isArray(list) && bounded(list.length,8), 'invalid letters or slots');
    array(list,list.length,'letters or slots');
  }
  const letters = operators.map(m => readMatrix(m,n,n,'letter'));
  const slots = masks.map(mask => {
    requireThat(Array.isArray(mask) && bounded(mask.length,letters.length), 'bad mask size');
    array(mask,mask.length,'mask');
    requireThat(mask.every((i,k) => Number.isInteger(i) && i >= 0 && i < letters.length && (!k || i > mask[k-1])),
      'mask must have unique ordered letter IDs');
    return mask.slice();
  });
  const count = slots.reduce((n,slot) => n*slot.length,1);
  requireThat(count <= 65536, 'too many words','RESOURCE_LIMIT');
  const scalars = fields.length === 6 ? array(weights,count,'word weights').map(w => readRational(w,'weight')) : null;
  return {letters,slots,scalars,count,x:readVector(initial,n,'initial'),n};
}

function* words(slots, prefix = []) {
  if (prefix.length === slots.length) yield prefix;
  else for (const letter of slots[prefix.length]) yield* words(slots,[...prefix,letter]);
}

// Each group uses a canonical nondecreasing representative. With identical masks
// and unit weights we never construct the other permutations.
function* classes(mask, remaining, prefix = [], start = 0) {
  if (!remaining) yield prefix;
  else for (let i=start; i<mask.length; i++) yield* classes(mask,remaining-1,[...prefix,mask[i]],i);
}

export function evaluateWordSum(input, { route = 'auto', work = 1_000_000 } = {}) {
  requireThat(['auto','ordered_words','grouped_words'].includes(route), 'unknown word route');
  requireThat(Number.isSafeInteger(work) && work >= 0 && work <= 1_000_000, 'invalid work allowance');
  const {letters,slots,scalars,count,x,n} = parse(input);
  let cost = 0;
  function charge(delta) {
    cost += delta;
    requireThat(cost <= work, 'word work exhausted','RESOURCE_LIMIT');
  }
  const key = seq => {
    const counts = Array(letters.length).fill(0);
    for (const letter of seq) counts[letter]++;
    return counts;
  };
  const lookup = new Map();
  function admissible() {
    if (!slots.every(mask => same(mask, slots[0]))) return false;
    const product = (a,b) => a.map(row => b[0].map((_,j) =>
      row.reduce((sum,c,k) => add(sum,multiply(c,b[k][j])),ZERO)));
    for (const i of slots[0]) for (const j of slots[0]) if (i < j) {
      charge(2*n**3);
      if (!sameMatrix(product(letters[i],letters[j]),product(letters[j],letters[i]))) return false;
    }
    if (scalars) {
      let i = 0;
      for (const seq of words(slots)) {
        charge(seq.length);
        const id = key(seq).join(',');
        const w = scalars[i++];
        if (lookup.has(id) && !equal(lookup.get(id),w)) return false;
        lookup.set(id,w);
      }
    }
    return true;
  }
  const grouped = route !== 'ordered_words' && admissible();
  requireThat(grouped || route !== 'grouped_words', 'word grouping conditions failed');
  const total = Array(n).fill(ZERO);
  let terms = 0, covered = 0;
  for (const seq of grouped ? classes(slots[0],slots.length) : words(slots)) {
    charge(n*n*slots.length+n);
    const image = seq.reduce((v,id) => matrixVector(letters[id],v), x);
    let scalar;
    if (grouped) {
      const counts = key(seq);
      const size = counts.reduce((q,k) => q / factorial(k), factorial(seq.length));
      scalar = multiply([size,1n],scalars ? lookup.get(counts.join(',')) : ONE);
      covered += Number(size);
    } else {
      scalar = scalars ? scalars[terms] : ONE;
      covered++;
    }
    for (let i=0;i<n;i++) total[i] = add(total[i],multiply(scalar,image[i]));
    terms++;
  }
  requireThat(covered === count, 'word coverage gap');
  return {route:grouped ? 'grouped_words' : 'ordered_words', value:total.map(x => writeWireRational(x)),
    words:count, terms, work:cost};
}

/** Always replay the original words, even for a grouped proposal. */
export function verifyWordSum(goal, witness, {work} = {}) {
  const {value} = record(witness,['value'],'word witness');
  return same(evaluateWordSum(goal,{route:'ordered_words',work}).value,value);
}
