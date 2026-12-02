# General centered moment filtration and cubic charts

The `moment_filtration` module uses every distinct centered integer from
`−K` to `K`. `None` selects the full carrier. With
`moment_space::Parity::Even` or `Odd`, exact elimination uses the reduced
carrier and then lifts each basis column to the full centered order.

## Build a complete moment kernel

1. Choose `MomentRows::Consecutive(r)` for rows of orders `0..r`, or
   `MomentRows::Orders` to specify the actual orders. The consecutive mode
   requires `r <= 2K+1`. The center contributes to order zero.
2. Use `filtration_workspace_size` to allocate the constraint matrix,
   exact-rank scratch and enough output for a complete basis.
3. Call `moment_filtration_into`. Its result contains the actual rank and a
   borrowed row-major matrix. Each column is a centered kernel vector.

For the consecutive full carrier, the distinct centered nodes give an
invertible square Vandermonde matrix. The first `r` rows are independent, so
rank is `r` and nullity is `2K+1−r`. Zero rows give the full carrier. Imposing
all full-carrier rows gives a basis with zero columns. Arbitrary orders use
the actual checked rank. Duplicate rows and rows that vanish by parity are
valid and can reduce that rank.

The shared rank certificate checks an invertible original-coordinate minor
and exact dependencies for the remaining columns. The implementation uses
those dependencies to build the free-unit coordinate block, checks it, and
independently checks the product of the actual constraints and every returned
reduced basis column. Lifting mirrors coefficients with the selected sign.
The canonical free order is ascending reduced coordinate order.

## Compare a centered embedding

`centered_zero_extend` pads a smaller centered vector with exact zeros.
This preserves its centered moments and ordinary Euclidean norm. Use
`check_centered_energy_embedding` with the supplied form and any separately
supplied metric to check the actual centered principal blocks. Those tests
establish the identities `Eᵀ H_large E = H_small` and
`Eᵀ G_large E = G_small` for the padding map `E` on the supplied data.

## Build the centered cubic and one-step shell

For `K >= 1`, `cubic_chart_into` writes the odd cubic
`g(n) = n³ − ((3K²+3K−1)/5)n` and returns the removed slope. It is the
orthogonal Euclidean projection of the cubic off the index vector, since
the slope equals `sum(n⁴)/sum(n²)`. It vanishes identically at `K=1`.
`check_cubic_chart` checks each coordinate and the three boundary-flat
moments. The existing three-coordinate boundary-flat repair preserves outer
entries and gives a different result on the cubic.

`cubic_shell_corrections_into` uses the canonical one-step predecessor
size `N >= 1` and successor `K = N+1`. It constructs both boundary-flat
orthogonal shells with their quotient normalization. The odd shell has the
cubic's exterior coordinates. The even shell has the same exterior
coordinates after index multiplication. The restrictions to the predecessor
are respectively odd linear and even quadratic normal polynomials. These
properties identify the shells without input from any analytic source form.
On the full successor window the returned corrections `a` and `delta` are
supported on the predecessor and the routine checks
`a = −((2N−1)/6) delta` at each coordinate. It verifies all four supplied
output vectors' boundary-flat moments. The ratio is a consequence of this
normalization and the centered one-step restriction.

## Storage and failure behavior

For `q` selected rows, `c` reduced coordinates and ambient dimension `n`,
constraints require `q × c` rational entries and the returned basis requires
`n × nullity` entries. Use the shared rank workspace size for the remainder.
The heavy path is the general checked elimination and independent rank
verification. The fixed four-moment P22a basis has its own sparse structured
constructor. Embedding checks take linear vector writes or a quadratic
principal-block comparison. Cubic and shell construction use constant
additional storage and linear arithmetic. The core allocates no heap.

Shape failures before output writes preserve the output. Discard mutable
scratch and any partially written basis or shell output after a later
arithmetic error. A successful basis leaves the unused output tail untouched.

See the [source and oracle record](../../verification/x02/README.md).
