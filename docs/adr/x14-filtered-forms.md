# Filtered half-aperture forms and structured minors

## Filtered carrier and form

1. Choose a polynomial degree `m`, filter order `s`, and `Parity`.
   The even branch uses `s >= 1`, `K = m+s`. The odd branch uses `s >= 0`,
   `K = m+s+1`. The verified coefficient carrier always has `m+1` columns.
2. Allocate `filtered_half_workspace_size(m, s, parity)` and call
   `filtered_half_basis_into`. Its exact real centered Laurent columns use
   the parameter order `1, z+z^-1, …, z^m+z^-m` with the common factor
   `(2-z-z^-1)^s`. The odd branch has the extra factor `z-z^-1`.
3. Call `half_aperture_form_into` for the row-major restricted form
   `Cᵀ diag((-1)^n) C`. `half_aperture_inertia_into` computes this form and
   verifies the exact inertia with shared congruence and rank scratch from
   `inertia::congruence_workspace_size(m+1)`.

The common factor uses a symmetric checked binomial recurrence. Each
column has a distinct highest supported index and a unit-magnitude
coefficient there. The reduced moment rows verify the required parity
and filtered constraints. Independence from these leading coordinates
and the weighted-Vandermonde nullity establish completeness. The odd
scaled Laurent coefficients differ by a nonzero constant from the sine
normalization. Inertia is invariant under that scaling, while a Gram in
the manuscript's coefficient normalization requires the explicit factor.

The expected inertia for the even branch is
`(floor(m/2)+1, floor((m+1)/2), 0)` and the odd branch exchanges the two
nonzero-sign counts. For the original boundary-flat carrier at `K >= 2`,
use `m = K−2`, `s = 2` for even and `s = 1` for odd. These operations apply
only at half aperture, where the diagonal is exactly `(-1)^n`.

## Check a finite signed Cauchy–Binet identity

Pass the `n × r` supplied columns and `n` exact weights to
`structured_minors::diagonal_cauchy_binet`. It compares the direct weighted
Gram determinant with the sum of squared restricted minors multiplied by
their signed weight products. Set `max_subsets` to the allowed number of
`r`-element subsets of `n` rows. The checked subset count must fit that
limit before either side writes scratch. Negative weights are valid for
the identity. A PSD inference requires separate weight or form premises.
For `r = 0` the single empty term contributes one. For `r > n` the sum has
no terms. This is a finite matrix identity for supplied weights.

## Construct a Jacobi decomposition

`structured_minors::jacobi_split_into` takes a symmetric square form with
all nonempty leading determinants `D_k` nonzero. Use the three requested
output arrays and the shared congruence workspace. The routine verifies
the leading-block adjugate equations for the last column of each block's
adjugate in the original coordinates and returns the orthogonal columns.
Their energies are `D_k D_(k+1)`, with `D_0 = 1`. The alternating predicate
checks the actual signs of the leading determinants and returns a separate
result from existence of the decomposition. A zero leading minor yields a
typed error even if the full matrix is invertible. For order zero there
are no columns or energies and `D_0 = 1`.

## Check the centered-index norm inequality

`filtered_half::centered_index_poincare` checks the zero sum of a supplied
nonempty odd-length centered vector and returns both exact squared norms
and the bound `||u||² <= 4 ||n*u||²`. The inequality is strict on nonzero
zero-sum inputs. Here the index map multiplies by `n`, rather than the
half-aperture sign or the diagonal chart. At `K = 0` the zero vector gives
exact equality.

## Resources

| Routine | Storage and arithmetic costs |
| --- | --- |
| Filter basis | `2s+1` scratch entries and `(2K+1)(m+1)` output entries. Construction is linear in output size. The exact moment checks also depend on `s` and exponent size. |
| Filtered form and inertia | `O(K(m+1)²)` arithmetic to build the form. Shared dense exact inertia and independent rank verification are the heavy step. |
| Cauchy–Binet | `r²` rational entries, `elimination::determinant_workspace_size(r)` integer entries and `r` subset indices. This is a heavy check with `O(nr² + binomial(n,r) r³)` arithmetic using the shared determinant. |
| Jacobi | Heavy shared dense congruence, `d²` output column entries, `d+1` minors and `d` energies. Verification is cubic in order `d`. |
| Poincaré | `O(K)` arithmetic and constant additional storage. |

These are arithmetic operation counts. Exact intermediate widths can fail
with a typed capacity error. Discard mutable buffers on documented late
errors. The core allocates no heap. See the [source and oracle record](../../verification/x14/README.md).
