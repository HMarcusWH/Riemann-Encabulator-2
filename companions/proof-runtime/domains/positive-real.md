# Certify a finite positive-real filter optimum

Choose one permitted sign \(s\) and a single real coefficient vector \(a\) for the entire rational matrix \(B\). The problem requires \(a_0=1\) and \(\operatorname{Re}\sum_j a_j e^{ijt}\ge 0\) on the unit circle. Minimize the hinge cost \(\sum_i\max(0,s(Ba)_i)\). This certificate concerns the supplied finite matrix. Establishing its arithmetic origin or a limiting estimate requires separate evidence.

## Replay the two-row tie

Both shifted dual matrices in this example are singular. The independently supplied goal binds the row order, entries, signs, dimensions, problem kind and requested value. The ordinary `admitProof` entry point keeps its previous rule set. Use the explicit closed filter policy for this extension.

```js
import assert from 'node:assert/strict';
import { encodeProof } from '@riemann-encabulator/proof-runtime';
import { positiveRealGoal, planPositiveRealOptimum } from '@riemann-encabulator/proof-runtime/planner';
import { admitPositiveRealOptimum, positiveRealPolicy } from '@riemann-encabulator/proof-runtime/admission';
import { boundPositiveRealFilter } from '@riemann-encabulator/proof-runtime/domains/positive-real';

const problem = { kind: 'positiveRealHingeV1', rows: 2, columns: 2,
  rowMajor: ['2', '1', '-2', '1'], signs: ['-1', '1'] };
const bytes = x => Buffer.from(encodeProof(x));
const expected = bytes(positiveRealGoal(problem, '1'));
const witness = { sign: '1', a: ['1', '-1'], value: '1', boundary: 'l1', lower: [
  { sign: '-1', box: [[1, '1']] }, { sign: '1', box: [[0, '1']] },
] };
const packet = bytes(planPositiveRealOptimum(problem, witness));
const policy = positiveRealPolicy();
const result = admitPositiveRealOptimum(expected, packet, policy);
assert.equal(result.status, 'established');
assert.equal(result.work, 47);
const changedGoal = bytes(positiveRealGoal(problem, '2'));
assert.equal(admitPositiveRealOptimum(changedGoal, packet, policy).status, 'rejected');
const partial = boundPositiveRealFilter(problem, { ...witness, lower: witness.lower.slice(1) });
assert.equal(partial.status, 'open');
assert.equal(partial.upper, '1');
assert.equal(partial.lower, null);
console.log(result.statement.value);
```

## Evidence and bounds

- `positiveRealGoal(problem, value)` builds a claim from the caller's problem and expected optimum. Save it independently. The SHA-256 covers `encodeProof(problem)` including its final newline. The matrix appears once in the proof.
- `planPositiveRealOptimum(problem, witness)` packages and checks a supplied witness. It does not search for coefficients. The two closed rules are `positiveRealFilterProblem` and `positiveRealFilterOptimum`. A source step alone proves nothing.
- `checkPositiveRealFilter(problem, witness, limits?)` checks exact optimality in memory. `boundPositiveRealFilter` permits a gap between the feasible cost and the common lower value and accepts partial sign coverage. A missing sign leaves the global lower value unset. Both throw on bad evidence.
- `admitPositiveRealOptimum(goalBytes, proofBytes, policy)` checks canonical UTF-8 bytes and returns a receipt. Use `positiveRealPolicy({maxWork: 47})` to set a tighter budget for this example. At 46 the result is `resource_limit`. The local mathematical API omits graph and target parsing costs. Conditional composition is unsupported.
- The standalone Fraction oracle accepts this extension via `python3 -B verification/check_proof_v1.py --allow-filter PROOF GOAL` from a checkout. It implements the fixed ceilings. The caller still enforces the selected policy separately.

Signs are sorted unique strings `"-1"` and `"1"`, or a singleton. Rational inputs are canonical reduced strings. Each dual box lists increasing zero-based row indices with rational weights in \((0,1]\). Omitted rows have weight zero. Use one box per allowed sign in the same order.

The `l1` certificate requires \(\sum_{j>0}|a_j|\le 1\). The `chebyshev` certificate bounds the polynomial on the whole interval \([-1,1]\) using the derivative bound \(\sum j^2|a_j|\) and exact midpoint enclosures. Subdivision stops at depth 18. An uncertain cell leaves feasibility open.

For each sign the checker forms \(b_j=s\sum_i u_i B_{ij}\) from its box \(u\). It checks positive semidefiniteness of \(T-qI\) for \(T_{ij}=b_{|i-j|}\) and the proposed common lower value \(q\). A zero pivot requires all remaining cross terms in that column to vanish. The mathematical implication uses Fejér–Riesz factorization. Each admissible real-part polynomial has a trace-one positive semidefinite Gram \(X\) with \(a_j=2\sum_i X_{i,i+j}\) for \(j>0\). The hinge cost dominates the box pairing \(\operatorname{tr}(TX)\ge q\). A feasible value equal to this bound verifies the optimum.

At most 4,096 rows and 24 columns are supported, subject to wire size and policy. One meter spans the proof. A unit is charged per graph step, scalar parse, box index, row, boundary cell, pivot and exact addition, subtraction, multiplication or division. The default maxima are 1,000,000 work units, 256 decimal digits per input component, 16,384 intermediate bits before reduction and 1,048,576 bytes per wire document.

## Check a portable interval

For an independently specified `positiveRealFilterBoundsV1` goal, call `admitPositiveRealBounds(goalBytes, proofBytes, positiveRealBoundsPolicy())`. Both functions come from `@riemann-encabulator/proof-runtime/admission`. Bind the problem digest and both rational endpoints in the expected goal. The checker verifies all signed lower bounds using exact cosine moments of positive rational masses. It checks the feasible upper cost and proves the real part is nonnegative by a polynomial identity and a complete Bernstein subdivision.

A packet with equal endpoints establishes an exact value while retaining the interval rule. The optimum-only policy refuses it. Strict intervals prove only inclusion. The local `boundPositiveRealFilter` operation permits partial lower information, so use the portable admission function when full sign coverage is required. See the [packet contracts](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/companions/proof-verifier/RULES.md) and [arithmetic reproduction](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/69bff374e8445c23e8cabaaaf443174fc0c16b26/docs/RESEARCH_METHODS.md#try-both-signs).

### How far can a strict interval narrow?

On [63 arithmetic matrices](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/c7d36bf11862ddb80198947442faa2aa29d44df5/verification/measurements/2026-12-27-followup/filter.json), optional active-set refinement preserved 39 optimum packets and one equal-endpoint packet byte for byte. It raised every lower bound and lowered every upper bound on the remaining 23. Their maximum relative gap, $(U-L)/L$, fell from about $9.97\times10^{-8}$ to $1.09\times10^{-15}$. Node and native replay agreed on all packets. Total verifier work rose from 2,333,581 to 2,364,067 units.

Keep the interval policy for those 23 cases. A separate [exact denominator audit](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/c7d36bf11862ddb80198947442faa2aa29d44df5/companions/discovery/strategy/RESEARCH-METHODS.md#can-the-23-intervals-close-in-the-portable-format) excludes every rational value with at most 256 denominator digits. It leaves the precise minima and their rationality open. The audit data cannot be admitted as a proof-v1 packet.

## Generate signed-prefix inputs

Use `signedPrefixTransform(source, levels, limits?)` on signed integer cells. For each column with `{first, stride, scale}`, row \(h\) is `scale` times the sum over inclusive indices from `first` to \(\lfloor h/\mathrm{stride}\rfloor\). Empty sums vanish. Cells and scales accept safe JSON integers or canonical integer strings. The function emits contiguous row-major tiles with offset, shape and a digest over each unhashed tile. It charges one unit per source and level, then two per output coordinate. Optional `maxDimension` and `maxWork` cap both tile dimensions and aggregate work.

```js
import assert from 'node:assert/strict';
import { signedPrefixProblem, signedPrefixTransform } from '@riemann-encabulator/proof-runtime/domains/signed-prefix';
const cells = [0, -3, 5, -4];
const tiles = signedPrefixTransform(cells, [{ first: 1, stride: 1, scale: -1 }]);
assert.deepEqual(tiles[0].rowMajor, ['0', '3', '-2', '2']);
assert.deepEqual(signedPrefixProblem(cells).rowMajor, ['0', '0', '5', '1']);
```

`signedPrefixProblem` builds the dyadic example with \(H=2^n\) between 4 and 4,096. Column \(j=0,\ldots,n-2\) uses cutoff \(2^{\lfloor(n-j)/2\rfloor}\), stride \(2^j\) and scale \(4^j\). The source adapter supplies and checks the signed cells, including all endpoint conventions.
