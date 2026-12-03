# Finite weight and atom contracts

## X04 · Monic Laguerre and factorial moments

Write `M(x^k)=k!` and extend by linearity. On each monomial,
`M(x^a (D−1) x^b) = −a M(x^(a−1) x^b)`, with the zero-derivative
term understood as zero at `a=0`. Repeating this identity gives
`M(L_n q)=M(x^n D^n q)` for the monic Rodrigues polynomial
`L_n=(-1)^n(D−1)^n x^n`. That moment is zero below degree n and is
`(n!)²` for `q=L_n`. The implementation constructs coefficients by the
three-term recurrence and checks them by the descending ratio from the
binomial expansion. It computes the shifted squared norm factor as the
square of the scaled factorial divided by `2δ`.

[Paper IX, §4][ix] supplies the shifted monic convention. The finite rational
factor is `(n!)²/(2δ)^(2n+1)` for `δ>0`. The exponential factor
`exp(−2δT)` belongs to the analytic evaluation with its own inputs and
enclosure. The numerical policy is bounded checked rationals.

## X15 · Real finite resolvent and signed Pick forms

Use `F(t)=Σ r_β/(β−t)` after grouping exact real poles. Every retained pole
is excluded from the sample set, including zero residues. The constructor
forms `Cᵀ diag(r) C`, where `C[β,j]=1/(β−t_j)`. The checker independently
evaluates all divided differences, using `F′(t_j)` for coincident samples.
The proof subtracts the two fractions for each pole over a common
denominator. All entries use the same supplied samples and grouped data.

A positive subspace pulls back into the positive residue coordinates
injectively, because any vector in the kernel of that coordinate
projection has nonpositive energy. The negative bound follows by reversing
signs. When there are at least as many distinct samples as poles the
evaluation is surjective. A rational function with those poles and a
numerator of degree less than the number of poles cannot have that many
distinct zeros unless every residue vanishes. Independence then gives the
inertia of the residue diagonal plus the unused zero dimensions. The
verifier checks actual Gram entries and actual congruence before comparing
the counts. [Paper XIX, §4][xix]

## X19 · Coalesced finite signed atoms

The constructor sorts caller-owned storage by exact coordinate and mass,
adds all contributions at each identical coordinate, and emits each
nonzero mass once. The independent verifier checks the coordinate order
and every group sum against the original list, including omitted groups.
Jordan variation sums the magnitudes only after coalescing. A supplied
weight per coalesced coordinate gives the signed total `Σ r_j w_j` and
the upper bound `Σ |r_j w_j|` by the triangle inequality. These are
finite real rational coordinate identities. Closed endpoints include
their coordinate and open endpoints omit it.

[ix]: https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/papers/2026-11-21/Paper_IX_Multiplicity_Sensitive_Native_Residual_Terminal_Memory_2026-10-24_v0_2_PROOFREAD.pdf
[xix]: https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/papers/2026-11-21/Paper_XIX_Grouped_Signed_Spectral_Residues_Source_Visibility_2026-10-29_v0_2_PROOFREAD.pdf
