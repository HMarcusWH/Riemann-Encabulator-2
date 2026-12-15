import { isDeepStrictEqual as same } from 'node:util';
import { readStream, streamLayout } from './word-stream.mjs';
import {
  ONE, ZERO, add, array, equal, matrixVector, multiply, readMatrix, readRational,
  readVector, record, requireThat, sameMatrix, writeRational,
} from '../exact.mjs';

const bounded = (x, max) => Number.isSafeInteger(x) && x >= 1 && x <= max;
const factorial = n => n ? BigInt(n) * factorial(n - 1) : 1n;
const MAX_WORD_WORK = 1_000_000;
const termCost = ({n,slots}) => n*n*slots.length+n;

function parse(input, route) {
  const fields = ['kind','dimension','operators','initial','masks'];
  const forms = ['weights','slotWeights','weightTrain','weightStream']
    .filter(k => input && Object.hasOwn(input,k));
  requireThat(forms.length <= 1, 'choose either one weight representation or none');
  const flat = forms[0] === 'weights', weightedSlots = forms[0] === 'slotWeights';
  const {kind, dimension: n, operators, initial, masks, weights, slotWeights, weightTrain, weightStream} =
    record(input, [...fields,...forms], 'word problem');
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
  const x = readVector(initial,n,'initial');
  if (forms[0] === 'weightTrain') {
    requireThat(['auto','state_sum_words'].includes(route), 'train requires state summation');
    let width = 1;
    const train = array(weightTrain,slots.length,'weightTrain').map((raw,t) => {
      const blocks = array(raw,slots[t].length,'transition matrices');
      const first = array(blocks[0],width,'source states')[0];
      requireThat(Array.isArray(first) && bounded(first.length,8), 'invalid destination width');
      const layer = blocks.map(block => readMatrix(block,width,first.length,'transitions'));
      width = first.length;
      return layer;
    });
    requireThat(width === 1,'train must finish at width one');
    return {letters,slots,x,n,train,count};
  }
  if (forms[0] === 'weightStream') {
    requireThat(['auto','stream_sum_words'].includes(route),'stream requires split summation');
    return {letters,slots,x,n,count,stream:streamLayout(weightStream,count,slots,n)};
  }
  requireThat(route !== 'state_sum_words' && route !== 'stream_sum_words', 'missing weight representation');
  const large = slots.length > 8 || count > 65_536;
  requireThat(!flat || !large, 'outside flat weight limits','RESOURCE_LIMIT');
  const compose = route === 'slot_sum_words' || (route === 'auto' && (large || weightedSlots));
  requireThat(!flat || !compose, 'flat weights cannot use slot sums');
  requireThat(compose || !large, 'outside ordered enumeration profile','RESOURCE_LIMIT');
  requireThat(compose || !weightedSlots, 'slotWeights require slot sums');
  const scalars = flat ? array(weights,count,'word weights').map(w => readRational(w,'weight')) : null;
  const factors = weightedSlots ? array(slotWeights,slots.length,'slotWeights')
    .map((row,t) => readVector(row,slots[t].length,'slotWeights row')) : null;
  return {letters,slots,scalars,factors,compose,count,x,n};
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

function meter(work,stream=false) {
  requireThat(Number.isSafeInteger(work) && work >= 0 && work <= (stream ? 100_000_000 : MAX_WORD_WORK), 'invalid work allowance');
  let cost = 0;
  return (delta = 0) => {
    cost += delta;
    requireThat(cost <= work, 'word work exhausted','RESOURCE_LIMIT');
    return cost;
  };
}

// Keep computed coordinates distinct from the 256-digit input literals. The
// discovery checker allows 12,288 bits per reduced prefix or result component.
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
  const parsed = parse(goal,'slot_sum_words');
  array(prefixes,parsed.slots.length-1,'prefixes');
  return replaySlots(parsed,charge,(t,sum) => same(sum,t === prefixes.length ? value : prefixes[t]));
}

function replaySlots({letters,slots,factors,x,n}, charge, check) {
  let previous = x;
  for (const [t,mask] of slots.entries()) {
    charge(mask.length*(n*n+n));
    const sum = Array(n).fill(ZERO);
    for (const [k,id] of mask.entries()) {
      const image = matrixVector(letters[id],previous);
      const weight = factors ? factors[t][k] : ONE;
      for (let j=0;j<n;j++) sum[j] = add(sum[j],multiply(weight,image[j]));
    }
    if (!check(t,prefixVector(sum))) return false;
    previous = sum;
  }
  return true;
}

export function evaluateWordSum(input, { route = 'auto', work = MAX_WORD_WORK, weightsFile } = {}) {
  requireThat(['auto','ordered_words','grouped_words','slot_sum_words','state_sum_words','stream_sum_words']
    .includes(route), 'unknown word route');
  const parsed = parse(input,route);
  const charge = meter(work,!!parsed.stream);
  requireThat(!!parsed.stream === (weightsFile !== undefined), 'supply weightsFile only for a stream');
  if (parsed.train) return composeStates(parsed,charge);
  if (parsed.stream) return composeStream(parsed,weightsFile,charge);
  if (parsed.compose) return composeSlots(parsed,charge);
  return enumerate(parsed,route,charge);
}

function enumerate(parsed,route,charge) {
  const {letters,slots,scalars,count,x,n} = parsed;
  const cost = termCost(parsed);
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
    charge(cost);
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
  return {route:grouped ? 'grouped_words' : 'ordered_words', value:prefixVector(total),
    words:count, terms, work:charge()};
}

/** Replay only the rule appropriate to the original weight representation. */
export function verifyWordSum(goal, witness, {work = MAX_WORD_WORK, weightsFile} = {}) {
  if (goal && Object.hasOwn(goal,'weightStream')) {
    return verifyStream(parse(goal,'stream_sum_words'),witness,weightsFile,meter(work,true));
  }
  requireThat(weightsFile === undefined,'unexpected weightsFile');
  if (goal && Object.hasOwn(goal,'weightTrain')) {
    return verifyStates(parse(goal,'state_sum_words'),witness,meter(work));
  }
  if (witness && Object.hasOwn(witness,'prefixes')) return verifySlots(goal,witness,meter(work));
  const {value} = record(witness,['value'],'word witness');
  const parsed = parse(goal,'ordered_words');
  const charge = meter(work);
  // A grouped result can fit even when enumeration exceeds the hard ceiling.
  // For unit weights, linearity checks the total without trusting any grouping.
  if (!parsed.scalars && parsed.count*termCost(parsed) > MAX_WORD_WORK) {
    return replaySlots(parsed,charge,(t,sum) => t < parsed.slots.length-1 || same(sum,value));
  }
  return same(enumerate(parsed,'ordered_words',charge).value,value);
}

const zeros = (width,n) => Array.from({length:width},()=>Array(n).fill(ZERO));

function composeStates({letters,slots,x,n,train,count},charge) {
  let states = [x], terms = 0;
  const statePrefixes = [];
  for (const [t,mask] of slots.entries()) {
    const next = zeros(train[t][0][0].length,n);
    charge(mask.length*states.length*n*(n+2*next.length));
    for (const [pos,id] of mask.entries()) {
      for (const [a,v] of states.entries()) {
        const image = matrixVector(letters[id],v);
        terms++;
        for (const [b,w] of train[t][pos][a].entries()) {
          for (let k=0;k<n;k++) next[b][k] = add(next[b][k],multiply(w,image[k]));
        }
      }
    }
    states = next;
    statePrefixes.push(next.map(prefixVector));
  }
  const [value] = statePrefixes.pop();
  return {route:'state_sum_words',value,statePrefixes,terms,words:count,work:charge()};
}

function verifyStates({letters,slots,x,n,train},witness,charge) {
  const {statePrefixes,value} = record(witness,['statePrefixes','value'],'state witness');
  array(statePrefixes,slots.length-1,'state prefixes');
  let states = [x];
  for (const [t,mask] of slots.entries()) {
    const next = zeros(train[t][0][0].length,n);
    charge(mask.length*next.length*n*(n+2*states.length+1));
    for (const [b,out] of next.entries()) {
      for (const [pos,id] of mask.entries()) {
        const mixed = Array(n).fill(ZERO);
        for (const [a,v] of states.entries()) {
          const w = train[t][pos][a][b];
          for (let k=0;k<n;k++) mixed[k] = add(mixed[k],multiply(w,v[k]));
        }
        const image = matrixVector(letters[id],mixed);
        for (let k=0;k<n;k++) out[k] = add(out[k],image[k]);
      }
    }
    const claim = t === statePrefixes.length ? [value] : statePrefixes[t];
    if (!same(next.map(prefixVector),claim)) return false;
    states = next;
  }
  return true;
}

function composeStream({letters,slots,x,n,count,stream},path,charge) {
  const {size,split} = stream;
  charge(n*size);
  const columns = zeros(size,n);
  function act(v,id) {
    charge(n*n);
    return matrixVector(letters[id],v);
  }
  readStream(stream,path,charge,read => {
    function visit(t,v) {
      if (t === split) {
        for (const col of columns) {
          const w = read();
          charge(2*n);
          for (let k=0;k<n;k++) col[k] = add(col[k],multiply(w,v[k]));
        }
      } else {
        for (const id of slots[t]) visit(t+1,act(v,id));
      }
    }
    visit(0,x);
  });
  const result = Array(n).fill(ZERO);
  let index = 0;
  for (const suffix of words(slots.slice(split))) {
    const image = suffix.reduce(act,columns[index++]);
    charge(n);
    for (let k=0;k<n;k++) result[k] = add(result[k],image[k]);
  }
  return {route:'stream_sum_words',split,value:prefixVector(result),terms:count,words:count,work:charge()};
}

function verifyStream({letters,slots,x,n,stream},witness,path,charge) {
  const {split,value} = record(witness,['split','value'],'stream witness');
  requireThat(split === stream.split,'wrong stream split');
  array(value,n,'stream answer');
  charge(n*stream.size);
  let layer = zeros(stream.size,n);
  readStream(stream,path,charge,read => {
    for (const prefix of words(slots.slice(0,split))) {
      charge(n*n*split);
      const v = prefix.reduce((u,i)=>matrixVector(letters[i],u),x);
      for (let j=0;j<layer.length;j++) {
        const w = read();
        charge(2*n);
        for (let k=0;k<n;k++) layer[j][k] = add(layer[j][k],multiply(v[k],w));
      }
    }
  });
  // Fold each remaining slot across columns sharing exactly the same tail.
  for (const mask of slots.slice(split)) {
    const stride = layer.length/mask.length;
    charge(stride*n+layer.length*(n*n+n));
    const next = zeros(stride,n);
    for (const [j,v] of layer.entries()) {
      const out = next[j%stride];
      const image = matrixVector(letters[mask[Math.floor(j/stride)]],v);
      for (let k=0;k<n;k++) out[k] = add(out[k],image[k]);
    }
    layer = next;
  }
  return same(prefixVector(layer[0]),value);
}
