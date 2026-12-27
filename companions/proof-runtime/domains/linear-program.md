# Search standard-form linear programs

For rational data, [planLinearProgram](linear-program.mjs) searches for a certificate of optimality, infeasibility or unboundedness below for

$$
\min c^T x, \qquad Ax=b,\qquad x\ge 0.
$$

From `companions/proof-runtime` or its `domains` directory, pass the example to `node --input-type=module -` on standard input.

```js
import assert from 'node:assert/strict';
import { verifyProof } from '@riemann-encabulator/proof-runtime';
import { planLinearProgram } from '@riemann-encabulator/proof-runtime/domains/linear-program';
import { verifyLinearProgram } from '@riemann-encabulator/proof-runtime/domains/certificates';
import { planLinearProgramProof } from '@riemann-encabulator/proof-runtime/planner';

const problem = { objective: ['2', '3'], constraints: [['1', '2']], rhs: ['2'] };
const result = planLinearProgram(problem, { systems: 2 });
assert.equal(result.status, 'verified', 'Reduced search should succeed within two solves');
assert.deepEqual(result.witness, { kind: 'optimal', primal: ['0', '1'], dual: ['3/2'] },
  'Expected the original two-column optimum and its dual bound');
console.log(result.witness);
const verified = verifyLinearProgram(problem, result.witness);
assert.equal(verified, true, 'Primal and dual failed verification on the original problem');
console.log(verified); // true

const direct = planLinearProgram(problem, { systems: 2, reduceColumns: false });
assert.equal(direct.status, 'unproved', 'Full-column search should remain inconclusive');
assert.equal(direct.reason, 'solve-budget', 'Full-column search should exhaust the two solves');
console.log(direct.reason); // solve-budget

const proof = planLinearProgramProof(problem, { systems: 2 });
const goal = { type: 'linearProgramOptimal', problem, point: ['0', '1'], value: '3' };
assert.deepEqual(proof.steps[0].witness, problem, 'The proof must retain both original columns');
assert.deepEqual(proof.steps[1].witness, result.witness, 'The proof must carry the lifted certificate');
assert.deepEqual(verifyProof(proof, goal), goal, 'Proof must establish an optimal value of 3');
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

## Short certificates after reduction

When the retained columns are independent, a negative component of the unique signed solution gives a separating dual. Solve the transpose system against that coordinate vector and restore all original row positions. When there is one extra column, the planner can also detect an improving zero column or an opposite pair. In the latter case shifting along the ray can repair a negative basic component. The checker verifies the full point and direction. An accepted ray consumes a second budget slot.

## Conflicting dependent equations

The planner checks omitted rows using the first basic solution of the independent equations, even if some coordinates are negative. Any discrepancy holds for every solution of the independent equations. If the omitted row is $a$ and the basis matrix is $B$, solve $B^T y=a_{B}^T$ to express that row as a combination of the independent rows. The coefficients $y$ and a multiplier of $-1$ on the omitted row annihilate the matrix. Choose the overall sign so the pairing with the original right-hand side is negative. The checker replays the resulting Farkas multiplier against every original column.

This reuses the factored basis and charges the transpose solve in place of a cost dual. If the multiplier is too wide, phase I can still search with the remaining budget.

The [dependent-row regression](linear-program.test.mjs) sets $x_i+x_{i+n}=1$ for each of $n$ pairs and asks for a total of $n-1$ or $n+1$. For $n=1$ through $12$, the planner at [the audit baseline](https://github.com/HMarcusWH/Riemann-Encabulator-2/commit/71b0f1bd70a7ddf59f9c5dd745534842e53508bb) certified 0 of 24 cases with two solves and 16 of 24 with the default 256. The new route certifies all 24 with two solves, with or without column reduction. One solve still leaves these cases open. Restoring the total to $n$ invalidates each multiplier.

## Limits and fallback

The original dimension bound is 24, with at least one variable. Each wire numerator or denominator is limited to 256 decimal digits. Normalization uses bounded exact rational arithmetic with the existing 16,384-bit intermediate limit. Internal ratios may exceed the wire limit. Only original coefficients and lifted witness components appear on the wire.

The shared `systems` limit is an integer from 1 to 4096 and defaults to 256. It charges every attempted square solve, including dual, recession and phase-I solves. The basis prefix scan allowance is the solve limit times the original width times the larger of one and the row rank. If a reduced search hits an arithmetic or witness-size limit with budget left, or finishes without a certificate, the planner can retry the original columns using the remaining allowances. Exhaustion stays inconclusive. The `reduceColumns` option defaults to `true`. Passing `false` starts with all original columns.

## Reproduce the comparison

Run `node --test domains/linear-program*.test.mjs test/linear-program-proof.test.mjs` from the companion root. The [seeded comparison](linear-program-rays.test.mjs) uses two ranks, twelve seeds, and four problem families. Each has four positive multiples per independent direction. Half have a dependent equality. The four families exercise an optimum, an infeasible cone, an opposite-column improving direction and a zero-column improving direction. Every successful certificate also faces a corrupted-witness check.

| Solve limit | Full columns | With reduction |
| ---: | ---: | ---: |
| 2 | 1 / 96 | 96 / 96 |
| 8 | 26 / 96 | 96 / 96 |
| 32 | 51 / 96 | 96 / 96 |
| 256 | 83 / 96 | 96 / 96 |

The [earlier reduced planner](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/c7d36bf11862ddb80198947442faa2aa29d44df5/verification/measurements/2026-12-27/proof/README.md#what-changed-in-coverage) verified 26 at two solves and 90 at eight. The [follow-up](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/c7d36bf11862ddb80198947442faa2aa29d44df5/verification/benchmark-closure.md#implementation-plan-and-acceptance-results) gained 70 and six completions at those limits. At 32 and 256 solves both versions already covered the full panel. The same 96 deliberately repetitive inputs recur at every limit. These counts measure coverage and give no estimate of typical column duplication or elapsed time.

If a request with a small cap stops at its budget, a caller can explicitly retry with a larger value such as `{ systems: 32 }`. The first call never raises its own cap.
