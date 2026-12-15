import { isDeepStrictEqual as same } from 'node:util';
import { ZERO, ONE, add, dimension, divide, half, multiply, positive, readRational,
  record, requireThat, subtract, writeWireRational, zero } from '../exact.mjs';
import { applyOperator, composeOperators } from './operators.mjs';

function rank(op) {
  // The sparse executor validates the entire operator including canonical ordering.
  applyOperator(op,Array(op.columns).fill('0'));
  const rows = Array.from({length:op.rows}, () => Array(op.columns).fill(ZERO));
  for (const e of op.entries) rows[e.row][e.column] = readRational(e.coefficient,'coefficient');
  return eliminate(rows);
}

function eliminate(a) {
  let k = 0;
  for (let j = 0; j < a[0].length && k < a.length; j++) {
    const pivot = a.findIndex((r,i) => i >= k && !zero(r[j]));
    if (pivot < 0) continue;
    [a[k], a[pivot]] = [a[pivot], a[k]];
    for (let i=k+1;i<a.length;i++) if (!zero(a[i][j])) {
      const t = divide(a[i][j],a[k][j]);
      for (let l=j;l<a[i].length;l++) a[i][l] = subtract(a[i][l],multiply(t,a[k][l]));
    }
    k++;
  }
  return k;
}

/** Compose B with a supplied complete basis K for ker A over the rationals. */
export function restrictedAction(goal, basis) {
  const {first,second} = record(goal,['first','second'],'two readings');
  for (const map of [first,second,basis]) {
    const {labels,operator} = record(map,['labels','operator'],'labeled map');
    dimension(labels,'labels',1);
    requireThat(labels.every(x => typeof x === 'string' && x.length && x.length <= 64)
      && new Set(labels).size === labels.length, 'invalid column labels');
    requireThat(operator && Number.isInteger(operator.columns) && operator.columns >= 0
      && operator.columns <= 24 && Number.isInteger(operator.rows) && operator.rows > 0
      && operator.rows <= 24, 'bad map shape');
  }
  const a=first.operator, b=second.operator, k=basis.operator;
  requireThat(same(first.labels,second.labels) && same(first.labels,basis.labels)
    && a.columns === first.labels.length && b.columns === a.columns && k.rows === a.columns,
    'label or domain mismatch');
  const rankA=rank(a);
  requireThat(rank(k) === k.columns && rankA + k.columns === a.columns
    && !composeOperators(a,k).entries.length,'incomplete kernel basis');
  const image=composeOperators(b,k);
  const stack = [a,b].flatMap(op => {
    const m = Array.from({length:op.rows},()=>Array(op.columns).fill(ZERO));
    for (const e of op.entries) m[e.row][e.column] = readRational(e.coefficient,'coefficient');
    return m;
  });
  const increment = eliminate(stack)-rankA;
  requireThat(increment === rank(image),'rank increment disagreement');
  return {image,rankA,increment};
}

const min = (...xs) => xs.reduce((a,b) => positive(subtract(a,b)) ? b : a);
const two = [2n,1n];

/** Conditional finite evaluation of the two-pivot bounds (4.10) and (4.11).
 * Local contact and derivative estimates are hypotheses, never inferred here. */
export function pairedGains(goal) {
  const {prime:p, c, d, w, pairs} = record(goal,['prime','c','d','w','pairs'],'local parameters');
  requireThat(Number.isInteger(p) && p >= 2 && p <= 65535,'invalid prime');
  for (let i=2; i*i<=p; i++) requireThat(p % i !== 0,'composite base');
  const C=readRational(c,'contact'), D=readRational(d,'derivative'), W=readRational(w,'weight');
  requireThat(!positive(subtract(ZERO,C)) && !positive(subtract(D,C)) && !positive(subtract(ZERO,W)),
    'invalid local hypotheses');
  dimension(pairs,'pairs',1);
  const used = new Set();
  const i2 = x => min(x,D,subtract(multiply(two,C),x));
  const i1 = x => min(half(x),subtract(C,half(x)));
  const bounds = pairs.map(pair => {
    const {u,exponent,upperOrder} = record(pair,['u','exponent','upperOrder'],'frequency pair');
    const base=readRational(u,'base frequency');
    requireThat(!positive(subtract(ONE,base)) && positive(subtract([BigInt(p),1n],base))
      && Number.isInteger(exponent) && exponent >= 1 && exponent <= 12, 'invalid frequency or order');
    const q=[BigInt(p)**BigInt(exponent),1n];
    const upper=writeWireRational(multiply(base,q));
    for (const frequency of [u,upper]) {
      requireThat(!used.has(frequency),'reused pivot');
      used.add(frequency);
    }
    const x=multiply(base,W);
    const isolated=add(i2(x),divide((upperOrder===1 ? i1 : i2)(multiply(q,x)),q));
    let paired;
    if (upperOrder===1) {
      requireThat(!positive(subtract(x,C)), 'first bound needs x <= c');
      paired=min(add(half(x),divide(C,q)),add(add(half(x),D),divide(ONE,q)),
        add(add(x,half(x)),divide(two,q)),add(subtract(D,half(x)),divide(add(C,ONE),q)));
    } else {
      requireThat(upperOrder===2 && exponent===1 && zero(W) && !positive(D),'second bound hypotheses');
      paired=min(ZERO,divide(add(two,multiply(add(q,ONE),D)),q));
    }
    return {u,upper,exponent,lowerOrder:2,upperOrder,isolated:writeWireRational(isolated),paired:writeWireRational(paired)};
  });
  return {status:'conditional',assumptions:{prime:p,c,d,w},bounds};
}

export function verifyPairedGains(goal, witness) {
  return same(pairedGains(goal), witness);
}

/** Direct applicability control for the 3-full premise on z, z+1 and 1. */
export function threeFullShift(z) {
  requireThat(Number.isSafeInteger(z) && z >= 1 && z < 1_000_000_000, 'invalid small shift');
  function full(n) {
    for (let i=2;i*i<=n;i++) if (n%i===0) {
      let e=0;
      while (n%i===0) { n/=i; e++; }
      if (e<3) return false;
    }
    return n===1;
  }
  return full(z) && full(z+1);
}
