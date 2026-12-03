import assert from 'node:assert/strict';
import test from 'node:test';
import { verifyGroebnerBasis, verifyIdealMembership } from './ideal.mjs';

const polynomial = (...terms) => terms.map(([coefficient, ...exponents]) => ({ coefficient, exponents }));
const zero = [];
const one = polynomial(['1', 0, 0]);
const x = polynomial(['1', 1, 0]);
const y = polynomial(['1', 0, 1]);
const minusX = polynomial(['-1', 1, 0]);
const f = polynomial(['-1', 0, 1], ['1', 2, 0]); // x^2 - y
const g = polynomial(['-1', 0, 0], ['1', 1, 1]); // xy - 1
const h = polynomial(['-1', 0, 2], ['1', 1, 0]); // x - y^2
const k = polynomial(['-1', 0, 0], ['1', 0, 3]); // y^3 - 1
const minusY2 = polynomial(['-1', 0, 2]);
const xyPlusOne = polynomial(['1', 0, 0], ['1', 1, 1]);
const combinations = [[one, zero], [zero, one], [y, minusX], [minusY2, xyPlusOne]];

test('ideal membership binds the exact target and every ordered generator', () => {
  const problem = { variables: 2, generators: [f, g], target: h };
  const witness = { multipliers: [y, minusX] };
  assert.equal(verifyIdealMembership(problem, witness), true);
  assert.equal(verifyIdealMembership({ ...problem, target: k }, witness), false);
  assert.equal(verifyIdealMembership({ ...problem, generators: [g, f] }, witness), false);
  assert.equal(verifyIdealMembership(problem, { multipliers: [y, zero] }), false);
  assert.throws(() => verifyIdealMembership(problem, { multipliers: [y] }), { code: 'INVALID_PROOF' });
});

test('checks a nonreduced basis with exact representations and nonzero S-polynomials', () => {
  const problem = { variables: 2, generators: [f, g], basis: [f, g, h, k] };
  assert.equal(verifyGroebnerBasis(problem, { basisCombinations: combinations }), true);
  assert.equal(verifyGroebnerBasis({ ...problem, basis: [h, k] },
    { basisCombinations: combinations.slice(2) }), true);
  const nonmonic = polynomial(['3/2', 0, 0], ['-3/2', 0, 3]);
  const scaledCombination = [polynomial(['3/2', 0, 2]), polynomial(['-3/2', 0, 0], ['-3/2', 1, 1])];
  assert.equal(verifyGroebnerBasis({ ...problem, basis: [f, g, h, nonmonic] },
    { basisCombinations: [...combinations.slice(0, 3), scaledCombination] }), true);
});

test('a Gröbner-basis claim must check both ideal inclusions', () => {
  assert.equal(verifyGroebnerBasis({ variables: 2, generators: [x, y], basis: [x] },
    { basisCombinations: [[one, zero]] }), false);
  assert.equal(verifyGroebnerBasis({ variables: 2, generators: [x], basis: [one] },
    { basisCombinations: [[one]] }), false);
  assert.equal(verifyGroebnerBasis({ variables: 2, generators: [f, g], basis: [f, g, h, k] },
    { basisCombinations: [...combinations.slice(0, 3), [one, zero]] }), false);
  assert.throws(() => verifyGroebnerBasis({ variables: 2, generators: [f, g], basis: [f, g, h, k] },
    { basisCombinations: combinations.slice(0, 3) }), { code: 'INVALID_PROOF' });
});

test('identity combinations do not excuse nonzero critical remainders', () => {
  assert.equal(verifyGroebnerBasis({ variables: 2, generators: [f, g], basis: [f, g] },
    { basisCombinations: combinations.slice(0, 2) }), false);

  // The pairs involving z reduce to zero. The nonadjacent pair must still be checked.
  const inThreeVariables = p => p.map(term => ({ ...term, exponents: [...term.exponents, 0] }));
  const a = inThreeVariables(f);
  const b = polynomial(['1', 0, 0, 1]);
  const c = inThreeVariables(g);
  const unit = inThreeVariables(one);
  const problem = { variables: 3, generators: [a, b, c], basis: [a, b, c] };
  for (const singlePair of [[a, b], [b, c]]) {
    assert.equal(verifyGroebnerBasis({ ...problem, generators: singlePair, basis: singlePair },
      { basisCombinations: [[unit, zero], [zero, unit]] }), true);
  }
  assert.equal(verifyGroebnerBasis(problem,
    { basisCombinations: [[unit, zero, zero], [zero, unit, zero], [zero, zero, unit]] }), false);
});

test('zero ideal, constant ring and exact rational cancellation have the expected semantics', () => {
  assert.equal(verifyIdealMembership({ variables: 2, generators: [], target: zero }, { multipliers: [] }), true);
  assert.equal(verifyIdealMembership({ variables: 2, generators: [], target: one }, { multipliers: [] }), false);
  assert.equal(verifyGroebnerBasis({ variables: 2, generators: [zero], basis: [] },
    { basisCombinations: [] }), true);
  assert.equal(verifyGroebnerBasis({ variables: 2, generators: [one], basis: [] },
    { basisCombinations: [] }), false);
  assert.equal(verifyIdealMembership({ variables: 2, generators: [x, x], target: zero },
    { multipliers: [polynomial(['1/7', 0, 0]), polynomial(['-1/7', 0, 0])] }), true);
  assert.equal(verifyGroebnerBasis({ variables: 0, generators: [polynomial(['2/3'])], basis: [polynomial(['1'])] },
    { basisCombinations: [[polynomial(['3/2'])]] }), true);
});

test('rejects malformed or noncanonical polynomial tables and witness shapes', () => {
  const check = target => verifyIdealMembership({ variables: 2, generators: [x], target },
    { multipliers: [one] });
  for (const bad of [polynomial(['1', 1]), polynomial(['1', 1, 0, 0]), polynomial(['1', -1, 0]),
    polynomial(['1', -0, 0]), polynomial(['1', 0, 0.5]), polynomial(['2/2', 1, 0]), polynomial(['0', 1, 0]),
    polynomial(['1', 1, 0], ['1', 1, 0]), polynomial(['1', 1, 0], ['1', 0, 1]), Array(1),
    [{ coefficient: '1', exponents: [1, 0], extra: 0 }]]) {
    assert.throws(() => check(bad), { code: 'INVALID_PROOF' });
  }
  const problem = { variables: 2, generators: [x], basis: [x] };
  assert.throws(() => verifyGroebnerBasis(problem, { basisCombinations: [[one]], extra: true }),
    { code: 'INVALID_PROOF' });
  assert.throws(() => verifyGroebnerBasis({ ...problem, basis: [zero] }, { basisCombinations: [[one]] }),
    { code: 'INVALID_PROOF' });
  assert.throws(() => verifyGroebnerBasis(problem, { basisCombinations: [Array(1)] }),
    { code: 'INVALID_PROOF' });
});

test('direct API binds polynomial and witness entries despite overridden array methods', () => {
  const target = polynomial(['2', 1, 0]);
  target.map = callback => x.map(callback);
  assert.equal(verifyIdealMembership({ variables: 2, generators: [x], target }, { multipliers: [one] }), false);

  const wrongPowers = [0, 1];
  wrongPowers.map = callback => [1, 0].map(callback);
  const wrongMonomial = [{ coefficient: '1', exponents: wrongPowers }];
  assert.equal(verifyIdealMembership(
    { variables: 2, generators: [x], target: wrongMonomial }, { multipliers: [one] },
  ), false);

  const multipliers = [y, zero];
  multipliers.map = callback => [y, minusX].map(callback);
  assert.equal(verifyIdealMembership({ variables: 2, generators: [f, g], target: h }, { multipliers }), false);
  const basisCombinations = [[zero], [one]];
  basisCombinations.map = callback => [[one], [one]].map(callback);
  assert.equal(verifyGroebnerBasis(
    { variables: 2, generators: [x], basis: [x, x] }, { basisCombinations },
  ), false);
});

test('work, degree and storage exhaustion remain resource errors', () => {
  const problem = { variables: 2, generators: [f, g], basis: [f, g, h, k] };
  assert.throws(() => verifyGroebnerBasis(problem, { basisCombinations: combinations }, 1),
    { code: 'RESOURCE_LIMIT' });
  assert.throws(() => verifyGroebnerBasis(problem, { basisCombinations: combinations }, 1_000_001),
    { code: 'INVALID_PROOF' });
  const target = polynomial(['1', 64, 0]);
  assert.equal(verifyIdealMembership({ variables: 2, generators: [target], target },
    { multipliers: [one] }), true);
  assert.throws(() => verifyIdealMembership({ variables: 2, generators: [target], target },
    { multipliers: [x] }), { code: 'RESOURCE_LIMIT' });
  const high = polynomial(['-1', 0, 64], ['1', 1, 0]);
  assert.throws(() => verifyGroebnerBasis({ variables: 2, generators: [high, y], basis: [high, y] },
    { basisCombinations: [[one, zero], [zero, one]] }), { code: 'RESOURCE_LIMIT' });
  assert.throws(() => verifyIdealMembership({ variables: 9, generators: [], target: zero },
    { multipliers: [] }), { code: 'RESOURCE_LIMIT' });
  assert.throws(() => verifyIdealMembership({ variables: 2, generators: Array(17).fill(x), target: zero },
    { multipliers: Array(17).fill(zero) }), { code: 'RESOURCE_LIMIT' });
  assert.throws(() => verifyIdealMembership({ variables: 2, generators: [], target: Array(257).fill(one[0]) },
    { multipliers: [] }), { code: 'RESOURCE_LIMIT' });
  const manyTerms = [];
  for (let i = 0; i < 17; i++) {
    for (let j = 0; j < 17; j++) manyTerms.push({ exponents: [i, j], coefficient: '1' });
  }
  assert.throws(() => verifyIdealMembership(
    { variables: 2, generators: [manyTerms.slice(0, 256), manyTerms.slice(256)], target: zero },
    { multipliers: [one, one] },
  ), { code: 'RESOURCE_LIMIT' });
});
