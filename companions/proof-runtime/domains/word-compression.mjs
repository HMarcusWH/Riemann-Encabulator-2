import { isDeepStrictEqual as same } from 'node:util';
import {
  ONE, ZERO, add, array, equal, matrixVector, multiply, readMatrix, readRational,
  readVector, record, requireThat, sameMatrix, writeRational, writeWireRational,
} from '../exact.mjs';

const bounded = (x, max) => Number.isSafeInteger(x) && x >= 1 && x <= max;
const factorial = n => n ? BigInt(n) * factorial(n - 1) : 1n;

function parse(input, route) {
  const fields = ['kind','dimension','operators','initial','masks'];
  const flat = input && Object.hasOwn(input, 'weights');
  const weightedSlots = input && Object.hasOwn(input, 'slotWeights');
  requireThat(!(flat && weightedSlots), 'choose either weights or slotWeights');
  if (flat) fields.push('weights');
  if (weightedSlots) fields.push('slotWeights');
  const {kind, dimension: n, operators, initial, masks, weights, slotWeights} = record(input, fields, 'word problem');
  requireThat(kind === 'orderedWordSumV1' && bounded(n,24), 'invalid word dimension or kind');
  for (const [list, limit] of [[operators,8],[masks,10]]) {
    requireThat(Array.isArray(list) && bounded(list.length,limit), 'invalid letters or slots');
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
  requireThat(count <= 1_048_576, 'too many words','RESOURCE_LIMIT');
  const large = slots.length > 8 || count > 65_536;
  requireThat(!flat || !large, 'outside flat weight limits','RESOURCE_LIMIT');
  const compose = route === 'slot_sum_words' || (route === 'auto' && (large || weightedSlots));
  requireThat(!flat || !compose, 'flat weights cannot use slot sums');
  requireThat(compose || !large, 'outside ordered enumeration profile','RESOURCE_LIMIT');
  requireThat(compose || !weightedSlots, 'slotWeights require slot sums');
  const scalars = flat ? array(weights,count,'word weights').map(w => readRational(w,'weight')) : null;
  const factors = weightedSlots ? array(slotWeights,slots.length,'slotWeights')
    .map((row,t) => readVector(row,slots[t].length,'slotWeights row')) : null;
  return {letters,slots,scalars,factors,compose,count,x:readVector(initial,n,'initial'),n};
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

function meter(work) {
  requireThat(Number.isSafeInteger(work) && work >= 0 && work <= 1_000_000, 'invalid work allowance');
  let cost = 0;
  return (delta = 0) => {
    cost += delta;
    requireThat(cost <= work, 'word work exhausted','RESOURCE_LIMIT');
    return cost;
  };
}

// Keep computed coordinates distinct from the 256-digit input literals. The
// discovery checker allows 12,288 bits for each reduced prefix component.
function prefixVector(v) {
  return v.map(q => {
    requireThat(q.every(k => ((k < 0n ? -k : k) >> 12_288n) === 0n),
      'prefix coordinate exceeds the output budget','RESOURCE_LIMIT');
    return writeRational(q);
  });
}

// Construct a single operator for each mask, in the supplied chronological order.
function composeSlots({letters,slots,factors,count,x,n}, charge) {
  const prefixes = [];
  let terms = 0;
  for (const [t,mask] of slots.entries()) {
    charge((mask.length + 1)*n*n);
    const combined = Array.from({length:n}, () => Array(n).fill(ZERO));
    for (const [k,id] of mask.entries()) {
      terms++;
      for (let i=0;i<n;i++) for (let j=0;j<n;j++) {
        const entry = letters[id][i][j];
        combined[i][j] = add(combined[i][j], factors ? multiply(factors[t][k],entry) : entry);
      }
    }
    x = matrixVector(combined,x);
    prefixes.push(prefixVector(x));
  }
  const value = prefixes.pop();
  return {route:'slot_sum_words',value,prefixes,words:count,terms,work:charge()};
}

// Check each prefix independently by applying the individual operators to the
// recomputed previous sum. The witness never supplies the next input vector.
function verifySlots(goal, witness, charge) {
  const {prefixes,value} = record(witness,['prefixes','value'],'slot witness');
  const {letters,slots,factors,x,n} = parse(goal,'slot_sum_words');
  array(prefixes,slots.length-1,'prefixes');
  let previous = x;
  for (const [t,mask] of slots.entries()) {
    charge(mask.length*(n*n+n));
    const sum = Array(n).fill(ZERO);
    for (const [k,id] of mask.entries()) {
      const image = matrixVector(letters[id],previous);
      const weight = factors ? factors[t][k] : ONE;
      for (let j=0;j<n;j++) sum[j] = add(sum[j],multiply(weight,image[j]));
    }
    const claim = t === prefixes.length ? value : prefixes[t];
    if (!same(prefixVector(sum),claim)) return false;
    previous = sum;
  }
  return true;
}

export function evaluateWordSum(input, { route = 'auto', work = 1_000_000 } = {}) {
  requireThat(['auto','ordered_words','grouped_words','slot_sum_words'].includes(route), 'unknown word route');
  const charge = meter(work);
  const parsed = parse(input,route);
  if (parsed.compose) return composeSlots(parsed,charge);
  const {letters,slots,scalars,count,x,n} = parsed;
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
    words:count, terms, work:charge()};
}

/** Replay every original word for legacy witnesses, or every prefix for slot sums. */
export function verifyWordSum(goal, witness, {work = 1_000_000} = {}) {
  if (witness && Object.hasOwn(witness,'prefixes')) return verifySlots(goal,witness,meter(work));
  const {value} = record(witness,['value'],'word witness');
  return same(evaluateWordSum(goal,{route:'ordered_words',work}).value,value);
}
