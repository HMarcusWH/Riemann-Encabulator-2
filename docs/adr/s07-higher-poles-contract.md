# Higher-pole coefficients and finite isolation

S07 adds real rational Taylor coefficients and finite disk geometry to the
atomic spectral module. The geometry uses pairs of supplied rational
coordinates and exact squared distances. The proofs below concern finite
inputs. Source context is grouped signed spectral residues (A02), confluent
Laplace jets (A10), and critical-boundary multiplicity (A13). These papers
have additional spectral and analytic premises. [A02][a02] · [A10][a10] · [A13][a13]

## Exact higher-pole coefficients

Each term supplies a rational pole `μ`, positive integer order `k` and
signed rational coefficient `r`. Grouping sorts by `(μ,k)` and
sums coefficients exactly. The returned view borrows the entire original
inventory and the grouped rows, including zero sums. Evaluation at
`z₀=μ` is permitted when every order at that pole has canceled. A nonzero
group at the center rejects the entire Taylor request before writing.
The existing simple-pole table retains its strict supplied-pole policy.

The normalized coefficient for a term of `R(z₀+t)` at order `j` is

```text
r binom(k+j-1,j) / (μ-z₀)^(k+j).
```

The identity follows by raising the geometric series to power `k` and
counting the ways to distribute `j` among its factors. In code the first
coefficient uses repeated squaring of `μ-z₀` with checked divisions.
Subsequent coefficients use the ratio `(k+j)/(j+1)/(μ-z₀)`, so the
normalized path forms neither factorials nor an explicit binomial
integer. Summing by order gives the requested real coefficients.
The ordinary derivative needs a factor `j!`. The separate signed
Laplace adapter applies `(-1)^j` to the normalized coefficient and
matches the sign convention in M53 Lemma 14.15.

## Exact disk geometry

The input is a distinct supplied list `(aᵢ,bᵢ)` with `aᵢ<σ`, an
open interval `(lo,hi)` for the center ordinate and an optional
positive cap `c` on the radius. The center is `(σ,γ)`.
The squared distance to point `i` is
`Dᵢ(γ)=(σ-aᵢ)²+(γ-bᵢ)²`.

With a cap, first compute each squared distance at `bᵢ` clamped to
the closure `[lo,hi]`. This is the infimum over the open interval.
If every infimum is at least `c²`, there is no disk of radius at most
`c` containing any supplied point strictly inside. If a smaller
infimum occurs at a boundary, move inward by a positive step at most
half the interval width, one, and half the available slack divided by
`2|γ-bᵢ|+1`. The bound on quadratic distance growth for steps at most
one preserves strict cap slack. Without a cap, start at the midpoint.

At that interior center choose a nearest point `*` with maximal
ordinate among distance ties. Two distinct points with the same
ordinate cannot tie because their real coordinates are both strictly
to the left of the center line. The difference
`Dᵢ(γ+t)-D*(γ+t)` is affine in `t` with slope
`2(b*-bᵢ)`. Tied points thus move to strictly larger distances for
positive `t`. A negative slope at an untied point limits movement
to the initial positive gap divided by the absolute slope. Choose
half the smallest of these limits, the right interval distance,
one and the available cap slack divided by `2|γ-b*|+1` when capped.
The new center is interior, the same nearest point is unique, and
cap slack remains strict.

Choose a rational squared radius above the new nearest distance and
below the competing distance and cap limits. If both upper bounds are
absent, use nearest distance plus one. The verifier checks the actual
point index and center, strict interior and exterior powers, and the
actual squared cap. An empty inventory and an exact cap obstruction
have separate verified outcomes. All outcomes refer to the supplied
list and specified center interval. Analytic pole classification,
completeness of an external pole inventory and Cauchy-domain proof
require separate evidence.

The optional rational-radius search bisects an exact radius bracket
up to the caller's work limit. It compares each radius squared to
the certified strict distance bounds. Exhausted work returns
`None`. A supplied rational radius can be checked directly, including
an exact cap comparison in radius units.

## Resources, failure and independent checks

Grouping uses one caller-owned staging entry per input term and
in-place sorting. Sorted group keys make evaluation linear in the
number of groups per requested Taylor order, after the initial
checked powers. Geometry uses a fixed number of linear distance passes.
List validation is linear for sorted coordinates and quadratic in
the worst case for arbitrary ordering, preserving original indices in
either case. The bounded radius search uses constant extra storage
and reuses the established distance bounds.

Workspace and pole-order validation precede grouping writes.
Arithmetic errors can invalidate the written workspace or Taylor
output. Bounds are subject to the checked rational profile, including
cases whose intermediates exceed its capacity. Capacity errors have a
distinct disposition from an empty list, a cap obstruction, and a
radius work limit.

The [independent Fraction model](../../verification/s07_reference.py)
forms each denominator polynomial and solves coefficients by triangular
matching. It independently tests the vertical feasibility interval.
The [public API tests](../../tests/s07.rs) replay 120 higher-pole and
469 geometry cases, verify the returned disks against their actual
inventories, and exercise canceled pole orders, derivative signs,
boundary-only cap equality, the cap-feasible midpoint trap, competitor
ties and radius-versus-squared-radius rejection.

[a02]: https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/papers/2026-11-21/Paper_XIX_Grouped_Signed_Spectral_Residues_Source_Visibility_2026-10-29_v0_2_PROOFREAD.pdf
[a10]: https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/papers/2026-11-21/Paper_XVII_Confluent_Laplace_Jets_Conjugate_Pair_Bounds_v0_2_PROOFREAD.pdf
[a13]: https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/papers/2026-11-21/Paper_XIV_Critical_Boundary_Multiplicity_Source_Visibility_Causal_Zeta_2026-10-27_v0_2_PROOFREAD.pdf
