# Exact domain operations

The optional Node companion shares its rational parsing and resource checks with the proof runtime. These are separate exact consumer contracts over canonical rational strings. They support the bounded cases in the table.

| Module | Operations |
| --- | --- |
| `algebra.mjs` | Construct and verify isolating intervals for real algebraic roots. Compare roots and evaluate polynomial signs at them. Construct exact rational affine images. Compare rational functions on their common domain and retain exclusions after cancellation. Verify supplied factor products. |
| `factor.mjs` | Construct rational polynomial factors by bounded Kronecker search. Solve and verify rational points in triangular systems with finite nonzero fibers. |
| `certificates.mjs` | Check standard-form LP optimality, infeasibility and unboundedness, and convex quadratic optimality by checked KKT conditions. Verify polynomial sums of squares, constrained polynomial bounds and maximum-flow/minimum-cut pairs. |
| `linear-program.mjs` | Construct exact basic optimality and improving-ray witnesses within an explicit solve budget. |
| `source.mjs` | Match an independently pinned SHA-256 source and compute the exact integral of its declared rational polynomial on a specified interval. |
| `finite.mjs` | Contract rational tensors. Compute finite expectations and Markov transitions. Check planar predicates, rational Betti numbers, bipartite maximum matching, connectivity, finite affine trajectories and a uniform contraction bound. |

An isolated real root uses a polynomial and an open interval with rational nonroot endpoints. Sturm variation counts establish distinct roots, including roots of polynomials with repeated factors. A calculation that runs out of its subdivision or arithmetic budget throws a resource error.

A checked LP witness is specific to the supplied minimization problem with equality constraints and nonnegative variables. The checkers accept witnesses from any solver. Finite models and chain groups use the exact supplied data.

Run the domain tests with `node --test domains/*.test.mjs` from this companion, or use `node --test` to exercise the full companion.
