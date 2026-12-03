# Exact linear program bounds in Lean

The proof-v1 goal supplies the objective, equality constraints and right-hand
side. Variables range over nonnegative reals. The optimum goal also supplies
the proposed point and objective value.

| Verdict | Exact conclusion | Finite certificate |
| --- | --- | --- |
| Optimal | The point is feasible, attains the stated value, and each feasible point costs at least that value. | A feasible primal point and dual multiplier with componentwise dual feasibility and equal objective values. |
| Unbounded | For every real lower bound there is a feasible point costing strictly less. | A feasible base point and a nonnegative null direction with strictly negative objective slope. |

The generated [Lean consumer](../../companions/proof-runtime/lean-adapter.mjs) checks the finite
premises after casting the rational data to real scalars. The [Lean theorems](../../companions/proof-runtime/lean/EncabulatorLinearProgramBounds.lean)
use weak duality for optimality and choose a feasible step on the improving
ray for each requested bound. Ties are allowed. The unbounded reference case
has initial objective 2 and slope −1/2.

Use the [pinned Lean and Mathlib environment](proof-v1-lean-adapter.md#replay-the-two-reference-instances)
and separate fresh output directories to repeat each kernel check.

```sh
node verification/replay_lean_adapter.mjs --lp-optimal /path/to/pinned-mathlib4 /path/to/new-optimal
node verification/replay_lean_adapter.mjs --lp-unbounded /path/to/pinned-mathlib4 /path/to/new-unbounded
```

The [optimality receipt](../../verification/lean_lp_optimal_instance_receipt.json) and
[unboundedness receipt](../../verification/lean_lp_unbounded_instance_receipt.json) record the
finite target, proof bytes and trust-zero kernel report for each reference case.
The [Farkas replay](proof-v1-lean-lp-infeasibility.md) covers the infeasible verdict.
