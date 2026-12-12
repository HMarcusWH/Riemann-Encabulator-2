# Finite rational homology

Import from `@riemann-encabulator/proof-runtime/domains/homology`.
The chain input uses the existing `rationalBetti` format. Supply the
dimensions `lower, current, upper` and row-major rational matrices
`boundary, nextBoundary` of shapes lower × current and current × upper.
Every operation checks that the two maps compose to zero.

| API | Result |
| --- | --- |
| `classifyRationalCycle(chain, vector, work?)` | `not-cycle`, `boundary`, or `nonboundary-cycle` for the supplied vector in the original coordinates. The zero vector is a boundary. |
| `constructRationalHomologyBasis(chain, work?)` | An array of cycle vectors representing a basis of the kernel modulo the image over the rationals. |
| `verifyRationalHomologyBasis(chain, vectors, work?)` | Checks that each representative has zero boundary, that the representatives are independent modulo the image of the next boundary map, and that their count equals the Betti number. |
| `simplicialChainComplex(simplices, degree, work?)` | Returns `{degree,bases:{lower,current,upper},chain}`. The basis lists label rows and columns. |

The simplicial input lists every nonempty simplex of an abstract finite
complex, including its nonempty faces. Each simplex lists distinct,
increasing, nonnegative integer vertex labels. The constructor checks
face closure and unique simplices, sorts each basis lexicographically,
and applies alternating deletion signs. Vertex boundaries are zero in
ordinary unreduced homology. The empty complex has zero Betti numbers.

```js
import assert from 'node:assert/strict';
import {
  simplicialChainComplex, classifyRationalCycle, verifyRationalHomologyBasis,
} from '@riemann-encabulator/proof-runtime/domains/homology';

const {chain, bases} = simplicialChainComplex([[0],[1],[2],[0,1],[0,2],[1,2]], 1);
assert.deepEqual(bases.current, [[0,1],[0,2],[1,2]], 'Expected lexicographic edge order');
const cycle = ['1','-1','1'];
assert.equal(classifyRationalCycle(chain, cycle), 'nonboundary-cycle', 'The triangle has no filling face');
assert.equal(verifyRationalHomologyBasis(chain, [cycle]), true, 'The loop should form a basis of H₁');
```

The constructor solves the original kernel equations by exact echelon
reduction and back-substitution, extending the image basis only when
a kernel vector represents a new class. The verifier checks the supplied
coordinates directly. Rational homology loses integral torsion.

At most 24 generators per selected chain group and 256 supplied simplices
are accepted. Simplex dimension is capped at 24. Rational components use
the runtime input limit of 256 digits. A constructed representative that
exceeds this portable width yields `RESOURCE_LIMIT`. The default work
budget is 150,000 and the maximum is 1,000,000. For supplied chain maps
the verifier reserves $8w^3+6w^2$ units, where $w$ is the largest of the
three group dimensions or one. Simplicial construction charges inventory
validation, face enumeration and dense boundary allocation separately.
