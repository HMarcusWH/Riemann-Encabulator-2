# Documentation

Start with the [five-minute example](../README.md#quick-start) or [Getting started](GETTING_STARTED.md). This unpublished 2.0 preview adds checked wide arithmetic, constructive linear algebra and polynomial tools to the original finite core.

## Learn by task

Use the [end-to-end walkthrough](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/END_TO_END.md) to build from a pinned checkout, replay the worked example using Rust and Python, and assemble the independent review packet.

| Guide | Topics |
| --- | --- |
| [1. Arithmetic and intervals](guide/01-arithmetic-and-intervals.md) | Integer accumulators, reduced rationals, interval operations |
| [2. Matrices](guide/02-matrices.md) | Views, shapes, transposes, products and quadratic forms |
| [3. Gram and energy](guide/03-gram-and-energy.md) | Signed weights, ordered minors, finite energy |
| [4. Certificates](guide/04-certificates.md) | Strict PD, witnesses, inconclusive results |
| [5. Polynomials and coordinates](guide/05-polynomials-and-basis.md) | Coefficients, interpolation, derivatives, exact constraints and metrics |
| [6. Blocks and Schur complements](guide/06-blocks-and-schur.md) | Assembly, extraction and supplied equations |
| [7. Finite trees](guide/07-finite-trees.md) | Topology, delay, cover and high-path predicates |
| [8. Errors and resources](guide/08-errors-and-resources.md) | Result states, buffer sizes, overflow and no_std integration |
| [9. Moments and jets](guide/09-moments-and-jets.md) | Centered projection, normalized jets and repeated-node interpolation |
| [10. Linear systems](guide/10-linear-systems.md) | Verified rank, solve, complete nullspace and inconsistency |
| [11. Canonical Schur operations](guide/11-canonical-schur.md) | Canonical symmetric response and full target witnesses |
| [12. Finite arithmetic](guide/12-finite-arithmetic.md) | Dirichlet convolution, Möbius sums and moment compression |
| [Divisor defects](guide/divisor-defects.md) | Defect energy and exact squarefree omission certificates |
| [Product kernels](guide/product-kernel.md) | Signed alias terms, rank-one correction and corner compensation |
| [13. Weighted finite forms](guide/13-weighted-finite-forms.md) | Laguerre moments, finite Jordan mass and real signed Pick forms |
| [Laurent prefixes](guide/laurent-prefixes.md) | Signed exponents, unknown tails, inversion and affine correction |
| [Symbolic prime weights](guide/symbolic-prime-weights.md) | Exact Dirichlet inversion and finite prime-log expressions |
| [14. Piecewise energy and Laplace](guide/14-piecewise-energy-and-laplace.md) | Cell integrals, Laplace determinants, and guarded powers |
| [Higher poles](guide/higher-poles.md) | Exact real pole jets and checked squared-radius isolation |
| [15. Residual iteration](guide/15-residual-iteration.md) | Metric adjoints, checked finite descent and obstruction floors |
| [Population ledger](guide/population-ledger.md) | Complete fingerprint bins, verified removal and survivor budgets |
| [16. Constructive certificates](guide/16-construct-and-check.md) | Gram witnesses, codimension-one completion and ordinary cubic Schur response |
| [Algebra certificates](guide/algebra-certificates.md) | Signed selection, exact inertia and physical metric adjoints |
| [Krylov spans](guide/krylov-starts.md) | Exact cyclicity and explicit starting power |
| [Wide rational factors](guide/wide-factors.md) | Checked rational accumulation and exact scaled-factor certificates |

## Look up a detail

- [Cookbook](COOKBOOK.md): complete programs and exact expected outputs, organized by task.
- [API reference](API.md): all authored public declarations, contract IDs, and error/resource behavior.
- [Specification](SPEC.md), [numerical model](NUMERICS.md), [limitations](LIMITATIONS.md): precise mathematical and implementation boundaries.
- [Mathematical foundations](MATHEMATICAL_FOUNDATIONS.md) and [provenance](PROVENANCE.md): proof, definition, manuscript, local argument and exact-case navigation.
- [Performance](PERFORMANCE.md): how to reproduce fixed host benchmarks, without interpreting a timing as mathematical correctness.

For a cloned development repository, run `cargo +1.85.1 doc --offline --locked --no-deps` and open `target/doc/riemann_encabulator/index.html`. The Rustdoc pages provide the actual compiler-facing signatures. No additional documentation generator is required.

## Release and qualification

The [2.0 release status](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/RELEASE_STATUS.md) tracks the bounded-core selection and its qualification. The [expansion build status](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/EXPANSION_BUILD_STATUS.md) lists the optional mathematics and proof packages. The [Lean evidence registry](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/LEAN_CHECKS.md) links the checked propositions and their pinned kernel receipts.

The selected 1.0 mathematics is feature-complete. The immutable [onboarding baseline](https://github.com/HMarcusWH/Riemann-Encabulator/tree/4988a726410124a037d005a7b83b5af9e299c7a8) passed [integrated technical qualification](https://github.com/HMarcusWH/Riemann-Encabulator/actions/runs/46516158352) (13 jobs). This is historical evidence for that exact revision, not acceptance of another commit. Independent admission and publication remain pending; see the [release checklist](https://github.com/HMarcusWH/Riemann-Encabulator/blob/4988a726410124a037d005a7b83b5af9e299c7a8/docs/RELEASE_CHECKLIST.md) and [independent review procedure](https://github.com/HMarcusWH/Riemann-Encabulator/blob/4988a726410124a037d005a7b83b5af9e299c7a8/docs/INDEPENDENT_REVIEW.md). The latest candidate's identity and results must be checked separately.

## For contributors and independent reviewers

The [development repository](https://github.com/HMarcusWH/Riemann-Encabulator-2) retains the full host-only verification tools, frozen contracts and qualification guides. A consumer package intentionally need not include all of those tools. Immutable proof links in the foundations index point to their reviewed sources.

[Back to the README](../README.md)
