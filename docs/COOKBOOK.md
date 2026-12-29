# Cookbook

Each of these 65 recipes is a complete Rust program for the finite core. For recurrence discovery or proof replay, use the [companion APIs](API.md#working-with-recurrences).

1. [Create a consumer application](GETTING_STARTED.md#install-from-a-local-checkout) using the alpha.11 core from this checkout.
2. Follow a task link. Copy its Rust block into the application's `src/main.rs`.
3. Run `cargo +1.100.1 run --offline --locked` in the application directory. Compare stdout with the text below the program.

The preview workflow compiles and runs the marked programs against the extracted Cargo package in debug and release mode. The ID in each row lets you find the same program in the test report.

[First calculations](#first-calculations) · [Linear systems and certificates](#linear-systems-and-certificates) · [Polynomials and moments](#polynomials-and-moments) · [Arithmetic and kernels](#arithmetic-and-kernels) · [Energy and residuals](#energy-and-residuals) · [Gram and Schur witnesses](#gram-and-schur-witnesses) · [Spectral questions](#spectral-questions) · [Trees and populations](#trees-and-populations)

## First calculations

| Task | Recipe ID |
| --- | --- |
| [Get your first fraction](../README.md#your-first-exact-calculation) | `first-calculation` |
| [Checked integer arithmetic and dot products](guide/01-arithmetic-and-intervals.md#checked-integer-and-rational-dot-products) | `checked-integers` |
| [Normalize and compare exact fractions](guide/01-arithmetic-and-intervals.md#fractions-and-checked-arithmetic) | `rational-representation` |
| [Calculate closed interval bounds](guide/01-arithmetic-and-intervals.md#multiply-and-divide-closed-ranges) | `closed-intervals` |
| [Evaluate an integer quadratic form](guide/02-matrices.md#borrow-an-integer-matrix-and-evaluate-a-quadratic-form) | `integer-matrix` |
| [Multiply and transpose rational matrices](guide/02-matrices.md#multiply-rational-matrices) | `rational-matrix` |
| [Compute weighted Gram determinants](guide/03-gram-and-energy.md#check-a-gram-determinant-and-its-ordered-minors) | `weighted-gram` |
| [Compute finite positive-part energy](guide/03-gram-and-energy.md#evaluate-squares-positive-parts-and-an-energy-expansion) | `finite-energy` |
| [Handle errors and exact workspaces](guide/08-errors-and-resources.md#handle-invalid-buffers-and-bounded-arithmetic) | `error-and-workspace` |
| [Accumulate wide fractions and check a scaled factor](guide/wide-factors.md#accumulate-fractions-and-verify-a-denominator-cleared-factor) | `checked-wide-factors` |

## Linear systems and certificates

| Task | Recipe ID |
| --- | --- |
| [Check an integer positivity certificate](guide/04-certificates.md#verify-an-integer-factor-and-the-strict-boundary) | `integer-certificate` |
| [Check a fractional positivity certificate](guide/04-certificates.md#verify-a-fractional-matrix) | `rational-certificate` |
| [Check a nonpositive witness](guide/04-certificates.md#distinguish-a-refutation-from-an-inconclusive-witness) | `nonpositive-witnesses` |
| [Assemble and extract matrix blocks](guide/06-blocks-and-schur.md#assemble-blocks-and-extract-a-column) | `block-copy` |
| [Verify a supplied Schur identity](guide/06-blocks-and-schur.md#verify-a-supplied-response-and-complement) | `schur-identities` |
| [Checked determinants and rank](guide/exact-elimination.md#checked-determinants-and-rank) | `checked-determinants-and-rank` |
| [Solve an exact system](guide/10-linear-systems.md#solve-with-and-without-a-consistent-right-hand-side) | `exact-system-with-obstruction` |
| [Construct a negative Schur witness](guide/11-canonical-schur.md#construct-a-negative-schur-witness) | `canonical-schur-witness` |
| [Check the determinant and inertia of regular prefixes](guide/regular-shell-ledger.md#verify-a-two-prefix-ledger) | `regular-shell-ledger` |
| [Verify exact symmetric inertia](guide/algebra-certificates.md#verify-inertia-with-an-exact-factor) | `exact-inertia-with-zero-block` |

## Polynomials and moments

| Task | Recipe ID |
| --- | --- |
| [Evaluate and differentiate polynomials](guide/05-polynomials-and-basis.md#evaluate-differentiate-add-and-multiply) | `polynomial-arithmetic` |
| [Interpolate and check boundary conditions](guide/05-polynomials-and-basis.md#reconstruct-a-polynomial-and-verify-its-boundary-data) | `interpolate-and-check` |
| [Calculate an induced coefficient metric](guide/05-polynomials-and-basis.md#measure-a-non-orthonormal-coordinate-representation) | `coordinate-metric` |
| [Project a centered window](guide/09-moments-and-jets.md#project-a-centered-window) | `boundary-flat-moments` |
| [Recover a polynomial from jets](guide/09-moments-and-jets.md#recover-a-polynomial-from-jets) | `repeated-node-hermite` |
| [Construct a monic Laguerre polynomial](guide/13-weighted-finite-forms.md#construct-a-monic-laguerre-polynomial) | `monic-laguerre` |
| [Multiply a Laurent prefix](guide/laurent-prefixes.md#multiply-a-prefix-by-a-negative-power) | `truncated-laurent-product` |
| [Evaluate a higher pole and verify isolation](guide/higher-poles.md#compute-a-normalized-jet-and-verify-a-capped-disk) | `higher-pole-jet-and-isolation` |
| [Construct a centered moment kernel](guide/centered-moment-filtration.md#construct-a-centered-moment-kernel) | `centered-moment-kernel` |
| [Compute a centered physical moment Gram](guide/centered-moment-metric.md#compute-a-centered-physical-moment-gram) | `centered-physical-moment-gram` |

## Arithmetic and kernels

| Task | Recipe ID |
| --- | --- |
| [Convolve finite divisor weights](guide/12-finite-arithmetic.md#convolve-finite-divisor-weights-and-split-a-möbius-sum) | `finite-divisor-arithmetic` |
| [Compress a polynomial kernel](guide/12-finite-arithmetic.md#compress-a-polynomial-kernel-and-verify-the-finite-grid-budget) | `supplied-polynomial-kernel` |
| [Prove a finite divisor defect](guide/divisor-defects.md#compute-the-defect-energy-of-an-explicitly-padded-coefficient-family) | `finite-divisor-defects` |
| [Verify a signed product kernel](guide/product-kernel.md#verify-the-signed-alias-and-preserve-the-corner-compensation) | `compensated-product-kernel` |
| [Coalesce finite signed atoms](guide/13-weighted-finite-forms.md#coalesce-finite-signed-atoms) | `finite-jordan-mass` |
| [Build a signed Pick form](guide/13-weighted-finite-forms.md#build-a-signed-pick-form) | `real-signed-pick` |
| [Check a periodic Abel-tail bound](guide/periodic-abel-tail.md#compute-the-rational-four-column-upper-bound) | `periodic-abel-tail` |
| [Compute symbolic prime weights](guide/symbolic-prime-weights.md#compute-the-finite-inverse-and-materialize-an-exact-prime-log-form) | `symbolic-prime-weights` |

## Energy and residuals

| Task | Recipe ID |
| --- | --- |
| [Integrate a rational cell product](guide/14-piecewise-energy-and-laplace.md#integrate-two-polynomials-on-rational-cells) | `rational-cell-product` |
| [Build a grouped Laplace Gram](guide/14-piecewise-energy-and-laplace.md#build-a-confluent-laplace-gram) | `grouped-laplace-gram` |
| [Check a weighted moment inequality](guide/14-piecewise-energy-and-laplace.md#compare-an-exact-weighted-power-moment) | `weighted-jensen` |
| [Verify a fractional residual balance](guide/finite-energy-budgets.md#verify-a-fractional-balance-at-one-exact-point) | `fractional-residual-balance` |
| [Take an adaptive residual step](guide/15-residual-iteration.md#take-an-exact-adaptive-residual-step) | `metric-residual-step` |
| [Check a perturbed candidate energy](guide/residual-enclosures.md#check-an-exact-candidate-energy-interval) | `perturbed-candidate-energy` |
| [Compare signed selector and survivor energy](guide/algebra-certificates.md#compare-selected-energy-and-transfer) | `signed-selector-and-transfer` |
| [Build a physical metric adjoint](guide/algebra-certificates.md#build-physical-metrics-and-an-adjoint) | `physical-metric-adjoint` |
| [Verify both window channel energies](guide/signed-window-exchange.md#verify-both-channel-energies) | `signed-window-exchange` |
| [Verify exact norm and index norm](guide/centered-index-poincare.md#verify-exact-norm-and-index-norm) | `centered-index-poincare` |

## Gram and Schur witnesses

| Task | Recipe ID |
| --- | --- |
| [Construct a signed Gram witness](guide/16-construct-and-check.md#construct-a-signed-gram-witness) | `construct-gram-witness` |
| [Recover a codimension-one completion](guide/16-construct-and-check.md#recover-a-codimension-one-completion) | `construct-completion` |
| [Check the transverse Gram direction](guide/gram-witness.md#construct-and-check-the-transverse-gram-direction) | `checked-transverse-gram` |
| [Check the sum-zero completion](guide/codimension-one-completion.md#verify-the-sum-zero-restriction-and-recover-the-completion-vector) | `checked-codimension-one-completion` |
| [Check an equal-diagonal negative direction](guide/two-translate-witness.md#check-a-real-equal-diagonal-negative-direction) | `real-two-translate-witness` |
| [Verify an ordinary cubic Schur coefficient](guide/16-construct-and-check.md#verify-the-ordinary-cubic-schur-coefficient) | `ordinary-schur-cubic` |
| [Check a bordered target Gram](guide/gram-least-squares.md#check-a-bordered-target-gram) | `bordered-target-gram` |

## Spectral questions

| Task | Recipe ID |
| --- | --- |
| [Check a physical spectral collision](guide/generalized-sylvester.md#check-a-physical-spectral-collision) | `verify-generalized-collision` |
| [Verify a whole-complement shift](guide/whole-complement-shift.md#verify-a-whole-complement-shift) | `verify-whole-complement-shift` |
| [Check the complete Krylov span](guide/krylov-starts.md#compare-an-initial-vector-and-its-image) | `krylov-start-ranks` |
| [Bracket a generalized ground level](guide/ground-pencils.md#bracket-a-generalized-ground-level) | `bracket-physical-ground` |
| [Check a bordered determinant at a spectral tie](guide/spectral-transport.md#check-a-bordered-determinant-at-a-spectral-tie) | `spectral-transport-at-tie` |
| [Verify a sharp shifted Gram radius](guide/spectral-source-bounds.md#verify-the-full-gram-and-retain-the-shift) | `sharp-shifted-gram-radius` |
| [Check a signed response budget and Abel endpoint](guide/signed-spectral-abel.md#check-a-strict-response-budget-and-the-abel-endpoint) | `signed-resolvent-and-abel` |

## Trees and populations

| Task | Recipe ID |
| --- | --- |
| [Evaluate finite tree thresholds](guide/07-finite-trees.md#evaluate-values-and-threshold-predicates) | `finite-tree` |
| [Verify a complete population and removal ledger](guide/population-ledger.md#verify-a-removal-pair-and-preserve-the-missing-fingerprint-bins) | `finite-population-ledger` |
| [Verify a stopping cover and signed charge branch](guide/stopping-tree-witnesses.md#verify-witnesses-from-the-original-tree) | `finite-stopping-cover-and-charge-branch` |

For input assumptions and memory requirements, see [errors and resources](guide/08-errors-and-resources.md) and the [API](API.md). For the underlying claims, follow the [mathematical foundations](MATHEMATICAL_FOUNDATIONS.md).

[Guide index](README.md#learn-by-task) · [Examples in the crate](../examples/) · [Documentation home](README.md)
