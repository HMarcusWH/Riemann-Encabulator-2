import test from 'node:test';
import assert from 'node:assert/strict';
import { composeOperators as mul,addOperators as plus } from './operators.mjs';
import { splitSignal,verifySplitSignal,factorDisplacement,verifyDisplacement,verifyRefinement,canCancelSlot,
  bitCorrection,bitPolynomial,verifyBitCorrection } from './displacement.mjs';

const matrix=(a,b,c,d)=>({rows:2,columns:2,entries:[a,b,c,d].flatMap((x,i)=>x ?
  [{row:i>>1,column:i%2,coefficient:String(x)}] : [])});
const M=matrix(1,1,0,0), I=matrix(1,0,0,1), A=matrix(0,1,0,0), B=matrix(0,0,1,0);
test('SPLIT signed integer lifts before reduction',()=>{
  const goal={modulus:'5',signal:['-6','0','6'],bound:'6'};
  const w=splitSignal(goal,['4','0','4']);
  assert.deepEqual(w[0],{first:'4',second:'-10',quotient:'-2',residue:'0',carry:'0'});
  assert.equal(w[2].carry,'1');
  assert(verifySplitSignal(goal,w));
  w[2].second='7';
  assert(!verifySplitSignal(goal,w));
  assert.throws(()=>splitSignal(goal,['5','0','1']),/range/);
});
test('SPLIT interval endpoints, inversion, refinement and commutator guard',()=>{
  const g={times:['2','0'],cuts:['0','2'],letters:[A,A,I]};
  const w=factorDisplacement(g);
  assert.deepEqual(w.factors[2][1],A);
  assert.deepEqual(w.inverses[2][1],matrix(0,-1,0,0));
  assert(verifyRefinement(g,['-1','0','1','2']));
  assert(canCancelSlot(g,1,0,'above'));
  assert(canCancelSlot(g,2,2,'below'));
  assert(!canCancelSlot(g,2,0,'below'));
  assert(!canCancelSlot({...g,letters:[A,B]},1,0,'above'));
  assert(verifyRefinement({...g,letters:[B,A,M]},['0','1/2','2']));
  assert.throws(()=>verifyRefinement(g,['0','1']),/refinement/);
  w.factors[2][1]=B;
  assert(!verifyDisplacement(g,w));
});
test('BIT ordered bit correction and noncommuting T33 control',()=>{
  const goal={operator:M,times:['2','0'],cut:'1',order:2};
  for(let order=1;order<=5;order++){
    const g={...goal,order};
    const w=bitCorrection(g);
    assert(verifyBitCorrection(g,w));
    w.coefficients[2*order-1]='0';
    assert(!verifyBitCorrection(g,w));
  }
  // Projectors with both off-diagonal directions exercise signed
  // displacements, a fractional threshold and nonzero diagonal blocks.
  for (const a of [-2,-1,0,1,2]) {
    const operator = matrix(a,1,a*(1-a),1-a);
    for (let order=1;order<=5;order++) {
      const probe = {operator,order,times:['-1/3','3/5'],cut:'1/3'};
      assert(verifyBitCorrection(probe,bitCorrection(probe)));
    }
  }
  assert.throws(()=>bitCorrection({...goal,operator:A}),/idempotent/);
  assert.deepEqual(bitPolynomial(2),['0','0','3','-2']);
  const {W,S}=bitCorrection(goal);
  const diag=x=>matrix(x,0,0,x);
  const base=plus(plus(mul(diag(3),S[2]),mul(diag(-2),S[3])),mul(diag(2),W[3]));
  const correction=matrix(3,6,0,-3);
  assert.deepEqual(plus(base,mul(W[2],correction)),M);
  assert.deepEqual(plus(base,mul(correction,W[2])),matrix(1,-5,0,0));
  const exact=factorDisplacement({times:goal.times,cuts:[goal.cut],letters:[M,M,M]});
  for (const [j,set] of [1,3,7].entries()) {
    assert.deepEqual(exact.factors[0][set],S[j+1]);
    assert.deepEqual(exact.inverses[1][set],W[j+1]);
  }
});
test('SPLIT arbitrary squarefree series and unit constant requirement',()=>{
  const base={times:['0','-3/2'],cuts:['0','3/4'],coefficients:[I,A,B,M]};
  const w=factorDisplacement(base);
  assert(verifyDisplacement(base,w));
  assert(verifyRefinement(base,['-2','0','1/3','3/4']));
  assert.throws(()=>factorDisplacement({...base,coefficients:[A,I]}),/unit constant/);
  assert.throws(()=>factorDisplacement({...base,coefficients:[I,A,B]}),/power of two/);
  assert.throws(()=>canCancelSlot(base,0,1,'below'),/contain exactly/);
  for (let i=-2; i<=2; i++) for (let j=-2; j<=2; j++) {
    const letters = [matrix(i,1,0,j), matrix(j,0,1,i), matrix(0,i,j,1)];
    const g = {letters,times:['-1/3','3/5'],cuts:['0']};
    assert(verifyRefinement(g,['-1/5','0','3/5']));
  }
});
