# Centered moment slices and their physical metrics

`moment_space` uses centered coefficient order `-K..=K`. An even seed
satisfies reversal symmetry and vanishing moments of orders `0, 2, 4, 6`.
An odd seed satisfies antisymmetry, a zero central coefficient, and vanishing
moments of orders `1, 3, 5, 7`. Its stored coefficients in positive indices
therefore determine the entire column. Small cutoffs down to zero are valid.

## Building a basis and applying the chart

1. Choose a cutoff and `moment_space::Parity`.
2. Allocate `basis_dimension(K, parity)` entries of type `[Rational128; 4]`.
3. Pass the buffer to `build_moment_basis_into`. The returned basis borrows it.
4. Use `basis.column_into(j, coefficients)` with `centered_len(K)` output
   slots for a requested dense seed column. Use `apply_seed_chart` with
   exact positive `beta` to form its physical column, or `invert_seed_chart`
   to recover the seed.

The basis uses positive anchors `1, 2, 3, 4`. The even free coordinates are
`0, 5, …, K`, and the odd free coordinates are `5, …, K`. Cases with no free
coordinates need no anchor values. The effective moment weights are one at
the even center, two at the other even nodes, and `2n` at odd node `n`.
The distinct squared nodes form a weighted Vandermonde system. Each free
column has its identity entry and the four anchors given by the Lagrange
reproduction formula. The builder checks all four reduced moments, and
independence and spanning follow from the identity block and invertible
anchor matrix. Dimensions are `max(K − 3, 0)` and `max(K − 4, 0)`.

For matching cutoffs `K >= 4`, `check_parity_sequence` checks the canonical
central section and the equality of every shifted odd free column with its
scaled even counterpart. `apply_parity_shift` multiplies each odd seed
coefficient by its signed index. `invert_parity_shift` divides a center-zero
even seed by its index away from the center. The image is the center-zero
even seed space and the even column at free index zero gives a section of
central evaluation. The chart and multiplication by the index commute.

## Checking a physical form

With verified seed basis `S`, the physical basis is `B = D S`, where
`D[n,n] = beta + n²`. Pass the same basis and positive `beta` to
`metric::physical_gram_into` and `metric::compress_form_into` to produce the
row-major Gram `G = BᵀB` and compressed form `F = Bᵀ A B`. The supplied
physical matrix `A` must be symmetric and have shape `(2K + 1) × (2K + 1)`.
For `physical_gram_apply_into`, supply coefficient vectors of length equal
to the basis dimension. The implementation uses the positive free diagonal
plus the four-anchor correction. It uses norm multiplicity one at zero and
two elsewhere in both parities.

`physical_lower_bound_into` checks the entire physical slice by computing
the inertia of `F + tolerance G` for nonnegative `tolerance`. The bound
holds exactly when there are zero negative directions. A zero-dimensional
slice is vacuously accepted. `chart_norm_bounds` gives the squared-norm
bounds using `beta²` and `(beta + K²)²`. The tolerance helpers `seed_to_physical_tolerance`
and `physical_to_seed_tolerance` transfer a nonnegative allowance using
these factors.

## Taking a metric adjoint

Prepare each supplied metric with `metric::prepare_metric`, allocating its
factors and scratch with `inertia::congruence_workspace_size`. The prepared
value ties the verified positive factors to the original Gram. For a map
`T` with shape `m × n` from the domain to the codomain, pass the metrics in
that order to `metric_adjoint_into`. Its result has shape `n × m` and needs
`n` scratch entries when both dimensions are positive. The implementation
solves `G_domain T_adj = Tᵀ G_codomain` through the verified factors and
checks that equation against the original matrices. Either empty axis gives
an empty adjoint, and an empty metric is valid for a zero-dimensional space.

## Storage and arithmetic costs

| Operation | Exact operation count and storage |
| --- | --- |
| Compact basis build | `O(r)` arithmetic and four caller entries per basis column where `r` is its dimension. One dense column takes `O(K)` writes. |
| Chart, seed check and parity vector shift | `O(K)` operations at the four fixed moment orders. Parity-sequence checking on compact bases takes `O(r)` operations. |
| Gram application | `O(r)` operations and a four-element stack contraction. Gram materialization takes `O(r²)` arithmetic and output entries. |
| Form compression | `O(K²)` symmetry checks plus `O(r²)` arithmetic with at most ten supported entries per lifted column. The output takes `r²` entries. |
| Whole-slice inertia and metric preparation | Heavy exact dense checks for a supplied arbitrary form or Gram. They use the shared checked inertia routine and its output and rank workspace sizes. Reuse prepared metrics across multiple adjoints. |
| Adjoint solve and verification | `O(mn² + m²n)` arithmetic and `n` extra rational entries for an `m × n` map with nonempty dimensions. |

These are arithmetic operation counts. Exact intermediate widths can still
cause a capacity error. Each operation documents when a failed call
invalidates caller arrays. No core operation allocates heap storage.

The [source and oracle record](../../verification/p22a/README.md) includes
the exact Paper XXVIII K=5 Gram reproduction, checked local Lean formulas,
and the outstanding compiled-native source audit. The finite chart consumes
supplied rational `beta`. The source's physical aperture relation
`beta = (L/(4π))²`, native analytic forms, and cofinal comparison are external.
