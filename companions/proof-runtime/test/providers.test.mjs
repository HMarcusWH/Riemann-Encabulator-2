import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import test from 'node:test';
import { admitProof, encodeCanonicalGoal } from '../admission.mjs';
import { readSymmetricMatrix } from '../exact.mjs';
import { verifyLdl } from '../ldl-verifier.mjs';
import { certifyLinearProgram, planLinearProgramProof, planProof } from '../planner.mjs';
import { PROVIDER_FORMAT, replayProviders } from '../providers.mjs';
import { FORMAT, MAX_WIRE_BYTES, encodeProof, verifyProof } from '../verify.mjs';

const digest = value => createHash('sha256').update(value).digest('hex');
const goal = proposition => Buffer.from(encodeCanonicalGoal(proposition));
const proofBytes = proof => Buffer.from(encodeProof(proof));
const matrix = [['2', '1'], ['1', '2']];
const statement = { type: 'positiveDefinite', matrix };
const factor = { lower: [['1', '0'], ['1/2', '1']], diagonal: ['2', '3/2'] };

function authoredProof(matrix, factor) {
  return {
    format: FORMAT,
    conclusion: 'positive',
    steps: [
      { id: 'matrix', rule: 'rationalSymmetricMatrix', premises: [], witness: matrix },
      { id: 'positive', rule: 'positiveByLdl', premises: ['matrix'], witness: factor },
    ],
    statement: { type: 'positiveDefinite', matrix },
  };
}

function artifacts(id, goalBytes, proofBytes) {
  return { id, goalBytes, proofBytes };
}

function pins(artifact, requires = []) {
  return { id: artifact.id, goalSha256: digest(artifact.goalBytes), proofSha256: digest(artifact.proofBytes), requires };
}

function manifest(root, providers) {
  return { format: PROVIDER_FORMAT, root, providers };
}

test('direct, hand-authored, planned and provider routes establish the same external target', () => {
  const expected = goal(statement);
  const manual = authoredProof(matrix, factor);
  const planned = planProof('positive-definite', { matrix });
  assert.doesNotThrow(() => verifyLdl(readSymmetricMatrix(matrix, 'matrix'), factor));
  assert.deepEqual(verifyProof(manual), statement);
  assert.equal(admitProof(proofBytes(manual), expected).status, 'established');
  assert.equal(admitProof(proofBytes(planned), expected).status, 'established');

  const provider = artifacts('reviewed', expected, proofBytes(manual));
  const wireBytes = expected.length * 2 + provider.proofBytes.length;
  const outcome = replayProviders(expected, manifest('reviewed', [pins(provider)]), [provider], {
    maxReplays: 1, maxWireBytes: wireBytes,
  });
  assert.equal(outcome.status, 'established');
  assert.deepEqual(outcome.admission.statement, statement);
  assert.equal(outcome.wireBytes, wireBytes);
  assert(Object.isFrozen(outcome.receipts));
  assert(Object.isFrozen(outcome.admission.statement.matrix[0]));
});

test('provider deduplicates a shared dependency and ignores artifact presentation order', () => {
  const expected = goal(statement);
  const planned = proofBytes(planProof('positive-definite', { matrix }));
  const leaf = artifacts('leaf', expected, planned);
  const left = artifacts('left', expected, planned);
  const right = artifacts('right', expected, planned);
  const root = artifacts('root', expected, planned);
  const selection = manifest('root', [pins(root, ['left', 'right']), pins(right, ['leaf']), pins(leaf), pins(left, ['leaf'])]);
  const outcome = replayProviders(expected, selection, [root, left, leaf, right], { maxReplays: 4 });
  assert.equal(outcome.status, 'established');
  assert.deepEqual(outcome.receipts.map(receipt => receipt.providerId), ['leaf', 'left', 'right', 'root']);
  assert.equal(replayProviders(expected, selection, [root, left, leaf, right], { maxReplays: 3 }).code, 'RESOURCE_LIMIT');
});

test('root and dependency pins cannot transfer proofs across exact goals', () => {
  const alternate = [['1', '0'], ['0', '1']];
  const otherGoal = goal({ type: 'positiveDefinite', matrix: alternate });
  const expected = goal(statement);
  const supplied = proofBytes(authoredProof(matrix, factor));
  const provider = artifacts('root', expected, supplied);
  const selection = manifest('root', [pins(provider)]);
  assert.equal(replayProviders(otherGoal, selection, [provider]).code, 'PROVIDER_TARGET_MISMATCH');

  const otherProof = proofBytes(planProof('positive-definite', { matrix: alternate }));
  const mismatched = artifacts('root', expected, otherProof);
  assert.equal(replayProviders(expected, selection, [mismatched]).code, 'STALE_PROVIDER');
  const verifiedWrongTarget = replayProviders(expected, manifest('root', [pins(mismatched)]), [mismatched]);
  assert.equal(verifiedWrongTarget.code, 'TARGET_MISMATCH');
  assert.equal(verifiedWrongTarget.providerId, 'root');

  const leaf = artifacts('leaf', otherGoal, supplied);
  const dependency = manifest('root', [pins(provider, ['leaf']), pins(leaf)]);
  const mismatch = replayProviders(expected, dependency, [provider, leaf]);
  assert.equal(mismatch.code, 'TARGET_MISMATCH');
  assert.equal(mismatch.providerId, 'leaf');
  assert.equal(replayProviders(expected, dependency, [provider, { ...leaf, goalBytes: expected }]).code, 'STALE_PROVIDER');
});

test('provider graph rejects cycles, missing entries, duplicates and extra records', () => {
  const expected = goal(statement);
  const supplied = proofBytes(authoredProof(matrix, factor));
  const root = artifacts('root', expected, supplied);
  const leaf = artifacts('leaf', expected, supplied);
  const code = providers => replayProviders(expected, manifest('root', providers), [root, leaf]).code;
  assert.equal(code([pins(root, ['leaf']), pins(leaf, ['root'])]), 'CYCLIC_PROVIDER');
  assert.equal(code([pins(root, ['root'])]), 'CYCLIC_PROVIDER');
  assert.equal(code([pins(root, ['missing']), pins(leaf)]), 'MISSING_PROVIDER');
  assert.equal(code([pins(root, ['leaf', 'leaf']), pins(leaf)]), 'INVALID_PROOF');
  assert.equal(code([pins(root), pins(root)]), 'INVALID_PROOF');
  assert.equal(code([pins(root), pins(leaf)]), 'INVALID_PROOF');
  assert.equal(replayProviders(expected, manifest('root', [pins(root)]), [leaf]).code, 'INVALID_PROOF');
});

test('independent replay limits reject oversize providers and preserve an exhausted planner budget', () => {
  const program = { objective: ['1'], constraints: [['1']], rhs: ['2'] };
  const supplied = { kind: 'optimal', primal: ['2'], dual: ['1'] };
  const verified = certifyLinearProgram(program, supplied);
  const expected = goal({ type: 'linearProgramOptimal', problem: program, point: ['2'], value: '2' });
  const provider = artifacts('supplied', expected, proofBytes(verified));
  const selection = manifest('supplied', [pins(provider)]);
  assert.throws(() => planLinearProgramProof(program, { systems: 1 }), { code: 'RESOURCE_LIMIT' });
  const bytes = 2 * expected.length + provider.proofBytes.length;
  assert.equal(replayProviders(expected, selection, [provider], { maxWireBytes: bytes - 1 }).code, 'RESOURCE_LIMIT');
  assert.equal(replayProviders(expected, selection, [provider], { maxReplays: 0 }).code, 'RESOURCE_LIMIT');
  const oversize = { ...provider, proofBytes: Buffer.alloc(MAX_WIRE_BYTES + 1) };
  Object.defineProperty(oversize.proofBytes, 'byteLength', { value: 0 });
  assert.equal(replayProviders(expected, selection, [oversize]).code, 'RESOURCE_LIMIT');
  assert.equal(replayProviders(expected, selection, [provider], { maxWireBytes: bytes }).status, 'established');
  assert.equal(admitProof(proofBytes(planLinearProgramProof(program, { systems: 2 })), expected).status, 'established');
});

test('replays 80 small symmetric matrices against an independent determinant criterion', () => {
  const fraction = (numerator, denominator) => numerator % denominator === 0
    ? String(numerator / denominator) : `${numerator}/${denominator}`;
  let cases = 0;
  for (let a = -1; a <= 2; a++) {
    for (let b = -2; b <= 2; b++) {
      for (let c = -1; c <= 2; c++) {
        const matrix = [[String(a), String(b)], [String(b), String(c)]];
        const determinant = a * c - b * b;
        const positive = a > 0 && determinant > 0;
        const factor = { lower: [['1', '0'], [a > 0 ? fraction(b, a) : '0', '1']],
          diagonal: [String(a), a > 0 ? fraction(determinant, a) : String(c)] };
        const expected = goal({ type: 'positiveDefinite', matrix });
        const provider = artifacts('sample', expected, proofBytes(authoredProof(matrix, factor)));
        const outcome = replayProviders(expected, manifest('sample', [pins(provider)]), [provider]);
        assert.equal(outcome.status, positive ? 'established' : 'rejected', `matrix ${a},${b},${c}`);
        cases++;
      }
    }
  }
  assert.equal(cases, 80);
});
