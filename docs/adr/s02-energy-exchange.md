# Signed window exchange and whole-operator concentration

`energy_exchange` evaluates supplied real rational window maps `J0,J1`,
both of shape `m × n`. Form a verified positive-definite codomain metric
`W` and domain metric `G` with `metric::prepare_metric`. Then pass the two
complete matrices and shared `W` to `ExchangeWindows::new`.

## Point evaluation and global certification

- `exchange_components` applies both maps to `u`. It gives the two
  nonnegative energies `C_plus = ||J0u+J1u||²_W/2` and
  `C_minus = ||J0u−J1u||²_W/2`. Their sum is the actual concentration
  `C(u)` and their difference is the signed exchange.
- `exchange_mixed_bound` checks the actual signed pairing
  `X(v,u) = (J0v)ᵀ W (J1u) + (J1v)ᵀ W (J0u)`. Its squared budget is
  `C(v) C(u)`. These two point APIs use the shared codomain metric and
  borrow no dense domain forms.
- `certify_exchange` checks `c >= 0` and the complete symmetric form
  `cG − J0ᵀ W J0 − J1ᵀ W J1` by exact inertia. It returns an immutable
  certificate tied to the maps, both metrics, and `c`. A zero codomain
  or zero domain gives structurally zero concentration, after scalar and
  shape checks. A successful individual vector test establishes no global
  bound by itself.
- `exchange_norm_bound` solves `G out = H u` for the supplied vector, where
  `H = J0ᵀ W J1 + J1ᵀ W J0`. It checks this original-coordinate equation
  and compares the squared norm `outᵀ G out` with `c C(u)`.

For example, use the Euclidean domain of dimension two and scalar
codomain. The maps `J0 = [1, 0]` and `J1 = [0, 1]` give `C = I`, so
`c = 1` is accepted. For `u = [2, −3]` the action is `[−3, 2]`, both sides
of the norm bound equal 13, and the signed point exchange is `−12`.
Using `[0, 1]` for both maps requires `c >= 2`, even though the same pair
has zero concentration on `[1, 0]`.

## Weighted and complete old/late evaluations

`weighted_exchange_budget` accepts individually certified window pairs
with any exact signed weights. All actual original metric entries must
match the supplied common metrics. The mixed value uses signed weights,
and its bound uses `sum |w_i| C_i(v)` times `sum |w_i| C_i(u)`. The combined
norm uses `(sum |w_i| c_i) (sum |w_i| C_i(u))`. The implementation solves
once against the signed aggregate right-hand side and verifies the mixed
pairing against that same right-hand side. Empty or all-zero weighted
families produce exact zero action and energy.

For the specific nonnegative old/late ledger, supply `ExchangeInventory`
with complete uniquely sorted labels, exact positions and a declared
X20 comparison identity. `old_late_exchange_budget` checks one classified
term for each matching entry in order, and checks matching context,
actual metrics, nonnegative weights, and the certified global constants.
Positions strictly below the threshold belong to old, with `c_i <= 2`.
Positions at and above it belong to late, with `c_i <= 1`. The returned
constant budget is `late_mass + 2 old_mass`. Completeness concerns the
supplied inventory. Actual prime powers and logarithmic positions belong
to the external source adapter.

## Resources

| Routine | Storage and exact arithmetic |
| --- | --- |
| Point components and mixed | `2m` or `4m` work entries, respectively. Fixed numbers of dense map applications and metric pairings cost `O(mn+m²)`. |
| Global certificate | Heavy dense check with `n²` form entries, `2m` column entries and shared exact inertia workspace. Form construction costs `O(nm²+n²m)`. Inertia and rank add dense cubic work. |
| Single action | `4m+2n` work entries and `O(mn+m²+n²)` arithmetic for maps, metrics, checked solve, and original equation. |
| Weighted action | `6m+2n` work entries. Streaming cost is linear in terms, using actual full maps and metric-entry equality checks per term. One final domain solve costs `O(n²)`. |
| Old/late inventory | Linear in labels, with exact full metric equality checks per term, and constant additional storage. |

Use `exchange_workspace_size` for prepared shapes. These are counts of
bounded arithmetic operations, with capacity errors possible. Shared
metric and inertia work is reusable. The implementation uses caller
storage and performs no core heap allocation. See the [source and oracle record](../../verification/s02/README.md).
