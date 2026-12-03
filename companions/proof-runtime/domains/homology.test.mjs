import assert from 'node:assert/strict';
import test from 'node:test';
import {
  classifyRationalCycle, constructRationalHomologyBasis, simplicialChainComplex, verifyRationalHomologyBasis,
} from './homology.mjs';

const triangle = [[2],[0,2],[0],[1,2],[1],[0,1]];
const loop = ['1','-1','1'];

test('ordered triangle boundaries identify cycles, fillings and unchanged original coordinates', () => {
  const shell = simplicialChainComplex(triangle, 1);
  assert.deepEqual(shell.bases.current, [[0,1],[0,2],[1,2]]);
  assert.deepEqual(shell.chain.boundary, [['-1','-1','0'],['1','0','-1'],['0','1','1']]);
  assert.deepEqual(simplicialChainComplex(triangle.slice().reverse(), 1), shell);
  assert.equal(classifyRationalCycle(shell.chain, loop), 'nonboundary-cycle');
  assert.equal(classifyRationalCycle(shell.chain, ['0','0','0']), 'boundary');
  assert.equal(classifyRationalCycle(shell.chain, ['1','0','0']), 'not-cycle');
  assert.equal(verifyRationalHomologyBasis(shell.chain, [loop]), true);
  assert.equal(verifyRationalHomologyBasis(shell.chain, [['1/3','-1/3','1/3']]), true);
  assert.equal(verifyRationalHomologyBasis(shell.chain, [['1','1','1']]), false);
  const filled = simplicialChainComplex([...triangle,[0,1,2]], 1);
  assert.deepEqual(filled.chain.nextBoundary, [['1'],['-1'],['1']]);
  assert.equal(classifyRationalCycle(filled.chain, loop), 'boundary');
  assert.deepEqual(constructRationalHomologyBasis(filled.chain), []);
  assert.equal(verifyRationalHomologyBasis(filled.chain, [loop]), false);
  assert.deepEqual(simplicialChainComplex([], 0).chain, {lower:0,current:0,upper:0,boundary:[],nextBoundary:[]});
});

test('quotient test detects dependence modulo the image and retains explicit zero dimensions', () => {
  const chain = {lower:0,current:3,upper:24,boundary:[],
    nextBoundary:[Array(24).fill('2'),Array(24).fill('0'),Array(24).fill('0')]};
  assert.equal(classifyRationalCycle(chain, ['1','0','0']), 'boundary');
  assert.equal(verifyRationalHomologyBasis(chain,[['0','1','1'],['1','1','1']]), false);
  assert.equal(verifyRationalHomologyBasis(chain,[['1','1','0'],['-3','0','1/2']]), true);
  assert.equal(verifyRationalHomologyBasis(chain,constructRationalHomologyBasis(chain)), true);
  const zero = simplicialChainComplex([[5]],0);
  assert.deepEqual(constructRationalHomologyBasis(zero.chain), [['1']]);
  assert.deepEqual(constructRationalHomologyBasis(simplicialChainComplex([[5]],5).chain), []);
});

test('all tetrahedral graph and face subcomplexes match Euler characteristic and component counts', () => {
  const vertices = [[0],[1],[2],[3]];
  const edges = [[0,1],[0,2],[0,3],[1,2],[1,3],[2,3]];
  const triangles = [[0,1,2],[0,1,3],[0,2,3],[1,2,3]];
  for (let mask = 0; mask < 64; mask++) {
    const graph = edges.filter((_,i) => mask & (1<<i));
    const components = [0,1,2,3];
    for (const [a,b] of graph) {
      const replace = components[b], withLabel = components[a];
      for (let i=0; i<4; i++) if (components[i] === replace) components[i] = withLabel;
    }
    const b0 = new Set(components).size;
    const available = triangles.filter(face => graph.filter(edge => edge.every(v => face.includes(v))).length === 3);
    for (let subset = 0; subset < 1<<available.length; subset++) {
      const faces = available.filter((_,i) => subset & (1<<i));
      const b2 = faces.length === 4 ? 1 : 0;
      const expected = [b0, b0 - vertices.length + graph.length - faces.length + b2, b2];
      for (let k=0; k<=2; k++) {
        const {chain} = simplicialChainComplex([...vertices,...graph,...faces],k);
        const basis = constructRationalHomologyBasis(chain);
        assert.equal(basis.length,expected[k]);
        assert.equal(verifyRationalHomologyBasis(chain,basis),true);
      }
    }
  }
});

test('reject incomplete inventories, non-complex boundaries, malformed coordinates and exhausted work', () => {
  for (const inventory of [[[0],[1],[0,2]], [[0],[0]], [[0],[1],[1,0]], [[0,0]], [[-1]], [Array(2)]]) {
    assert.throws(() => simplicialChainComplex(inventory,0), {code:'INVALID_PROOF'});
  }
  const bad = {lower:1,current:1,upper:1,boundary:[['1']],nextBoundary:[['1']]};
  assert.throws(() => verifyRationalHomologyBasis(bad,[]), /compose to zero/);
  const {chain} = simplicialChainComplex(triangle,1);
  assert.throws(() => classifyRationalCycle(chain,Array(3)), {code:'INVALID_PROOF'});
  assert.throws(() => constructRationalHomologyBasis(chain,0), {code:'RESOURCE_LIMIT'});
  assert.throws(() => simplicialChainComplex(triangle,1,1), {code:'RESOURCE_LIMIT'});
  assert.throws(() => simplicialChainComplex(Array.from({length:25},(_,i)=>[i]),0), {code:'RESOURCE_LIMIT'});
});
