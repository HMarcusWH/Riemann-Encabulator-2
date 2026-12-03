# Finite selector, survivor transfer, and two-shell calibration

The production APIs in `selector`, `survivor`, and `calibration` use exact
reduced `Rational128` values. Their implementations use constant additional
storage, stream finite families in linear arithmetic operation count, and
return typed errors if a premise or wide arithmetic capacity check fails.
A successful bound reports the exact value, budget, and inequality result.

| Operation | Exact contract |
| --- | --- |
| `selector::positive_square_change` | Returns the left positive-part square minus the right positive-part square and the bound `2H × abs(u − v)` on its magnitude. Both magnitudes must fit within `H`. |
| `selector::signed_selector_comparison` | Uses a single polarity across a finite family. Signed weights affect the energy change, and their magnitudes enter the budget. |
| `selector::weighted_selector_distance` | Compares the weighted squared distance after selection with the original weighted squared distance. Requires nonnegative weights. |
| `selector::opposed_product` | Returns oriented charge, discrepancy, opposed cost and remainder. In positive polarity these are `r = e − o`, `D = e + o`, `q = 4 max(e, 0) max(−o, 0)`, and `max(r, 0)² − q` with upper bound `D²`. Negative polarity swaps the deviations. |
| `selector::weighted_opposed_remainder` | Sums nonnegative weighted remainders and their discrepancy-square budgets. |
| `survivor::conservation_terms` | Requires `N = t + P + M`. Uses the exact center `(m − t)/2`, including negative centers. Returns `e = P − center`, `o = M − center`, `r = P − M`, and `D = N − m`. |
| `survivor::finite_transfer_budget` | Checks the count partition, signed-charge count feasibility, `R = r + d`, nonnegative weights and valid heights `H`. For one polarity `s`, compares `Σ w max(sR, 0)²` with the sum of opposed costs, squared discrepancies and local removal budgets `2wH × abs(d)`. |
| `calibration::two_shell_bound` | Compares `det(v1, v2)² f²` with `(‖v1‖² + ‖v2‖²) (‖fv1 − u1v‖² + ‖fv2 − u2v‖²)`. Zero determinant gives a valid zero target. |
| `calibration::weighted_two_shell_bound` | Sums the same two-shell bound over supplied samples using fixed calibrators and nonnegative weights. |

`survivor` accepts scalar counts and charges for a supplied finite population
with sign `+1` or `−1`. A charge is feasible for a count if its magnitude is
within that count and has the same parity. The caller supplies reference mass
for the original cell and a removal count and charge that include every
removed label, with each label counted once. This includes spent partners.
Verification of actual label identities, coverage, and pair nonreuse belongs
to the separate label-record contract. Cancellation across cells leaves their
individual removal costs in the sum.

At the arithmetic boundary, the original count must fit `i128`. Exact
fractions and intermediate computations are bounded by `Rational128`.
The scalar change factors the difference of selected squares. Weighted
remainders compare magnitudes before taking any unnecessary selected square.
An empty family returns exact zero. Premise checks still apply to zero-weight
entries.

The contract specializes finite real statements to supplied exact rational
inputs. Native density, integer-cell endpoints, Möbius population statistics,
matching quality, and asymptotic energy rates are external to these routines.
Compilation receipts cover the pinned source statements and derived scalar
formulas. Rust oracle tests independently compute finite exact controls. See
the [P18a source audit](../../verification/p18a/source.md) and
[P18b replay](../../verification/p18b/README.md).
