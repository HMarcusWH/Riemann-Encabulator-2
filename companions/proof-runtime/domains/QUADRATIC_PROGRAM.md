# Construct a small convex quadratic certificate

`planConvexQuadraticMinimum` searches for a rational KKT witness for the objective \(x^T Hx/2 + c^T x\) under \(Ax=b\) and \(Gx\le h\). Supply the original problem and an LDL factor of its positive-semidefinite Hessian. The search verifies the factor and submits each candidate to `verifyConvexQuadraticMinimum` in the original coordinates.

```js
import { planConvexQuadraticMinimum } from '@riemann-encabulator/proof-runtime/domains/quadratic-program';

const problem = {
  hessian: [['2']], linear: ['0'],
  equalities: [], equalityBounds: [],
  inequalities: [['-1'], ['1']], inequalityBounds: ['-2', '3'],
};
const factor = { lower: [['1']], diagonal: ['2'] };
const result = planConvexQuadraticMinimum(problem, factor, { systems: 4 });
```

The search tries subsets of active inequalities in ascending cardinality and input order. It retains all equality rows. Exact elimination produces one representative for each consistent KKT system by assigning zero to free coordinates. A different choice in a singular system can yield a feasible certificate outside this search. The accepted witness includes the point, all equality and inequality multipliers, and the Hessian factor. A verified minimum permits other minimizers.

`systems` defaults to 128 and accepts integer limits from 0 to 512. The order of each KKT system is capped at 24 and includes the variables, equality rows, and selected inequality rows. The arithmetic and witness serialization share the exact proof-runtime numeric limits.

| Outcome | Meaning |
| --- | --- |
| `verified` | The existing checker accepted `witness` for the supplied problem. |
| `resource_limit` | The search reached `system-budget`, `system-order`, or `exact-resource-budget`. |
| `unresolved` | All enumerated systems finished without an accepted candidate. Feasibility, boundedness, and optimality remain open. |

Every outcome reports `systemsTried`. Invalid input or an invalid Hessian factor raises a `ProofError`.
