# Cookbook

Every recipe below links to one canonical complete Rust program and its expected stdout. Follow [Getting started](GETTING_STARTED.md), copy the selected Rust block to the consumer application's src/main.rs, and run `cargo +1.85.1 run --offline --locked`. The recipe IDs are stable documentation-test locators.

| Task | Recipe |
| --- | --- |
| [Get your first fraction](../README.md#your-first-exact-calculation) | `first-calculation` |
| [Checked integer arithmetic and dot products](guide/01-arithmetic-and-intervals.md#checked-integer-and-rational-dot-products) | `checked-integers` |
| [Normalize and compare exact fractions](guide/01-arithmetic-and-intervals.md#fractions-and-checked-arithmetic) | `rational-representation` |
| [Calculate closed interval bounds](guide/01-arithmetic-and-intervals.md#multiply-and-divide-closed-ranges) | `closed-intervals` |
| [Evaluate an integer quadratic form](guide/02-matrices.md#borrow-an-integer-matrix-and-evaluate-a-quadratic-form) | `integer-matrix` |
| [Multiply and transpose rational matrices](guide/02-matrices.md#multiply-rational-matrices) | `rational-matrix` |
| [Compute weighted Gram determinants](guide/03-gram-and-energy.md#check-a-gram-determinant-and-its-ordered-minors) | `weighted-gram` |
| [Compute finite positive-part energy](guide/03-gram-and-energy.md#evaluate-squares-positive-parts-and-an-energy-expansion) | `finite-energy` |
| [Check an integer positivity certificate](guide/04-certificates.md#verify-an-integer-factor-and-the-strict-boundary) | `integer-certificate` |
| [Check a fractional positivity certificate](guide/04-certificates.md#verify-a-fractional-matrix) | `rational-certificate` |
| [Check a nonpositive witness](guide/04-certificates.md#distinguish-a-refutation-from-an-inconclusive-witness) | `nonpositive-witnesses` |
| [Evaluate and differentiate polynomials](guide/05-polynomials-and-basis.md#evaluate-differentiate-add-and-multiply) | `polynomial-arithmetic` |
| [Interpolate and check boundary conditions](guide/05-polynomials-and-basis.md#reconstruct-a-polynomial-and-verify-its-boundary-data) | `interpolate-and-check` |
| [Calculate an induced coefficient metric](guide/05-polynomials-and-basis.md#measure-a-non-orthonormal-coordinate-representation) | `coordinate-metric` |
| [Assemble and extract matrix blocks](guide/06-blocks-and-schur.md#assemble-blocks-and-extract-a-column) | `block-copy` |
| [Verify a supplied Schur identity](guide/06-blocks-and-schur.md#verify-a-supplied-response-and-complement) | `schur-identities` |
| [Evaluate finite tree thresholds](guide/07-finite-trees.md#evaluate-values-and-threshold-predicates) | `finite-tree` |
| [Handle errors and exact workspaces](guide/08-errors-and-resources.md#handle-invalid-buffers-and-bounded-arithmetic) | `error-and-workspace` |
| [Project a centered window](guide/09-moments-and-jets.md#project-a-centered-window) | `boundary-flat-moments` |
| [Recover a polynomial from jets](guide/09-moments-and-jets.md#recover-a-polynomial-from-jets) | `repeated-node-hermite` |
| [Checked determinants and rank](guide/exact-elimination.md#checked-determinants-and-rank) | `checked-determinants-and-rank` |
| [Solve an exact system](guide/10-linear-systems.md#solve-with-and-without-a-consistent-right-hand-side) | `exact-system-with-obstruction` |
| [Construct a negative Schur witness](guide/11-canonical-schur.md#construct-a-negative-schur-witness) | `canonical-schur-witness` |
| [Convolve finite divisor weights](guide/12-finite-arithmetic.md#convolve-finite-divisor-weights-and-split-a-möbius-sum) | `finite-divisor-arithmetic` |
| [Compress a polynomial kernel](guide/12-finite-arithmetic.md#compress-a-polynomial-kernel-and-verify-the-finite-grid-budget) | `supplied-polynomial-kernel` |
| [Prove a finite divisor defect](guide/divisor-defects.md#compute-the-defect-energy-of-an-explicitly-padded-coefficient-family) | `finite-divisor-defects` |
| [Verify a signed product kernel](guide/product-kernel.md#verify-the-signed-alias-and-preserve-the-corner-compensation) | `compensated-product-kernel` |
| [Construct a monic Laguerre polynomial](guide/13-weighted-finite-forms.md#construct-a-monic-laguerre-polynomial) | `monic-laguerre` |
| [Coalesce finite signed atoms](guide/13-weighted-finite-forms.md#coalesce-finite-signed-atoms) | `finite-jordan-mass` |
| [Build a signed Pick form](guide/13-weighted-finite-forms.md#build-a-signed-pick-form) | `real-signed-pick` |
| [Check a periodic Abel-tail bound](guide/periodic-abel-tail.md#compute-the-rational-four-column-upper-bound) | `periodic-abel-tail` |
| [Multiply a Laurent prefix](guide/laurent-prefixes.md#multiply-a-prefix-by-a-negative-power) | `truncated-laurent-product` |
| [Compute symbolic prime weights](guide/symbolic-prime-weights.md#compute-the-finite-inverse-and-materialize-an-exact-prime-log-form) | `symbolic-prime-weights` |
| [Integrate a rational cell product](guide/14-piecewise-energy-and-laplace.md#integrate-two-polynomials-on-rational-cells) | `rational-cell-product` |
| [Build a grouped Laplace Gram](guide/14-piecewise-energy-and-laplace.md#build-a-confluent-laplace-gram) | `grouped-laplace-gram` |
| [Check a weighted moment inequality](guide/14-piecewise-energy-and-laplace.md#compare-an-exact-weighted-power-moment) | `weighted-jensen` |
| [Evaluate a higher pole and verify isolation](guide/higher-poles.md#compute-a-normalized-jet-and-verify-a-capped-disk) | `higher-pole-jet-and-isolation` |
| [Take an adaptive residual step](guide/15-residual-iteration.md#take-an-exact-adaptive-residual-step) | `metric-residual-step` |
| [Verify a complete population and removal ledger](guide/population-ledger.md#verify-a-removal-pair-and-preserve-the-missing-fingerprint-bins) | `finite-population-ledger` |
| [Construct a signed Gram witness](guide/16-construct-and-check.md#construct-a-signed-gram-witness) | `construct-gram-witness` |
| [Recover a codimension-one completion](guide/16-construct-and-check.md#recover-a-codimension-one-completion) | `construct-completion` |
| [Verify an ordinary cubic Schur coefficient](guide/16-construct-and-check.md#verify-the-ordinary-cubic-schur-coefficient) | `ordinary-schur-cubic` |
| [Compare signed selector and survivor energy](guide/algebra-certificates.md#compare-selected-energy-and-transfer) | `signed-selector-and-transfer` |
| [Verify exact symmetric inertia](guide/algebra-certificates.md#verify-inertia-with-an-exact-factor) | `exact-inertia-with-zero-block` |
| [Build a physical metric adjoint](guide/algebra-certificates.md#build-physical-metrics-and-an-adjoint) | `physical-metric-adjoint` |
| [Check the complete Krylov span](guide/krylov-starts.md#compare-an-initial-vector-and-its-image) | `krylov-start-ranks` |
| [Accumulate wide fractions and check a scaled factor](guide/wide-factors.md#accumulate-fractions-and-verify-a-denominator-cleared-factor) | `checked-wide-factors` |

For deeper mathematical assumptions and source correspondence, see [API](API.md) and [Mathematical foundations](MATHEMATICAL_FOUNDATIONS.md). For caller buffers and numerical failures, start with [errors and resources](guide/08-errors-and-resources.md).

The original ordinary examples and benchmark remain in [examples](../examples/). The recipe programs use only the public crate interface. The qualification workflow is designed to compile and execute these exact Markdown blocks against the staged package; passing a code review alone does not establish that the current run passed.
