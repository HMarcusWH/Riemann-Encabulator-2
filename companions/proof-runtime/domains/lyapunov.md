# Exact quadratic Lyapunov certificates

Import `verifyQuadraticLyapunov(target, witness, work?)` from
`@riemann-encabulator/proof-runtime/domains/lyapunov`. Supply the original
matrix $A$, offset $b$, proposed equilibrium $e$, and real symmetric metric
$P$ in exact rational coordinates. The witness contains `metricLdl` and
`slackLdl`, each with the existing `{lower,diagonal}` format.

| Target convention | Fixed-equilibrium condition | Positive-semidefinite slack | Consequence for $V(x)=(x-e)^T P(x-e)$ |
| --- | --- | --- | --- |
| `kind:"discrete"`, `normFactor:q`, $0\le q<1$ | $Ae+b=e$ | $q^2P-A^T P A$ | $V(x_k)\le q^{2k} V(x_0)$ for $x_{k+1}=Ax_k+b$. |
| `kind:"continuous"`, `decayRate:r`, $r>0$ | $Ae+b=0$ | $-(A^TP+PA)-rP$ | $V(x(t))\le e^{-rt}V(x(0))$ for $x'=Ax+b$ and $t\ge0$. |

Both claims hold globally over real initial states. The discrete factor $q$
applies to the induced norm $\sqrt V$. The continuous rate $r$ applies
to quadratic energy and gives norm decay $e^{-rt/2}$. Every sublevel ellipsoid
is forward invariant, and the certified equilibrium is globally
asymptotically stable. A nonnormal matrix may produce initial growth
in the Euclidean norm while this weighted energy decays.

```js
import assert from 'node:assert/strict';
import { verifyQuadraticLyapunov } from '@riemann-encabulator/proof-runtime/domains/lyapunov';

const target = {
  kind: 'continuous', matrix: [['-1','2'],['0','-1']], offset: ['0','1'],
  equilibrium: ['2','1'], metric: [['1','0'],['0','4']], decayRate: '1',
};
const witness = {
  metricLdl: {lower: [['1','0'],['0','1']], diagonal: ['1','4']},
  slackLdl: {lower: [['1','0'],['-2','1']], diagonal: ['1','0']},
};
assert.equal(verifyQuadraticLyapunov(target, witness), true, 'Expected certified energy decay at rate 1');
```

The verifier checks positive definiteness of the metric, reconstructs the
slack from the target, and checks its supplied LDL factor. A zero slack
pivot can certify equality in some directions or an exactly attained rate.
The cap is 24 coordinates and 256 decimal digits per input rational component.
The verifier reserves $n^2(4n+10)$ units for an $n$-coordinate problem before
arithmetic. The default budget is 150,000 and the maximum is 1,000,000.
Resource failures use `RESOURCE_LIMIT`. A malformed target raises
`INVALID_PROOF`. A false equilibrium, inadmissible rate or incorrect
factorization returns `false`.
