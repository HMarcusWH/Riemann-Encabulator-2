import test from 'node:test';
import assert from 'node:assert/strict';
import { restrictedAction, pairedGains, verifyPairedGains, threeFullShift } from './restricted-pairs.mjs';

const map = (r,c,values) => ({labels:['a','b'],operator:{rows:r,columns:c,
  entries:values.flatMap((x,i)=>x ? [{row:Math.floor(i/c),column:i%c,coefficient:String(x)}] : [])}});
const first=map(1,2,[1,1]), K=map(2,1,[1,-1]);
test('KERNEL complete first kernel gives the rank increment of the second reading', () => {
  const redundant=map(1,2,[2,2]), independent=map(1,2,[1,-1]);
  assert.deepEqual(restrictedAction({first,second:redundant},K),{
    image:{rows:1,columns:1,entries:[]},rankA:1,increment:0});
  const result=restrictedAction({first,second:independent},K);
  assert.equal(result.increment,1);
  assert.equal(result.image.entries[0].coefficient,'2');
  const full = map(2,2,[1,0,0,1]);
  assert.equal(restrictedAction({first:full,second:first},map(2,0,[])).increment,0);
  for (const bad of [map(2,0,[]),map(2,1,[0,0]),map(2,1,[1,1]),{...K,labels:['b','a']}])
    assert.throws(()=>restrictedAction({first,second:independent},bad),/kernel|label/);
  assert.throws(()=>restrictedAction({first,second:{...independent,labels:['b','a']}},K),/label/);
});
test('KERNEL bounds at p=2 are conditional and paired slots must be disjoint', () => {
  const pair={u:'1',exponent:1,upperOrder:1};
  const trial = {prime:2,c:'0',d:'-1/2',w:'0',pairs:[pair]};
  for (const upperOrder of [1,2]) {
    const report=pairedGains({...trial,pairs:[{...pair,upperOrder}]});
    assert.equal(report.status,'conditional');
    assert.deepEqual(report.bounds,[{u:'1',upper:'2',exponent:1,lowerOrder:2,upperOrder,isolated:upperOrder===1?'-1/2':'-3/4',paired:'0'}]);
  }
  // q=4, c=1 and x=1/2. The fourth branch is -1/4 and the isolated bound is -1/2.
  const fourth = {...trial,c:'1',w:'1/2',pairs:[{...pair,exponent:2}]};
  const witness = pairedGains(fourth);
  assert(verifyPairedGains(fourth,witness));
  assert.equal(witness.bounds[0].paired,'-1/4');
  assert.equal(witness.bounds[0].isolated,'-1/2');
  witness.bounds[0].exponent=1;
  assert(!verifyPairedGains(fourth,witness));
  assert.throws(()=>pairedGains({...trial,pairs:[pair,pair]}),/reused/);
  assert.throws(()=>pairedGains({...trial,prime:4}),/composite/);
  assert.throws(()=>pairedGains({...trial,w:'1'}),/needs/);
  assert.equal(threeFullShift(8),false); // 9 has exponent 2.
  assert.equal(threeFullShift(7),false);
});
