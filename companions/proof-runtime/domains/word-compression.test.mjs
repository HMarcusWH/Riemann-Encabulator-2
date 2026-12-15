import test from 'node:test';
import assert from 'node:assert/strict';
import { evaluateWordSum, verifyWordSum } from './word-compression.mjs';

const fixture = {kind:'orderedWordSumV1', dimension:2, operators:[
  [['1','1'],['0','1']], [['2','1'],['0','2']]], initial:['0','1'], masks:Array.from({length:8},()=>[0,1])};
test('WORDS nine classes give the same total as 256 original words', () => {
  const grouped = evaluateWordSum(fixture);
  const direct = evaluateWordSum(fixture,{route:'ordered_words'});
  assert.equal(grouped.terms,9);
  assert.equal(direct.terms,256);
  assert.deepEqual(grouped.value,['34992','6561']);
  assert.deepEqual(grouped.value,direct.value);
  assert(verifyWordSum(fixture,{value:grouped.value}));
  assert(!verifyWordSum(fixture,{value:['34991','6561']}));
  assert.throws(() => evaluateWordSum(fixture,{work:grouped.work-1}), {code:'RESOURCE_LIMIT'});
  assert.throws(() => verifyWordSum(fixture,{value:grouped.value},{work:direct.work-1}), {code:'RESOURCE_LIMIT'});
});
test('WORDS noncommuting letters, masks and state-dependent weights retain order', () => {
  const goal = {...fixture,masks:[[0,1],[0,1]]};
  const weighted = {...goal,weights:['1','2/3','2/3','-1']};
  assert.equal(evaluateWordSum(weighted).terms,3);
  assert(verifyWordSum(weighted,{value:evaluateWordSum(weighted).value}));
  for (const x of [{...goal,operators:[goal.operators[0],[['1','0'],['1','1']]]},
    {...goal,masks:[[0],[0,1]]}, {...goal,weights:['1','2','3','4']}]) {
    assert.equal(evaluateWordSum(x).route,'ordered_words');
    assert.throws(()=>evaluateWordSum(x,{route:'grouped_words'}),/conditions/);
  }
  for (let offset=-4;offset<=4;offset++) {
    const probe = {...goal,initial:['2','-1'],masks:Array.from({length:4},()=>[0,1,2]),
      operators:[...goal.operators,[['1',String(offset)],['0','1']]]};
    const grouped = evaluateWordSum(probe,{route:'grouped_words'});
    assert.deepEqual([grouped.terms,grouped.words],[15,81]);
    assert(verifyWordSum(probe,{value:grouped.value}));
  }
  assert.throws(()=>evaluateWordSum({...goal,masks:[[1,1]]}),/unique/);
  assert.throws(()=>evaluateWordSum({...goal,weights:['1']}),/weights/);
  assert.throws(()=>evaluateWordSum({...goal,endpoint:'discard'}),/exactly/);
});

const noncommuting = {
  ...fixture,
  operators: [fixture.operators[0], [['1','0'],['1','1']]],
  masks: [[0,1],[1],[0,1]],
};
const compose = {route:'slot_sum_words'};
const witness = ({prefixes,value}) => ({prefixes,value});

test('WORDS compose keeps application order on short unweighted requests', () => {
  for (const masks of [[[0]], [[0],[1]], [[1],[0]], noncommuting.masks, fixture.masks]) {
    const goal = {...noncommuting,masks};
    const direct = evaluateWordSum(goal);
    const report = evaluateWordSum(goal,compose);
    assert.equal(direct.route, masks.length === 1 ? 'grouped_words' : 'ordered_words');
    assert.equal(report.route,'slot_sum_words');
    assert.deepEqual(report.value,direct.value);
    assert.equal(report.prefixes.length,masks.length-1);
    assert(verifyWordSum(goal,witness(report)));
    for (const [i,v] of report.prefixes.entries()) {
      const prefix = {...goal,masks:masks.slice(0,i+1)};
      assert.deepEqual(v,evaluateWordSum(prefix,{route:'ordered_words'}).value);
    }
  }
  const forward = {...noncommuting,masks:[[0],[1]]};
  const claim = witness(evaluateWordSum(forward,compose));
  assert.deepEqual(claim,{prefixes:[['1','1']],value:['1','2']});
  assert(!verifyWordSum({...forward,masks:[[1],[0]]},claim));
});

test('WORDS weighted slot prefixes match the explicit Cartesian product with signed factors', () => {
  const goal = {...noncommuting,slotWeights:[['1/2','-1'],['2'],['1','3/2']]};
  const before = structuredClone(goal);
  const report = evaluateWordSum(goal);
  assert.deepEqual(report,evaluateWordSum(goal,compose));
  assert.deepEqual(goal,before);
  assert.deepEqual([report.words,report.terms,report.work],[4,5,32]);
  const claim = witness(report);
  assert.deepEqual(claim,{prefixes:[['1/2','-1/2'],['1','0']],value:['5/2','3/2']});
  const flat = {...noncommuting,weights:['1','3/2','-2','-3']};
  assert.deepEqual(report.value,evaluateWordSum(flat,{route:'ordered_words'}).value);
  assert(verifyWordSum(goal,claim,{work:30}));
  assert.throws(()=>verifyWordSum(goal,claim,{work:29}), {code:'RESOURCE_LIMIT'});
  assert.deepEqual(report,evaluateWordSum(goal,{work:32}));
  assert.throws(()=>evaluateWordSum(goal,{work:31}), {code:'RESOURCE_LIMIT'});
  for (const row of [0,1,2]) {
    const changed = structuredClone(claim);
    (changed.prefixes[row] ?? changed.value)[0] = '9';
    assert(!verifyWordSum(goal,changed));
  }
  assert(!verifyWordSum({...goal,slotWeights:[['1/2','1'],['2'],['1','3/2']]},claim));
  assert.throws(()=>verifyWordSum(goal,{value:claim.value}),/slotWeights/);
  assert.throws(()=>verifyWordSum(goal,{...claim,prefixes:[]}),/prefixes/);
  assert.throws(()=>verifyWordSum(goal,{...claim,rule:'ordered_words'}),/exactly/);
  assert.throws(()=>verifyWordSum(flat,claim),/flat weights/);
  assert.throws(()=>evaluateWordSum(flat,compose),/flat weights/);
  assert.throws(()=>evaluateWordSum({...goal,weights:flat.weights}),/either/);
  for (const route of ['ordered_words','grouped_words']) {
    assert.throws(()=>evaluateWordSum(goal,{route}),/slotWeights/);
  }
  for (const slotWeights of [[], [['1'],['2'],['1','3']], [['0','1'],['2/4'],['1','3']],
    [['0','1'],[2],['1','3']], [['0','1'],['2'],Array(2)]]) {
    assert.throws(()=>evaluateWordSum({...goal,slotWeights}));
  }
  // A vanishing last operator erases earlier mistakes in the final answer.
  const zero = {...noncommuting,slotWeights:[['1','1'],['1'],['0','0']]};
  const z = witness(evaluateWordSum(zero));
  assert.deepEqual(z.value,['0','0']);
  z.prefixes[0][0] = '0';
  assert(!verifyWordSum(zero,z));
});

test('WORDS ten slots with four noncommuting choices cover 2^20 ordered words', () => {
  const operators = [...noncommuting.operators,[['1','0'],['0','1']],[['2','0'],['0','1']]];
  const goal = {...noncommuting,operators,masks:Array.from({length:10},()=>[0,1,2,3])};
  const report = evaluateWordSum(goal);
  assert.equal(report.route,'slot_sum_words');
  assert.deepEqual([report.words,report.terms,report.work],[1_048_576,40,200]);
  // The slot operator [[5,1],[1,4]] sends (x,y) to (5x+y,x+4y).
  assert.deepEqual(report.value,['13919895','8798714']);
  assert(verifyWordSum(goal,witness(report),{work:240}));
  assert.throws(()=>verifyWordSum(goal,witness(report),{work:239}),{code:'RESOURCE_LIMIT'});
  for (const route of ['ordered_words','grouped_words']) {
    assert.throws(()=>evaluateWordSum(goal,{route}),{code:'RESOURCE_LIMIT'});
  }
  assert.throws(()=>evaluateWordSum({...goal,weights:[]}),{code:'RESOURCE_LIMIT'});
  assert.throws(()=>evaluateWordSum({...goal,masks:[...goal.masks,[0]]}),/slots/);
  const five = {...goal,operators:[...operators,operators[0]]};
  const masks = Array.from({length:8},()=>[0,1,2,3,4]);
  assert.equal(evaluateWordSum({...five,masks}).route,'slot_sum_words');
  assert.throws(()=>evaluateWordSum({...five,masks:[...masks,masks[0]]}),{code:'RESOURCE_LIMIT'});
  const singletons = Array.from({length:9},()=>[1]);
  assert.equal(evaluateWordSum({...goal,masks:singletons}).route,'slot_sum_words');
});

test('WORDS prefix coordinates may be wider than input literals within the output budget', () => {
  const huge = '1' + '0'.repeat(250);
  const goal = {kind:'orderedWordSumV1',dimension:1,operators:[[[huge]]],initial:[huge],masks:[[0],[0]]};
  const claim = witness(evaluateWordSum(goal,compose));
  assert.deepEqual(claim.prefixes,[['1'+'0'.repeat(500)]]);
  assert(verifyWordSum(goal,claim));
  assert.throws(()=>evaluateWordSum({...goal,initial:claim.value},compose),{code:'RESOURCE_LIMIT'});
  const masks = Array.from({length:7},()=>[0]);
  const over = {...goal,masks,slotWeights:masks.map(()=>[huge])};
  assert.throws(()=>evaluateWordSum(over),{code:'RESOURCE_LIMIT'});
});

test('WORDS compare each weighted prefix with direct expansion on varied small matrices', () => {
  let state = 9757;
  const draw = max => (state = (state*16807) % 2147483647) % max;
  const scalar = () => String(draw(7)-3);
  for (let trial=0;trial<32;trial++) {
    const dimension = draw(4)+1;
    const row = () => Array.from({length:dimension},scalar);
    const operators = Array.from({length:draw(3)+1},()=>Array.from({length:dimension},row));
    const masks = Array.from({length:draw(6)+1},()=>{
      const selected = operators.map((_,i)=>i).filter(()=>draw(2));
      return selected.length ? selected : [0];
    });
    const base = {kind:'orderedWordSumV1',dimension,operators,masks,initial:row()};
    const slotWeights = masks.map(mask=>mask.map(scalar));
    const goal = {...base,slotWeights};
    const report = evaluateWordSum(goal);
    assert(verifyWordSum(goal,witness(report)));
    let weights = [1];
    for (const [t,factors] of slotWeights.entries()) {
      // Each product has at most six factors of magnitude at most three.
      weights = weights.flatMap(x=>factors.map(k=>x*Number(k)));
      const flat = {...base,masks:masks.slice(0,t+1),weights:weights.map(String)};
      const direct = evaluateWordSum(flat,{route:'ordered_words'});
      assert.deepEqual(report.prefixes[t] ?? report.value,direct.value);
    }
  }
});
