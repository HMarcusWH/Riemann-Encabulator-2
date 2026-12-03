# Centered moments, normalized jets and Hermite interpolation

The P19 candidate uses finite canonical `Rational128` inputs. Centered moments
and projection concern rational coefficient vectors. Jets and interpolation
concern formal polynomials. The audited wider sources contain additional
analytic statements with their own domains.

## Centered moments and projection

For a nonempty odd-length slice with midpoint `K`, entry `i` has centered
index `i − K`. The order-`j` result is the sum of each entry times the
`j`th power of its index, with `0^0 = 1`. Bulk evaluation computes consecutive
orders beginning at zero. An empty order output is valid for a valid window.
The projection requires `K ≥ 1`, including the length-three case with zero
output coordinates. Invalid shape and invalid projection domain are distinct
from arithmetic failure.

The proof uses the three moment equations. Let `S0`, `S1` and `S2` denote
contributions outside `−1, 0, 1`. The missing three entries `a`, `b`, `c`
satisfy `a + b + c = −S0`, `−a + c = −S1` and `a + c = −S2`.
Their unique solution is `a = (S1 − S2)/2`, `b = S2 − S0` and
`c = −(S1 + S2)/2`. Solving on the exterior entries gives the same projection
as applying the three-point correction to the original vector. It skips work
on entries whose original values cancel. The check compares all exterior
coordinates and independently tests the three zero moments. Their uniqueness
proves idempotence. Reversal changes the sign of the first moment and exchanges
`a` and `c`. The three-coordinate map has an inverse, so the common kernel has
dimension `2K − 2`. The projection is generally oblique.

The source is Persistent Finite Detection, §5, Definition 5.1 and Lemma 5.2.
The pinned Lean `Zeta23.CCM.boundaryFlatCorrection`,
`boundaryFlatProject_boundaryFlat` and `boundaryFlatProject_idempotent`
specialize through the embedding of rationals into complex numbers. The source
blob is `ccad52b06c052e02e49ab220c6ea2b387c726876` at the archive commit below.
The three-equation derivation supplies the local proof of the exterior-only
implementation. [Pinned projection source][projection]

## Normalized jets

The `j`th output is the coefficient of `t^j` in `p(x+t)`. Polynomials have
ascending coefficients. An empty polynomial represents zero and coefficients
past the formal degree are zero. Horner translation preserves this invariant
after each input coefficient. Multiplication by `x+t` gives the recurrence
`J'_j = x J_j + J_(j−1)` with a zero missing term. Descending updates retain the
previous lower-order term. The product of two provided jets uses truncated
convolution. Converting an ordinary derivative divides by `2, …, j`, which
computes `1/j!` of the input without storing the factorial. These operations
use local polynomial algebra over rationals.

## Grouped Hermite interpolation and determinant

Each distinct node has a positive multiplicity. Values are ordered by input
node, then normalized jet order. With total multiplicity `M`, output has `M`
ascending coefficients. Empty groups produce the zero polynomial and the
empty confluent determinant is one. A zero node is valid. The implementation
uses `2M` rational scratch entries for expanded nodes and confluent divided
differences. The descending divided-difference update retains the previous
order before reuse. An interval whose endpoints are the same repeated node
is the single-node Taylor functional of that order. On any interval with
unequal endpoints, differentiation of the usual interpolating-difference
identity gives the ordinary divided-difference recurrence, including repeated
jet constraints in the overlap. Nested Newton evaluation recovers the
monomial coefficients. The check translates the resulting polynomial at each
node and compares every required coefficient. A second solution would yield a
nonzero polynomial of degree less than `M` divisible by all `M` linear factors
with multiplicity, which is impossible.

The grouped normalized monomial determinant is the product over pairs
`i < j` of `(x_j − x_i)^(m_i m_j)`. The repeated-node monic Newton polynomials
form a unit triangular basis change. Each diagonal functional picks the
product of prior unequal factors, which proves the displayed sign and exponent.
This is the rational specialization of
`Zeta23.OPICAFollowup.OPICAConfluentAudit.normalizedHermite_determinant` in
blob `1b0aa22e06edc611710782341731fec145fdc3f2`. Paper XII §5.1 gives the same
normalized monomial order. `coordinateHermite_determinant` and
`profile_jet_confluent_determinant` have additional node and basis factors.
Those determinants retain their separate source contracts. [Pinned jet source][confluent]

## Outputs, bounds and independent replay

Boundary-flat projection calculates all replacement coordinates before writing.
Moments and jets use caller output directly, with invalid contents on a late
arithmetic failure. Interpolation also invalidates output and scratch after a
late arithmetic error. Its layout checks precede writes. Returned `WideError`
reports computational failure. A false verifier result concerns the supplied
candidate. Time is quadratic in total multiplicity for interpolation, and the
individual jet operations use output-sized storage. An intermediate may
outgrow the native checked profile when the mathematical final value is small.

The [independent Python reference](../../verification/p19_reference.py)
directly applies powers and binomial coefficients. It solves the small Hermite
systems and obtains the determinant by rational row reduction in the original
monomial coordinates. The [public API tests](../../tests/p19.rs) replay the frozen
reference stream and exercise empty data, bad shapes, duplicate nodes, zero
multiplicity, strict check mismatches and bounded late failure.

The pinned Lean replay records the original declaration types, their axiom
lists and exact compiler import closures. It binds the centered correction
and normalized Hasse determinant to their archive proofs. The Rust
construction continues to use the rational specialization and local
arguments above. [Source replay and receipts](../../verification/source_audits/p19/README.md)

[projection]: https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/Zeta23/CCM/BoundaryFlatProjection.lean#L133
[confluent]: https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/Zeta23/OPICAFollowup/ConfluentProfiles.lean#L163
