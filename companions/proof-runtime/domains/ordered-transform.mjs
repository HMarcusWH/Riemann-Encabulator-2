import { isDeepStrictEqual as same } from 'node:util';
import { ZERO, add, array, dimension, dot, multiply, positive, readRational, readVector,
  record, requireThat, subtract, writeWireRational, zero } from '../exact.mjs';
import { convexHull, verifyConvexHull } from './finite.mjs';
import { applyTensorMode, permuteTensorAxes } from './tensors.mjs';

function sqrtFloor(n) {
  if (!n) return 0n;
  let v=1n << BigInt(Math.ceil(n.toString(2).length/2));
  while (true) {
    const next=(v+n/v)>>1n;
    if (next>=v) return v;
    v=next;
  }
}

// Enclose the entire length, not just its rounded display.
function distance(a,b) {
  const d=a.map((x,j)=>subtract(x,b[j]));
  const [p,q]=dot(d,d);
  const x=sqrtFloor(p), y=sqrtFloor(q);
  if (x*x===p && y*y===q) return [[x,y],[x,y]];
  const scale=1n<<64n, lo=sqrtFloor((p*scale*scale)/q);
  return [[lo,scale],[lo+1n,scale]];
}

/** Half the convex-hull perimeter per bit for a power-of-two alphabet. */
export function placedCost(points,alphabet) {
  requireThat(Number.isSafeInteger(alphabet) && alphabet>=1 &&
    (BigInt(alphabet)&(BigInt(alphabet)-1n))===0n,'expected a dyadic alphabet');
  dimension(points,'placements',1);
  const hull=convexHull(points);
  requireThat(verifyConvexHull(points,hull),'invalid hull');
  const vertices=hull.map(p=>readVector(p,2,'vertex'));
  const bits=BigInt(BigInt(alphabet).toString(2).length-1);
  let lo=ZERO, hi=ZERO;
  for (let i=0;i<vertices.length;i++) {
    // A degenerate two-point hull has two directed edges.
    const [lower,upper]=distance(vertices[i],vertices[(i+1)%vertices.length]);
    lo=add(lo,lower);
    hi=add(hi,upper);
  }
  return {lower:writeWireRational(multiply(lo,[bits,2n])),upper:writeWireRational(multiply(hi,[bits,2n]))};
}

function checkedTensor(tensor) {
  const rank=dimension(tensor?.shape,'legs',1);
  requireThat(rank<=6 && tensor.shape.every(n=>n>0),'invalid tensor shape');
  return permuteTensorAxes(tensor,Array.from({length:rank},(_,i)=>i));
}

function support(tensor) {
  return tensor.entries.flatMap((v,i)=>v==='0' ? [] : [i]);
}

function placedSource(source,legs) {
  const labels=new Map();
  array(legs,source.shape.length,'leg labels');
  const ids=new Set();
  for (let j=0;j<legs.length;j++) {
    const {id,label,point}=record(legs[j],['id','label','point'],'placed leg');
    requireThat([id,label].every(x=>typeof x==='string' && x.length && x.length<=64)
      && !ids.has(id),'invalid or duplicated leg ID');
    ids.add(id);
    readVector(point,2,'leg placement');
    if (!labels.has(label)) labels.set(label,[]);
    labels.get(label).push(j);
  }
  const nonzero=support(source);
  const strides=source.shape.map((_,j)=>source.shape.slice(j+1).reduce((a,b)=>a*b,1));
  const coordinate=(i,j)=>Math.floor(i/strides[j])%source.shape[j];
  return [...labels].map(([label,axes])=>{
    const d=source.shape[axes[0]];
    requireThat(axes.every(j=>source.shape[j]===d),'shared dimensions differ');
    for (const i of nonzero) requireThat(axes.every(j=>coordinate(i,j)===coordinate(i,axes[0])),
      'inconsistent source support on shared leg');
    return {label,...placedCost(axes.map(j=>legs[j].point),d)};
  });
}

function replay(goal) {
  const {id,sector,places,legs,source,catalyst,steps} = record(goal,
    ['id','sector','places','legs','source','catalyst','steps','target'],'ordered goal');
  requireThat(typeof id==='string' && id.length>0 && id.length<=128 && Number.isSafeInteger(sector) && sector>=0,
    'bad identity or sector');
  dimension(places,'places',1);
  requireThat(new Set(places).size===places.length &&
    places.every(p=>typeof p==='string' && p.length && p.length<=64),'invalid places');
  dimension(steps,'steps');
  let current=checkedTensor(source), auxiliary=checkedTensor(catalyst);
  const placement=placedSource(current,legs);
  let names=legs.map(leg=>leg.id);
  const charges={compression:ZERO,routing:ZERO,restoration:ZERO};
  const trace=[];
  for (const step of steps) {
    const permutation=step?.kind==='permute';
    const {kind,register,account,cost}=record(step,
      ['kind','register','account','cost',...(permutation ? ['order'] : ['axis','matrix'])],'transformation');
    requireThat((permutation || kind==='mode') && (register==='source' || register==='catalyst')
      && typeof account==='string' && Object.hasOwn(charges,account),'bad transformation');
    const charge=readRational(cost,'stage cost');
    requireThat(zero(charge) || positive(charge),'negative charge');
    charges[account]=add(charges[account],charge);
    const before=register==='source'?current:auxiliary;
    const after=permutation ? permuteTensorAxes(before,step.order) : applyTensorMode(before,step.axis,step.matrix);
    requireThat(after.shape.every(n=>n>0),'empty output axis');
    if (register==='source') {
      current=after;
      if (permutation) names=step.order.map(j=>names[j]);
    } else auxiliary=after;
    trace.push({register,account,shape:after.shape,support:support(after),legs:names});
  }
  return {context:{id,sector,places,legs,source,catalyst,steps},placement,trace,
    charges:Object.fromEntries(Object.entries(charges).map(([k,v])=>[k,writeWireRational(v)])),
    output:{legs:names,tensor:current},returned:auxiliary};
}

/** The same independent source, accounting schedule and output apply to every measurement. */
export function planOrderedTransform(goal) {
  const receipt=replay(goal);
  requireThat(same(receipt.returned,goal.catalyst) && same(receipt.output,goal.target),'unrestored catalyst or wrong target');
  return structuredClone(receipt);
}

export function verifyOrderedTransform(goal,witness) {
  const receipt=replay(goal);
  return same(receipt.returned,goal.catalyst) && same(receipt.output,goal.target) && same(receipt,witness);
}

/** Enclose the cost of this schedule, with both endpoints bound to the same trace.
 * This interval makes no claim that the schedule minimizes cost. */
export function verifyCostBracket(goal, lower, upper) {
  for (const endpoint of [lower, upper]) record(endpoint, ['value','witness'], 'cost endpoint');
  if (!same(lower.witness,upper.witness) || !verifyOrderedTransform(goal,lower.witness)) return false;
  const { placement, charges } = lower.witness;
  const fixed = Object.values(charges).reduce((total, x) => add(total,readRational(x,'charge')), ZERO);
  const sum = key => placement.reduce((total,row) => add(total,readRational(row[key],'placement')),fixed);
  return !positive(subtract(readRational(lower.value,'lower cost'),sum('lower')))
    && !positive(subtract(sum('upper'),readRational(upper.value,'upper cost')));
}
