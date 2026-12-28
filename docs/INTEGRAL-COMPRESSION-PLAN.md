# Integral compression beyond independent blocks

The [SC implementation](INTEGRAL-COMPRESSION.md) constructs one reduction and repeats it at every integer index. Its filtered contractions and transport theorems remain useful. They do not construct an inverse for an operator coupling different indices. This plan adds three independently reviewable inputs to the [composition planner](SOLVER_COMPOSITION.md).

The [worked examples, evidence and replay commands](CAUSAL-COMPRESSION.md) cover all three families. The [solver workflow](../.github/workflows/solver.yml) runs the independent checks, installed client tests and Lean controls.

## Scope decisions

- A finite word of possibly different integral cells repeats over nonnegative indices. Group one period together, filter by the number of initial periods that vanish, and allow arbitrary interactions inside a period and finite lag across periods. This covers varying cell ranks, matrices and torsion orders in a periodic presentation. It does not cover arbitrary functions on the integers.
- A causal pivot has a formal inverse exactly when its constant term is invertible over the integers. This gives a map on products and their prefix completions. A direct sum instead requires a polynomial inverse. Local finiteness of the original matrix alone cannot justify elimination.
- Transport preserves the obstruction groups. A separate calculation on the residual complex must establish their vanishing. Failure to invert the requested pivot rules out that pivot, leaving other contractions open.
- In the [Zeta-23 source audit](ZETA23-TRANSFER.md), quotient images and truncation commute under the stated assumptions. The valuation argument does not give a global integral pivot. Here a column is redundant only after an exact image test modulo the target relations. Complex orthogonality has no role in the integral test.

## Implementation and tests

| Stage | Deliverable | Acceptance test |
| --- | --- | --- |
| IC00 | Freeze the three input grammars, assembly and objectives. | Retain the original request independently of every proof. |
| IC01 | Present maps of finitely generated abelian groups by relation matrices. | Reject a map that fails to descend. |
| IC02 | Construct integral responses or separating obstructions. | Distinguish surjectivity from splitting for the reduction of integers modulo four to integers modulo two. |
| IC03 | Test column redundancy modulo relations. | Retain an inclusion-minimal generating set and verify the image. |
| IC04 | Permit different source, pivot and target ranks within a repeated period. | Include unequal ranks and distinct torsion factors. |
| IC05 | Use compatible filtered maps on all prefix quotients. | Independently compare successive truncations. |
| IC06 | Represent interactions by integral matrix polynomials in the right shift. | Exercise a genuine off-diagonal lag. |
| IC07 | Compute the Schur operator with exact adjugate and determinant data. | Reject changed coefficients even beyond the displayed prefix. |
| IC08 | Solve the inverse recurrence on each finite prefix. | Verify both inverse identities at each tested precision. |
| IC09 | Construct the limit and the contraction in Lean. | Check the shift inverse on a product and the direct-sum obstruction. |
| IC10 | Detect stabilization and derived-limit obstructions on integral towers. | Check a finite torsion tower and a nonzero derived-limit witness on a free tower. |
| IC11 | Recover the filtered target and decide strong convergence for supported residuals. | Separate the complete product from an incomplete direct sum and retain an unknown case. |
| IC12 | Bind the Rust planner, MCP examples and independent checker to the same inputs. | Replay checked successes, obstructions and unknowns with the producer disabled. |
| IC13 | Qualify the Lean theorems and exercise adversarial regressions. | Audit axioms, alter proofs, mutate objectives and verify resource stops. |

The [causal follow-up](CAUSAL-CLOSURE.md) extends IC07 and IC11–IC13 with block discovery, reversible polynomial operations and one-way projections. The supported classes deliberately admit an unknown outcome. It is an error to report strong convergence just because many truncations agree or a proof of transport exists.
