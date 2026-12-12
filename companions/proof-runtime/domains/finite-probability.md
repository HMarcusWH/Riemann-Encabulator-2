# Finite probabilities and absorption

The `finite` domain accepts canonical rational strings and complete finite distributions with nonnegative weights summing to one. The order of the supplied coordinates defines state identity. All operations below support up to 24 states on each axis.

| Operation | Return value |
| --- | --- |
| `finiteMoments(p,a,b=a)` | Both means, population variances, and covariance under the same weights |
| `jointMarginals(table)` | Both marginals and the result of testing every cell against their product |
| `conditionDistribution(p,event)` | Conditional probabilities at the original indices, with zero outside the Boolean event. Zero event mass raises an error. |
| `markovAbsorption(P,classes,work?)` | Exact target probabilities and mean first hitting times of the whole absorbing boundary |
| `verifyMarkovAbsorption(P,classes,witness,work?)` | Independent replay of reachability, boundary data and both systems of first-step equations |

```js
import assert from 'node:assert/strict';
import { markovAbsorption, verifyMarkovAbsorption } from '@riemann-encabulator/proof-runtime/domains/finite';

const P = [['1/2','1/4','1/4'], ['0','1','0'], ['0','0','1']];
const classes = ['transient', 'target', 'other'];
const witness = markovAbsorption(P, classes);
assert.deepEqual(witness.targetProbability, ['1/2', '1', '0'], 'Expected equal chances of either terminal');
assert.deepEqual(witness.meanTimeToBoundary, ['2', '0', '0'], 'Expected two steps from the transient state');
assert.equal(verifyMarkovAbsorption(P, classes, witness), true, 'Absorption witness failed replay');
```

Rows of `P` are probability distributions. Each `target` or `other` row must be absorbing. Every `transient` state must have a positive-probability path to a boundary state. In a finite chain, choose one such simple path per transient state. Their minimum probability is positive and each uses at most the number of states in steps. This gives a geometric upper bound on the chance of avoiding the boundary, a finite mean hitting time, and uniqueness of both first-step solutions.

The constructor solves two rational linear systems on the transient states. The verifier checks the original transitions directly. Target boundary probabilities are one, other boundary probabilities are zero, and times on both types of boundary are zero. At each transient state the verifier checks `uᵢ = Σ Pᵢⱼuⱼ` and `tᵢ = 1 + Σ Pᵢⱼtⱼ`. In the example the mean of two steps is the time to either terminal state. The target is reached with probability one half.

Malformed input, a nonabsorbing terminal, or a closed class with no path to a boundary raises an error. A well-formed inconsistent witness returns false. Work defaults to 400,000 units with a ceiling of 1,000,000. The usual finite rational input, intermediate and output limits apply. Run `node --test domains/absorption.test.mjs` from the companion root to replay the closed-form gambler's ruin and malformed-model controls.
