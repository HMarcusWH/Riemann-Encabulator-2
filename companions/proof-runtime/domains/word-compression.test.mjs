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
