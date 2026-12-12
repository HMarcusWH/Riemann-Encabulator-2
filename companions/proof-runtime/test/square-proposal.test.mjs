import assert from 'node:assert/strict';
import { test } from 'node:test';
import { admitProof, encodeCanonicalGoal } from '../admission.mjs';
import { generateLeanConsumer } from '../lean-adapter.mjs';
import { planProof } from '../planner.mjs';
import { encodeProof } from '../verify.mjs';

const propose = coefficients => planProof('sum-of-squares', { coefficients, proposal: 'bounded' });
const goal = coefficients => Buffer.from(encodeCanonicalGoal({ type: 'polynomialNonnegative', coefficients }));
const bytes = proof => Buffer.from(encodeProof(proof));

test('bounded SOS is explicit and replays against the original polynomial through existing rules', () => {
  const p = ['1', '0', '-1', '0', '1'];
  const proof = propose(p);
  assert.deepEqual(proof.steps.map(step => step.rule), ['rationalPolynomial', 'sumOfSquares']);
  const witness = { squares: [['-1', '0', '1'], ['0', '1']] };
  assert.deepEqual(proof, planProof('sum-of-squares', { coefficients: p, witness }));
  assert.equal(admitProof(bytes(proof), goal(p)).status, 'established');
  assert.match(generateLeanConsumer(bytes(proof), goal(p)).expected, /∀ x : ℝ, 0 ≤ target x/u);
  const negative = ['-1', ...p.slice(1)];
  assert.throws(() => propose(negative), { code: 'NO_CERTIFICATE' });
  assert.equal(admitProof(bytes(proof), goal(negative)).code, 'TARGET_MISMATCH');
  proof.steps[1].witness.squares[0][0] = '1';
  assert.equal(admitProof(bytes(proof), goal(p)).status, 'rejected');
  for (const extra of [{}, { proposal: true }, { proposal: 'bounded', witness }, { witness: { squares: [] } }]) {
    assert.throws(() => planProof('sum-of-squares', { coefficients: p, ...extra }), { code: 'INVALID_PROOF' });
  }
});

test('zero, repeated roots, rational weights, degree and resource limits', () => {
  for (const p of [['0'], ['2/3'], ['5/2', '1', '1'], ['1/4', '0', '-1', '0', '1'],
    ['1', '-4', '6', '-4', '1'], ['1', '0', '0', '0', '-2', '0', '0', '0', '1']]) {
    assert.equal(admitProof(bytes(propose(p)), goal(p)).status, 'established');
  }
  for (const p of [['-1'], ['1', '1'], ['1', '0', '-3', '0', '1']]) {
    assert.throws(() => propose(p), { code: 'NO_CERTIFICATE' });
  }
  assert.throws(() => propose(['2/2']), { code: 'INVALID_PROOF' });
  assert.throws(() => propose(['1', '0']), { code: 'INVALID_PROOF' });
  assert.throws(() => propose(['9'.repeat(257)]), { code: 'RESOURCE_LIMIT' });
  const n = '9'.repeat(128);
  assert.throws(() => propose([n, '0', n, '0', n, '0', n, '0', n]), /factor budget/);
  const degreeTen = [...Array(10).fill('0'), '1'];
  assert.throws(() => propose(degreeTen), { code: 'RESOURCE_LIMIT' });
  const explicit = planProof('sum-of-squares', { coefficients: degreeTen, witness: { squares: [[...Array(5).fill('0'), '1']] } });
  assert.equal(admitProof(bytes(explicit), goal(degreeTen)).status, 'established');
});

test('hidden quartic identities count unresolved proposals separately', t => {
  let verified = 0, unresolved = 0;
  // (a + bx + cx²)² + (d + ex)². Only expanded coefficients reach the planner.
  for (let a = -4; a <= 4; a++) for (let b = -3; b <= 3; b++) for (let c = 1; c <= 2; c++) {
    for (let d = -3; d <= 3; d++) for (let e = 1; e <= 3; e++) {
      const p = [a*a + d*d, 2*(a*b + d*e), b*b + 2*a*c + e*e, 2*b*c, c*c].map(String);
      try {
        const proof = propose(p);
        assert.equal(admitProof(bytes(proof), goal(p)).status, 'established');
        verified++;
      } catch (error) {
        if (error.code !== 'NO_CERTIFICATE') throw error;
        unresolved++;
        const supplied = { squares: [[a,b,c].map(String), [d,e].map(String)] };
        const proof = planProof('sum-of-squares', { coefficients: p, witness: supplied });
        assert.equal(admitProof(bytes(proof), goal(p)).status, 'established');
      }
    }
  }
  t.diagnostic(`Quartic fixtures, ${verified} reconstructed and ${unresolved} unresolved`);
  assert.equal(verified + unresolved, 2646);
  assert(verified >= 2586);
});
