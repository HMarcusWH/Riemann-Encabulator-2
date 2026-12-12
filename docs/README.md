# Documentation

This documentation covers the published alpha.1 and the integrated alpha.2 candidate. The root Cargo package is `riemann-encabulator-2` and its default library import is `riemann_encabulator`. The Rust core performs checked finite calculations. The companion tools construct certificates and replay them against a mathematical goal and policy supplied by the caller.

| What do you want to do? | Start here |
| --- | --- |
| Use the core from a Rust application | [Quick start](../README.md#quick-start) · [Installation and troubleshooting](GETTING_STARTED.md) |
| Build from a clean checkout and verify an answer | [End-to-end walkthrough](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/END_TO_END.md) |
| Construct a portable certificate or a typed goal | [Node proof runtime](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/main/companions/proof-runtime) |
| Verify a proof in an application | [Rust and WebAssembly verifier](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/main/companions/proof-verifier) · [Python SDK](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/main/companions/python-sdk) |
| Choose one of the six optional Rust profiles | [Supported operations and package replay](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/OPTIONAL_PROFILE_PACKAGES.md) |
| Check which mathematics has been formalized | [Lean evidence registry](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/LEAN_CHECKS.md) |
| Replay the integrated analysis or prepare its Rust packages | [Integrated build](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/INTEGRATED-BUILD.md) |

## Learn by task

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

- The [cookbook](COOKBOOK.md) indexes complete Rust programs and their expected output.
- The [API reference](API.md) explains the inherited API and points to the 2.0 surface. Generate Rustdoc below to see every public signature for your checkout.
- The [specification](SPEC.md), [numerical model](NUMERICS.md) and [limitations](LIMITATIONS.md) explain mathematical domains, capacities and error conditions.
- The [mathematical foundations index](MATHEMATICAL_FOUNDATIONS.md) maps the 63 inherited contracts to their sources. The [Lean evidence registry](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/LEAN_CHECKS.md) tracks declarations, audits, proof instances and soundness results for the successor. The [provenance guide](PROVENANCE.md) explains attribution.
- The [performance guide](PERFORMANCE.md) describes the fixed benchmark inputs and how to reproduce them.

For a cloned development repository, run `cargo +1.85.1 doc --offline --locked --no-deps` and open `target/doc/riemann_encabulator/index.html`. The Rustdoc pages provide the actual compiler-facing signatures. No additional documentation generator is required.

## Release and qualification

The [2.0 release status](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/RELEASE_STATUS.md) tracks the bounded-core selection and its qualification. The [expansion build status](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/EXPANSION_BUILD_STATUS.md) lists the optional mathematics and proof packages. The [Lean evidence registry](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/docs/LEAN_CHECKS.md) links the checked propositions and their pinned kernel receipts.

The predecessor `riemann-encabulator 1.0.0-rc.1` was published from the original repository. Its installation instructions and release evidence apply to that version. [Published 1.x crate](https://crates.io/crates/riemann-encabulator/1.0.0-rc.1) · [Publication and consumer verification](https://github.com/HMarcusWH/Riemann-Encabulator/actions/runs/47130984469)

## For contributors and independent reviewers

Packaged core guides use relative links to files in the Cargo archive. Links to the proof tools and release procedures open the development repository. For reproducible review, browse those pages at the same commit as the package. Start with the [contributor checks](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/CONTRIBUTING.md) and the [production qualification procedure](https://github.com/HMarcusWH/Riemann-Encabulator-2/blob/main/verification/epochs/README.md#hosted-production-qualification-v1).

[Back to the README](../README.md)
