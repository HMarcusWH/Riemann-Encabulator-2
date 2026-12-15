# Exact domain operations

The optional Node companion shares its rational parsing and resource checks with the proof runtime. These are separate exact consumer contracts over canonical rational strings. From a local package installation, import a module as `@riemann-encabulator/proof-runtime/domains/<name>`, omitting `.mjs`. The examples also run from `companions/proof-runtime` with `node --input-type=module`.

For signed arithmetic, polynomial filters, covariance, joint rounding and ordered tensor operations, start with the [research methods index](research.md). It distinguishes local checks from portable filter proofs.

| Module | Operations |
| --- | --- |
| `algebra.mjs` | Construct and verify isolating intervals for real algebraic roots. Compare roots, evaluate signs, and construct exact rational affine images, [sums and products](real-root-arithmetic.md). Compare rational functions on their common domain and retain exclusions after cancellation. Verify supplied factor products. |
| `expressions.mjs` | Normalize and compare [rational expression DAGs](expressions.md) while preserving excluded inputs. |
| `eigenvalues.mjs` | Construct the characteristic polynomial and [isolate every eigenvalue of a small symmetric rational matrix](eigenvalues.md) with its multiplicity. |
| `factor.mjs` | Construct rational polynomial factors by bounded Kronecker search. Solve and verify rational points in triangular systems with finite nonzero fibers. |
| `certificates.mjs` | Check standard-form LP optimality, infeasibility and unboundedness, and convex quadratic optimality by checked KKT conditions. Verify polynomial sums of squares, constrained polynomial bounds and maximum-flow/minimum-cut pairs. |
| `ideal.mjs` | Verify exact multivariate ideal membership and [construct or replay lexicographic Gröbner bases](buchberger.md) with combinations in the original generators. |
| `ideal.mjs` | Verify [semialgebraic lower and upper bounds](semialgebraic.md) from polynomial identities. |
| `quadratic-program.mjs` | Search for and check [convex quadratic KKT certificates](QUADRATIC_PROGRAM.md) under a bounded active-set search. |
| `typed-target.mjs` | Build and inspect [caller-authored typed targets](typed-target.md) for proof admission. |
| `operators.mjs` | Apply and compose [sparse rational operators](operators.md) and check exact adjoint, reconstruction and Gram certificates. |
| `linear-program.mjs` | [Group proportional columns](linear-program.md) and construct exact basic optimality, improving-ray and Farkas infeasibility witnesses within one solve budget. |
| `source.mjs` | Match independently pinned source bytes and replay [piecewise polynomial, higher-pole and Laguerre-tail integrals](source-analytic.md). |
| `finite.mjs` | Compute [moments, conditioning, joint probabilities and Markov absorption](finite-probability.md). Check [stationarity and convergence](markov.md), [planar intersections, hulls and circle predicates](planar-geometry.md), rational Betti numbers, graph certificates and finite affine trajectories. |
| `finite.mjs`, `tensors.mjs` | Contract [finite rational tensors](tensors.md), permute axes, apply mode maps and check supplied decomposition and flattening certificates. |
| `lyapunov.mjs` | Verify [metric contraction and Lyapunov energy bounds](lyapunov.md) for discrete and continuous affine models. |
| `homology.mjs` | Construct signed boundaries of finite simplicial complexes, classify cycles and check a [rational representative basis](homology.md) modulo boundaries. |
| `shortest-paths.mjs`, `spanning-trees.mjs` | Construct and verify [exact directed shortest-walk and undirected minimum-spanning certificates](weighted-graphs.md). |
| `maximum-flow.mjs`, `graph-construction.mjs` | Construct [flow/cut, bipartite matching/cover and connectivity witnesses](graph-construction.md) for the existing graph checkers. |

An isolated real root uses a polynomial and an open interval with rational nonroot endpoints. Sturm variation counts establish distinct roots, including roots of polynomials with repeated factors. A calculation that runs out of its subdivision or arithmetic budget throws a resource error.

A checked LP witness is specific to the supplied minimization problem with equality constraints and nonnegative variables. The checkers accept witnesses from any solver. Finite models and chain groups use the exact supplied data.

Tensor axes have extents from 0 to 24 and row-major entries. A shape with a
zero extent has no entries. Contracting along an empty extent produces an
exact zero for every output coordinate; a free empty extent gives an empty
output. Rank-zero shape `[]` holds one scalar. Output shape and storage limits
apply even when summation is empty.

The LP constructor first retains the cheapest column per positive direction with all
zero columns preserved. Set `reduceColumns: false` to search the full set directly.
It selects independent original constraint rows for the basic-point
search and restores every original dual coordinate. If this search finishes without a
witness, it enumerates dual bases of the auxiliary phase-I problem with one signed
artificial variable per original equality. Every proposed Farkas multiplier is
checked against the entire original matrix and right-hand side. Matrix dimensions
are bounded by 24. Row selection costs at most cubic arithmetic work in this
dimension. The shared `systems` limit (default 256, maximum 4096) charges every
attempted square solve, including singular bases and the phase-I dual search.
Reaching the limit leaves the problem unresolved.

The ideal checkers work over `Q[x₀, …, xₙ₋₁]` with fixed lexicographic order, where the first coordinate has highest priority. A sparse polynomial is an array of `{ exponents, coefficient }` terms in strictly ascending lexicographic order. Each exponent vector has the declared length and uses nonnegative integers. Coefficients are nonzero canonical rational strings. An empty table represents zero.

- `verifyIdealMembership({ variables, generators, target }, { multipliers }, work?)` checks the exact identity `target = Σ multipliers[i] * generators[i]`.
- `verifyGroebnerBasis({ variables, generators, basis }, { basisCombinations }, work?)` checks an exact generator combination for every basis polynomial, then reduces every original generator and every unordered basis S-pair to zero. It checks the supplied basis in order and accepts bases with redundant or nonmonic nonzero polynomials.

The checkers return `false` on a failed mathematical check and throw on malformed input or resource exhaustion. They admit at most 8 variables, 16 generators and 16 basis polynomials, with at most 256 sparse terms and total degree 64 per input or intermediate polynomial. Shared exact rational limits apply. The integer work budget defaults to 250,000 and is capped at 1,000,000. It charges for parsing and replay, including leading-term scans, divisor tests and term updates.

Run the domain tests with `node --test domains/*.test.mjs` from this companion, or use `node --test` to exercise the full companion.
