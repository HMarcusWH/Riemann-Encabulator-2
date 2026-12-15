import { isDeepStrictEqual as same } from 'node:util';
import { array, dimension, divide, positive, readRational, readVector,
  record, requireThat, subtract, writeWireRational } from '../exact.mjs';
import { addOperators, composeOperators } from './operators.mjs';

const integer = (v, label) => {
  const [x,y] = readRational(v,label);
  requireThat(y === 1n, 'expected an integer coordinate');
  return x;
};

/** Given the freely chosen box coordinate, build the other exact lift by subtraction.
 * For signed coordinates q = floor(x/L), r = x-Lq with 0 <= r < L. */
export function splitSignal(goal, selected) {
  const {signal,modulus,bound} = record(goal,['signal','modulus','bound'],'signal box');
  const m=integer(modulus,'modulus'), b=integer(bound,'bound');
  requireThat(m >= 2n && b >= 0n, 'invalid signal bounds');
  array(selected,dimension(signal,'signal',1),'first share');
  return signal.map((literal,i) => {
    const x=integer(literal,'signal'), a=integer(selected[i],'first share');
    requireThat(x >= -b && x <= b && a >= 0n && a < m,'out of range');
    const y=x-a;
    const residue=v=>((v%m)+m)%m;
    const carry=(a+residue(y)-residue(x))/m;
    requireThat(carry===0n || carry===1n,'invalid carry');
    return {first:String(a),second:writeWireRational([y,1n]),residue:String(residue(y)),quotient:String((y-residue(y))/m),
      carry:String(carry)};
  });
}
export function verifySplitSignal(goal,witness) {
  array(witness,dimension(goal.signal,'signal',1),'split');
  return same(splitSignal(goal,witness.map(t=>t.first)),witness);
}

const diagonal = (n,v) => ({rows:n, columns:n, entries:v === 0n ? [] :
  Array.from({length:n},(_,i)=>({row:i,column:i,coefficient:String(v)}))});
const mul = (a,b) => composeOperators(a,b);
const plus = (a,b) => addOperators(a,b);
const scale = (a,z) => mul(diagonal(a.rows,z),a);
const minus = (a,b) => plus(a,scale(b,-1n));
const checkSquare = (a,n) => {
  requireThat(a?.rows === n && a.columns === n, 'incompatible operator dimension');
  return plus(diagonal(n,0n),a);
};
const degree = mask => mask === 0 ? 0 : 1 + degree(mask & (mask-1));
const slope = (times,e,n) => divide(subtract(times[e.row],times[e.column]),[BigInt(n),1n]);
function locate(cuts,s) {
  const index = cuts.findIndex(c => positive(subtract(c,s)));
  return index < 0 ? cuts.length : index;
}
function setup(goal) {
  const {times,cuts,letters} = record(goal,['times','cuts','letters'],'ordered series');
  const n = dimension(times,'times',1);
  requireThat(n<=6 && dimension(letters,'letters',1)<=5 && dimension(cuts,'cuts')<=4,
    'squarefree profile exceeded','RESOURCE_LIMIT');
  const t = readVector(times,n,'times'), thresholds=readVector(cuts,cuts.length,'cuts');
  requireThat(thresholds.every((x,j)=>!j || positive(subtract(x,thresholds[j-1]))),'cut order');
  return {t,thresholds, matrices:letters.map(m=>checkSquare(m,n)), n};
}

// Slot labels are bits. Splitting one subset between two factors enumerates
// precisely the terms not killed by a repeated nilpotent variable.
function productAt(a,b,set) {
  let total=diagonal(a[0].rows,0n);
  for (let left=set;;left=(left-1)&set) {
    if (a[left].entries.length && b[set^left].entries.length) total=plus(total,mul(a[left],b[set^left]));
    if (left===0) return total;
  }
}
function product(a,b) { return a.map((_,s)=>productAt(a,b,s)); }
function inverse(a,id) {
  const inv=id.slice();
  for (let s=1;s<a.length;s++) inv[s]=scale(productAt(a,inv,s),-1n);
  requireThat(same(product(a,inv),id) && same(product(inv,a),id),'bad series inverse');
  return inv;
}

function seriesData(goal) {
  const supplied = goal && Object.hasOwn(goal,'coefficients');
  if (supplied) {
    record(goal,['times','cuts','coefficients'],'general series');
    const slots = Math.log2(goal.coefficients?.length);
    requireThat(Array.isArray(goal.coefficients) && Number.isInteger(slots) && slots >= 1 && slots <= 5,
      'series length must be a power of two between 2 and 32');
    array(goal.coefficients,2**slots,'series coefficients');
  }
  const {n,matrices,t,thresholds}=setup(supplied
    ? {times:goal.times,cuts:goal.cuts,letters:[goal.coefficients[0]]} : goal);
  const size=supplied ? goal.coefficients.length : 2**matrices.length;
  const id=Array.from({length:size},(_,s)=>diagonal(n,s ? 0n : 1n));
  const source=supplied ? goal.coefficients.map(m=>checkSquare(m,n))
    : id.map((_,mask)=>matrices.reduce((m,x,i)=>mask&(1<<i) ? mul(m,x) : m,id[0]));
  requireThat(same(source[0],id[0]),'expected a unit constant coefficient');
  const factors=Array.from({length:thresholds.length+1},()=>id.slice());
  const recompose=fs=>fs.reduceRight((a,b)=>product(a,b),id);
  for (let d=1;d<=Math.log2(size);d++) {
    const previous=recompose(factors);
    for (let s=1;s<id.length;s++) if (degree(s)===d) {
      const residual=minus(source[s],previous[s]);
      for (let j=0;j<factors.length;j++) factors[j][s]={...residual,entries:
        residual.entries.filter(e=>locate(thresholds,slope(t,e,d))===j)};
    }
  }
  requireThat(same(recompose(factors),source),'ordered series reconstruction failed');
  const inverses=factors.map((a,j)=>{
    const inv=inverse(a,id);
    requireThat(inv.every((m,s)=>s===0 || m.entries.every(e=>locate(thresholds,slope(t,e,degree(s)))===j)),
      'inverse lost interval support');
    return inv;
  });
  return {factors,inverses};
}

/** Entry j is the jth interval in increasing order. Multiply highest on the left. */
export function factorDisplacement(goal) { return seriesData(goal); }

export function verifyDisplacement(goal,witness) { return same(seriesData(goal),witness); }

export function verifyRefinement(goal,fineCuts) {
  const coarser=seriesData(goal).factors;
  const fine=seriesData({...goal,cuts:fineCuts}).factors;
  requireThat(goal.cuts.every(c=>fineCuts.includes(c)),'not a refinement');
  let start=0;
  return coarser.every((factor,j)=>{
    const end=j===goal.cuts.length ? fine.length : fineCuts.indexOf(goal.cuts[j])+1;
    const merged=fine.slice(start,end).reduceRight((a,b)=>product(a,b));
    start=end;
    return same(factor,merged);
  });
}

/** Check the sufficient one-sided hypothesis. A zero result alone does not qualify. */
export function canCancelSlot(goal,interval,slot,side) {
  const {t,thresholds,matrices}=setup(goal);
  requireThat(Number.isInteger(slot) && slot>=0 && slot<matrices.length &&
    Number.isInteger(interval) && interval>=0 && interval<=thresholds.length &&
    ['below','above'].includes(side),'invalid slot, side or interval');
  for (let i=0;i<matrices.length;i++) for (let j=0;j<i;j++)
    if (!same(mul(matrices[i],matrices[j]),mul(matrices[j],matrices[i]))) return false;
  const isolated=matrices[slot].entries.every(e=>{
    const j=locate(thresholds,slope(t,e,1));
    return side==='below' ? j<interval : j>interval;
  });
  return isolated && !seriesData(goal).inverses[interval].at(-1).entries.length;
}

function choose(n,k) {
  let c=1n;
  for (let i=1;i<=k;i++) c=c*BigInt(n+1-i)/BigInt(i);
  return c;
}

/** Integer coefficients in ascending degree. Confirm both endpoint jet identities. */
export function bitPolynomial(k) {
  requireThat(Number.isInteger(k) && k>=1 && k<=12,'invalid bit order');
  const n=2*k-1, a=Array(n+1).fill(0n);
  for (let u=k;u<=n;u++) for (let i=u;i<=n;i++)
    a[i]+=choose(n,u)*choose(n-u,i-u)*((i-u)%2 ? -1n : 1n);
  for (let j=0;j<k;j++) {
    const jet=a.reduce((sum,c,i)=>i<j ? sum : sum+c*choose(i,j),0n);
    requireThat(a[j]===0n && jet===(j ? 0n : 1n),'invalid bit polynomial jets');
  }
  return a.map(String);
}

/** Equal slots admit the degree recurrence without enumerating all subsets. */
export function bitCorrection(goal) {
  const {operator,times,cut,order}=record(goal,['operator','times','cut','order'],'bit goal');
  const n=dimension(times,'times',1), t=readVector(times,n,'times'), v=readRational(cut,'cut');
  requireThat(positive(v),'need a positive cutoff');
  const M=checkSquare(operator,n);
  requireThat(same(mul(M,M),M),'operator must be idempotent');
  const coefficients=bitPolynomial(order);
  const identity=diagonal(n,1n), W=[identity], S=[identity];
  let total=diagonal(n,0n);
  for (let j=1;j<coefficients.length;j++) {
    let lower=diagonal(n,0n);
    for (let i=0;i<j;i++) lower=plus(lower,scale(mul(W[i],M),choose(j,i)));
    W.push(scale({...lower,entries:lower.entries.filter(e=>!positive(subtract(v,slope(t,e,j))))},-1n));
    S.push(plus(lower,W[j]));
    const a=BigInt(coefficients[j]);
    total=plus(total,scale(S[j],a));
    if (j>=order) {
      const correction=plus(scale(identity,-a),scale(M,j%2 ? 0n : 2n*a));
      total=plus(total,mul(W[j],correction));
    }
  }
  requireThat(same(total,M),'ordered correction did not reconstruct operator');
  return {coefficients,W,S};
}
export function verifyBitCorrection(goal,witness) { return same(bitCorrection(goal),witness); }
