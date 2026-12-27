# Signed arithmetic, affine bounds and joint rounding

Use these companion APIs for exact finite calculations. They do not add admission rules to the proof kernel. The Node modules are available under `@riemann-encabulator/proof-runtime/domains/<name>`. The examples below run as ES modules from the repository root using Node 22 or later. Supply canonical rational strings such as `'-3/4'` and `'0'`. Indices start at zero. Pass the original problem from the caller to each verifier. A planner's output alone describes what that planner found.

The Python routines require only the standard library. All five larger replays generate their data offline. They use no network services, downloaded research archives or optional solver packages.

## Signed divisor correlation

```js
import { aggregateSignedCorrelation, gramTiles }
  from './companions/proof-runtime/domains/signed-correlation.mjs';
import { verifyOperatorReconstruction }
  from './companions/proof-runtime/domains/operators.mjs';

const family = {
  labels: [2, 4], rows: [['2', '0'], ['-1', '1']],
  population: 3, denominator: '2', cutoff: 5,
};
const result = aggregateSignedCorrelation(family, { traceCutoff: 5 });
console.log(result.lowBins, result.energy); // ['0','1','0','-1/2','0'], '1/2'
for (const { left, right, target } of gramTiles(family)) {
  if (!verifyOperatorReconstruction(target, { left, right })) throw Error('tile mismatch');
}
```

Each row is an integer numerator vector with the same positive denominator. The signed inner products of **ordered** pairs are grouped by least common multiple. `grouped` contains each attained label, including those with zero total. `lowBins[i]` records label `i+1` through the cutoff, including unattained labels. A second computation uses a divisor convolution with Möbius correction and checks every low bin. `correctionBins` counts discrepancies that would arise by dropping the correction. `low + high` is the squared norm of the signed row sum. The two signed components can have different signs.

`crossProducts` gives the column Gram matrix. `gramTiles` yields the upper triangle of block products in row batches of at most 24, with the original start and column offsets. Sum corresponding products across batches and reflect each off-diagonal tile. `products` counts scalar products in the two dense Gram calculations. It excludes divisor bookkeeping and separately requested tile reconstructions.

Write `G` for the row Gram matrix. The trace `q2` sums

```text
(N - 2 + [a = c]) (G[a,b] G[c,b] + G[a,c] G[b,b])
```

over triples with `a != b` and `b != c`. The starting population `N` stays fixed when restricting divisors. `q2Bins` splits the trace by triple LCM up to the optional `traceCutoff`, using divisor inversion. The default omits this extra split. Limits are 1,024 ordered distinct labels in 1…1,024, width 96, 48 characters per scaled integer, cutoff 102,400 and trace cutoff 16,384. Lower `maxProducts` from 60,000,000 to constrain scalar work.

## Adaptive covariance

```js
import { weightedGram, planAdaptiveMinimum, checkAdaptiveMinimum }
  from './companions/proof-runtime/domains/covariance.mjs';

const gram = weightedGram([['2', '1'], ['0', '1']], ['1', '1']);
const input = { gram, entryError: '1/8', tail: { kind: 'scalar', value: '1/2' } };
const evidence = planAdaptiveMinimum(input);
console.log(checkAdaptiveMinimum(input, evidence).conditionalTotal); // '145/56'
```

`weightedGram` constructs every mixed term of a nonnegatively weighted row Gram matrix. It accepts up to 65,536 rows and one million row-by-column-pair operations. For externally accumulated grids, supply the symmetric matrix and an absolute bound `entryError` for each entry. A scalar tail adds its value times the identity. A covariance tail has shape `{ kind: 'covariance', matrix, entryError }`. For either matrix with entrywise error at most `e`, the checker charges `n e I` by Cauchy–Schwarz. This handles signed affine coefficients too.

The checker verifies semidefiniteness of each inflated matrix, rebuilds the objective including off-diagonal terms, and verifies the existing affine minimum proof under the constraint that the coefficients sum to one. Use `maxDimension` up to 24. A singular restricted objective can prevent a unique minimum certificate. The finite envelope and the tail charge are returned separately. The bound on a mathematical total depends on the caller's source and error estimates and on an independent justification of its tail hypothesis. The code only proves the finite envelope minimum.

## Common laws and simultaneous choices

```js
import { planJointRounding, verifyJointRounding, verifyCommonLaw }
  from './companions/proof-runtime/domains/joint-rounding.mjs';

const rows = [[0, ['1', '0']], [1, ['0', '1']]];
const cell = { probabilities: ['1/2', '1/2'], rows };
const problem = {
  kind: 'independent', cells: [cell, cell], theta: '1/2', logCap: '1',
  tests: [{ id: 'scale1', bias: '0' }, { id: 'scale2', bias: '0' }],
};
const witness = planJointRounding(problem);
const report = verifyJointRounding(problem, witness);
if (!report.accepted) throw Error(JSON.stringify(report.violated));
console.log(witness.assignment); // [0, 1]
console.log(verifyCommonLaw({ scores: [['2','0'],['0','2']], minima: ['1','1'] },
  ['1/2', '1/2'])); // true, although neither individual atom passes
```

`verifyCommonLaw(problem, probabilities)` checks all expectation thresholds under the same ordered atoms. `verifySharedPair(relations, [i,j])` checks that one ordered pair occurs in every relation, each represented by its list of allowed pairs. `evaluateTwoChains(p, left, right)` integrates pointwise minima, maxima and squared differences under a single law.

Freeze the tests and incidence rows before planning. Each independent cell contains one probability vector and sparse `[testIndex, scores]` entries. The planner maximizes a weighted score over positive-probability choices. Scores are nonnegative. For each incidence `theta` times the highest supported score must be at most one half. Each test starts with unit weight. The update multiplies by `1 + x` for `x = theta (mean - selected)`. The charge is the sum of squared step caps.

For a conditional law set `kind` to `'conditional'` and replace `cells` with `root`. Each branch has `{ probabilities, children }`. Each leaf has a full `{ scores }` vector. Replay checks all descendants and prices each supported branch using the conditional means and variances, including unchosen branches. The update factor is `(1+x+x²)/(1+theta² variance)`. Downward steps must satisfy `x <= 1`. The charge sums `theta² variance` along the chosen path.

The verifier uses a positive Taylor partial sum to check `exp(logCap) > testCount`. Each margin equals `(logCap + charge) / theta - loss - bias`. The input bias is a nonnegative application allowance. Check `accepted` and inspect both `violated` (negative margins) and `rejected` (nonoptimal local choices). Returning a proposed assignment does not guarantee its margins. These computations establish finite test results only.

There are at most 128 tests and 24 choices per law. The optional limits `maxCells`, `maxIncidences` and `maxNodes` default to 8,192, 65,536 and 2,048 respectively. Tree depth is at most 24.

### One choice for every scenario

A different question arises when you must exhibit one deterministic assignment for all scenarios. Suppose a cell offers score vectors $(1,0)$ and $(0,1)$, with thresholds $(1,1)$. Each scenario can reach its threshold separately. Neither choice satisfies both.

In the post-alpha.8 checkout, [`simultaneous_lifts`](../companions/discovery/examples/simultaneous-lifts.json) asks for one option per cell. The [case replay](RESEARCH_METHODS.md#check-a-transfer-in-the-current-checkout) selects the second option in each cell, recorded as `[1, 1]` with zero-based indices. Their sum $(0,1,1/2)+(1,1/2,0)=(1,3/2,1/2)$ meets all three thresholds exactly.

For a [closed band of rational step functions](../companions/discovery/examples/interval-lifts.json), check every breakpoint and one midpoint between each consecutive pair. The functions are constant on the open pieces. A value at a breakpoint can differ from both neighbours, so sampling only the open pieces can miss a violation.

## Prime roles and height ledgers

```js
import { verifyHeightLedger } from './companions/proof-runtime/domains/height-ledger.mjs';

const problem = { values: ['1','8','9'], primitiveSum: true, layers: [] };
const evidence = { factorizations: [[], [[2,3]], [[3,2]]], radical: '6', layers: [] };
console.log(verifyHeightLedger(problem, evidence).radical); // '6'
```

`classifyPrimeRoles(values, factorizations)` requires sorted, distinct `[prime, exponent]` pairs per base. It checks primes by trial division up to a prime label of one billion, reconstructs the values and reports all positions including shared and private first powers. Set `primitiveSum` to require pairwise coprimality and the sum identity.

A layer contains `{ id, target, places, scale, measurements }`. Places are distinct prime labels or `'infinity'`. Evidence repeats the first four fields and supplies `charges` in place of `measurements`. Each charge must equal its measurement times the positive scale. Each layer must balance separately. The origin of the measurements remains an application premise.

## Inequality programs

```js
import { planInequalityLift, verifyInequalityLift }
  from './companions/proof-runtime/domains/inequality-lift.mjs';

const lp = { objective: ['2','1'], constraints: [['1','1'],['1','0'],['0','1']],
  rhs: ['3','2','2'], free: [false, false] };
const proposal = planInequalityLift(lp);
if (proposal.status === 'verified' && verifyInequalityLift(lp, proposal.witness)) {
  console.log(proposal.witness); // optimum at [2,1], objective 5
}
```

The objective is maximized under `Ax <= b`. All variables are nonnegative except those marked free. Planning splits free columns, adds slacks, and calls the existing minimizer with negated objective. More than 24 expanded columns returns `unproved`. The verifier works in original coordinates. An optimal witness contains `primal` and sparse `dual` entries sorted by original row index. Infeasibility uses a sparse Farkas dual. Unboundedness requires a feasible `primal` anchor and a `ray` of unit gain. Invalid structures throw and false certificates must be rejected.

## Signed quadrature and separated pairs

From `companions/discovery/analysis` run the following Python.

```python
from signed_sums import gaussian_weights, enclose_sum, separated_pairs

weights, radii = gaussian_weights([(-1, -1), (0, 0), (1, 1)], (1, 1))
finite = enclose_sum(weights, [2, -2], radii=radii)
assert finite["finite"][0] <= 0 <= finite["finite"][1]
row = [(1, 1), (2, 2), (3, 3)]
assert separated_pairs([(2, row), (5, row)], 2)["lower"] == -2
```

Use integers or `fractions.Fraction`. Gaussian knots and the decay parameter are closed rational intervals. The integrand is `exp(-a*x*x)` on [−1,1] with 0 ≤ a ≤ 40. The implementation uses directed fixed-point arithmetic and an integrated Taylor polynomial with a rigorous remainder. Up to 1,024 ordered knots and 400 dyadic output bits are supported. `enclose_sum` charges the absolute signal times each weight radius, plus any absolute `bias`. Supplying `tail` also returns a `conditional_total`. Missing tails leave only the finite result.

`separated_pairs` consumes increasing integer positions and three integer interval moments per row with a shared positive denominator `scale`. It sums `u0 v2 + u2 v0 - 2 u1 v1` for separations strictly greater than `gap`. A moving window holds the excluded positions. Defaults cap input at 1,100,000 rows and the window at 65,536 rows.

## Reproduction

Run from the root. The prime replay scans through 2²⁴ and can take several minutes.

```sh
node --test companions/proof-runtime/domains/{signed-correlation,covariance,joint-rounding,height-ledger,inequality-lift}.test.mjs
python3 -B companions/discovery/analysis/test_signed_sums.py
for case in correlation covariance rounding height signed-sums
do
  python3 -B "qa/integration/$case/reference.py" || exit 1
done
```

| Replay | Acceptance checks |
| --- | --- |
| Correlation | 139,042 grouped labels, 169,632 low bins, 478 altered tiles rejected and direct triple controls at levels 5–7 |
| Covariance | Six scales with each tail convention and independent exact affine solves. The conditional J=256 covariance value is about 0.02580844464 |
| Rounding | 4,096 × 64 with 32 failed tests for the one-sided control, 512 × 23 with maximum loss −1271/128 and 15 conditional branches with seven tests |
| Height | 630 primitive sums through largest base 64, plus nonprimitive and altered radical controls |
| Signed sums | Four Gaussian grids at k=16 and two negative prime enclosures, including 580,902,223,141 separated pairs in the second case |
