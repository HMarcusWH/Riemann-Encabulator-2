# Search standard-form linear programs

For rational data, [planLinearProgram](linear-program.mjs) searches for a certificate of optimality, infeasibility or unboundedness below for

$$
\min c^T x, \qquad Ax=b,\qquad x\ge 0.
$$

From `companions/proof-runtime`, run the example with `node --input-type=module`.

```js
import { planLinearProgram } from './domains/linear-program.mjs';
import { verifyLinearProgram } from './domains/certificates.mjs';
import { planLinearProgramProof } from './planner.mjs';

const problem = { objective: ['2', '3'], constraints: [['1', '2']], rhs: ['2'] };
const result = planLinearProgram(problem, { systems: 2 });
console.log(result.witness); // { kind: 'optimal', primal: ['0','1'], dual: ['3/2'] }
console.log(verifyLinearProgram(problem, result.witness)); // true
console.log(planLinearProgram(problem, { systems: 2, reduceColumns: false }).reason); // solve-budget
const proof = planLinearProgramProof(problem, { systems: 2 });
console.log(proof.steps[0].witness); // original two-column problem
```

## Positive proportional columns

The planner validates all original data first. For each nonzero column, let $s_j$ be the absolute value of its first nonzero coefficient. Group the columns by the exact vector $v=A_j/s_j$. This preserves orientation. A column and its negative can provide an improving ray together. Keep every zero column, since a negative-cost one can improve the objective whenever the problem has a feasible point.

For each group, retain an index $k$ minimizing $c_k/s_k$ and preserve the original order of surviving columns. Exact ties choose the earliest index. In the example the costs per unit are $2$ and $3/2$. Picking the second column gives a total cost of $3$.

A nonnegative vector can be consolidated by setting

$$
x'_k=\frac{\sum_j s_j x_j}{s_k}
$$

within each group. This leaves $Ax$ unchanged and can only lower the cost. The reverse map inserts zero at discarded coordinates, preserving feasibility and the reduced cost exactly. These maps apply to both points and homogeneous directions. A dual bound $v^Ty\le c_k/s_k$ implies every discarded dual inequality. A Farkas multiplier with $A_k^Ty\ge0$ also satisfies every discarded sign constraint.

Search restores the full point and direction and leaves all dual coordinates in the original row order. The [existing verifier](certificates.mjs) checks each candidate against the entire original problem. The [proof planner](../planner.mjs) emits the same two-step proof format. A reduced problem on its own cannot establish the caller's full target. An alternative point on a tied optimal face can have a different proof target. Use `certifyLinearProgram(problem, witness)` to check a prescribed witness directly.

## Limits and fallback

The original dimension bound is 24, with at least one variable. Each wire numerator or denominator is limited to 256 decimal digits. Normalization uses bounded exact rational arithmetic with the existing 16,384-bit intermediate limit. Internal ratios may exceed the wire limit. Only original coefficients and lifted witness components appear on the wire.

The shared `systems` limit is an integer from 1 to 4096 and defaults to 256. It charges every attempted square solve, including dual, recession and phase-I solves. The basis prefix scan allowance is the solve limit times the original width times the larger of one and the row rank. If a reduced search hits an arithmetic or witness-size limit with budget left, or finishes without a certificate, the planner can retry the original columns using the remaining allowances. Exhaustion stays inconclusive. The `reduceColumns` option defaults to `true`. Passing `false` starts with all original columns.

## Reproduce the comparison

Run `node --test domains/linear-program*.test.mjs test/linear-program-proof.test.mjs` from the companion root. The [seeded comparison](linear-program-rays.test.mjs) uses two ranks, twelve seeds, and four problem families. Each has four positive multiples per independent direction. Half have a dependent equality. The four families exercise an optimum, an infeasible cone, an opposite-column improving direction and a zero-column improving direction. Every successful certificate also faces a corrupted-witness check.

| Solve limit | Full columns | With reduction |
| ---: | ---: | ---: |
| 2 | 1 / 96 | 26 / 96 |
| 8 | 26 / 96 | 90 / 96 |
| 32 | 51 / 96 | 96 / 96 |
| 256 | 83 / 96 | 96 / 96 |

These are completion counts on deliberately repetitive inputs. The same 96 instances recur at each limit. They provide no estimate of typical column duplication, elapsed time or general solver speed.
