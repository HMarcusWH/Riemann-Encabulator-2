import assert from 'node:assert/strict';
import test from 'node:test';
import { placedCost, planOrderedTransform, verifyOrderedTransform, verifyCostBracket } from './ordered-transform.mjs';
import { verifyTensorRankLowerBound,verifyTensorCPDecomposition } from './tensors.mjs';

const origin=['0','0'], right=['3','0'], up=['0','4'];
const tensor = (...entries) => ({shape:[2,2],entries:entries.map(String)});
const I=tensor(1,0,0,1), X=tensor(0,1,1,0);
const goal={
  id:'equal', sector:2,places:['2','infinity'],
  legs:[{id:'a',label:'L',point:origin},{id:'b',label:'L',point:right}],
  source:I, catalyst:tensor(1,2,3,4),
  steps:[
    {kind:'mode',register:'catalyst',axis:0,matrix:X,account:'compression',cost:'1/2'},
    {kind:'permute',register:'source',order:[1,0],account:'routing',cost:'1'},
    {kind:'mode',register:'source',axis:1,matrix:X,account:'routing',cost:'2'},
    {kind:'mode',register:'catalyst',axis:0,matrix:X,account:'restoration',cost:'1/2'},
  ],target:{legs:['b','a'],tensor:X},
};
test('PLACE segment, triangle, irrational diagonal and six-point equality',()=>{
  assert.deepEqual(placedCost([origin,right],4),{lower:'6',upper:'6'});
  assert.deepEqual(placedCost([right,up,origin,['1','1']],4),{lower:'12',upper:'12'});
  const diagonal=placedCost([origin,['1','1']],2);
  const [a,b]=diagonal.lower.split('/').map(BigInt);
  const [c,d]=diagonal.upper.split('/').map(BigInt);
  assert(a*a<2n*b*b && c*c>2n*d*d);
  assert.equal((c*b-a*d)*(1n<<64n),b*d);
  assert.throws(()=>placedCost([origin,right],3),/dyadic/);
  const [A,B,C,D,M,N]=[88,-62,15,5,20,0];
  const demand=(A-B)**2/3+(C-D)**2;
  const group=(a,m,n)=>30*(a-C)**2+20*(a-m)**2+59*(C-m)**2+71*(D-n)**2;
  assert.equal(demand,7600);
  assert.equal(group(A,M,N)+group(B,N,M),71*demand);
  assert.notEqual(group(A,M+1,N)+group(B,N,M+1),71*demand);
});
test('SECTOR bind shared legs and charge routing, compression and restoration separately',()=>{
  const witness=planOrderedTransform(goal);
  assert(verifyOrderedTransform(goal,witness));
  const lower = {value:'7',witness}, upper = {value:'7',witness};
  assert(verifyCostBracket(goal,lower,upper));
  assert(!verifyCostBracket(goal,lower,{value:'13/2',witness}));
  assert.deepEqual(witness.charges,{compression:'1/2',routing:'3',restoration:'1/2'});
  assert.deepEqual(witness.placement,[{label:'L',lower:'3',upper:'3'}]);
  const e=['1','0'], f=['0','1'];
  assert(verifyTensorCPDecomposition(I,[[e,e],[f,f]]));
  assert(verifyTensorRankLowerBound(I,{rowAxes:[0],rows:[0,1],columns:[0,1],inverse:[e,f]}));
  for (const mutate of [x=>x.context.id='other',x=>x.context.places.reverse(),x=>x.context.sector++,
    x=>x.charges.compression='0',x=>x.trace[1].support.pop(),x=>x.output.legs.reverse(),x=>x.returned.entries.reverse()]){
    const bad=structuredClone(witness);
    mutate(bad);
    assert(!verifyOrderedTransform(goal,bad));
    assert(!verifyCostBracket(goal,lower,{value:'8',witness:bad}));
  }
  assert(!verifyOrderedTransform({...goal,steps:goal.steps.slice(0,-1)},witness));
  assert.throws(()=>planOrderedTransform({...goal,source:X}),/shared/);
});
