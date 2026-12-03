# Finite normalized Schur series

## Data and result

For `K ≥ 1`, give `K` square matrix coefficients `H_k` of a common order `n`, `K` vectors `b_k` of length `n`, and `K` scalar coefficients `a_k`. The constant matrix `H_0` must be symmetric and invertible. Higher matrices can be arbitrary on the same square shape. An order-zero matrix is the unique invertible map of the zero space. It gives empty response vectors and `s_k = a_k`.

The constructor returns the unique sequences that satisfy both identities in the truncated ring modulo `t^K`.

- `H(t) r(t) = b(t)` with `H(t) = Σ H_k t^k` and `r(t) = Σ r_k t^k`.
- `s(t) + b(t)ᵀ r(t) = a(t)` with `s(t) = Σ s_k t^k`.

The coefficients are normalized by degree. If they come from ordinary derivatives, degree `k` uses the ordinary derivative divided by `k!`. The finite computation requires no functions or limit assumptions.

## Construction and independent check

The shared P20b row-pivoted LU factorization runs once on `H_0`. Nonzero successive pivots prove invertibility since each completed elimination step is invertible. For each degree `k`, subtraction of previously known terms leaves `H_0 r_k = b_k − Σ_{i=1}^k H_i r_{k−i}`. Invertibility proves uniqueness at this degree. Induction proves uniqueness of the whole response through the requested degree and the second identity then determines the scalar coefficients.

The constructor also reconstructs both coefficientwise identities in the original coordinates before success. The separate accepting checker proves invertibility through the same shared factorization and multiplies the supplied response coefficients directly, without solving for them or comparing them to a generated response. A wrong supplied coefficient returns `Ok(false)`. An invalid shape, singular or nonsymmetric constant, or failed checked calculation returns an error.

`schur_series_workspace_size(n)` gives `n²` rationals for the factor, `n` row indices and `n` rationals for the current right-hand side. The checker uses only the first two buffers. Matrices borrow entries through the wide matrix view, so both orientations use logical row and column coordinates. Coupling and response blocks are coefficient-major. The outputs have exactly `K*n` and `K` cells. The constructor performs `O(n³ + K²(n² + n + 1))` bounded-rational operations, including the independent reconstruction, and allocates no heap memory. Successful operations use native checked `Rational128`; there is no fallback or claim that all representable results are reachable within this intermediate schedule. Any arithmetic or reconstruction failure after output writes begin invalidates both outputs. Shape failure, singularity, and failed initial factorization leave outputs untouched. Scratch may change once factorization begins.

## Ordinary stationary cubic

For supplied ordinary data and `b_0 = 0`, let `H_0 r = b_1`. Symmetry of `H_0` identifies the two cross products, so the checked finite expression is

`a_3 − 6 rᵀ b_2 + 6 rᵀ H_1 r`.

Writing degree-two coupling as `β_2 = b_2/2` and degree-three scalar as `α_3 = a_3/6`, the normalized response has degree-two coefficient `H_0⁻¹(β_2 − H_1 r)`. Substitution into the scalar identity gives `s_3 = α_3 − 2rᵀβ_2 + rᵀH_1r`. Multiplying by six gives the ordinary formula. The implementation directly checks `H_0r = b_1` before evaluating it. The special formula rejects nonzero `b_0`, even though the general series accepts it. For the scalar example `H = 2 + t`, `b = t`, `a = 0`, the normalized coefficient is `1/4` and the ordinary expression is `3/2`.

## Evidence and source boundary

The Python oracle expands truncated determinants with signed permutations and uses Cramer's rule with exact polynomial division. This supplies independent rational fixtures for a scalar stationary example, a pivoted symmetric constant with a nonsymmetric higher jet, mixed ordinary second coupling, a three-dimensional recurrence, and the zero space. Rust tests check every fixture in original coordinates and exercise wrong response/scalar claims, singularity, asymmetry, nonzero initial coupling, lengths, and working arithmetic overflow. The fixture is checked independently in normal and optimized Python.

The stationary cubic expression specializes the algebraic coefficients in `Zeta23.CCM.cubic_schur_third_deriv_response`. The supporting Lean source at archive commit `24895bed922d8a24ed8937c1cac56547260d4ddf` was inspected and its Git blob matched `368eca8f4338ce2b23bfdfff2c84da6dd081579b`. The Lean theorem additionally assumes a real complete inner-product space and ordinary derivative neighborhoods. This contract is the finite rational specialization with the separate elementary derivation above. [Pinned Lean source](https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/Zeta23/CCM/AbstractCubicSchur.lean#L209)

The first-bad cubic and inherited-stationarity manuscripts give analytic context to the response and normalization. Paper XXI §4 keeps the transported forcing, direct energy, and metric shift as three distinct error channels. The normalized series evaluates its supplied finite inputs and supplies no transported smooth-source or leakage bounds. [First-bad cubic](https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/papers/2026-11-21/First_Bad_Cubic_Rigidity_Weil_CCM_2026-09-08_v0_2.pdf) · [Inherited stationarity](https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/papers/2026-11-21/Inherited_Stationarity_Optimized_Schur_Curvature_Weil_CCM_2026-10-10_v0_3_MERGE_VERIFIED.pdf) · [Paper XXI](https://github.com/HMarcusWH/zeta-23-lean/blob/24895bed922d8a24ed8937c1cac56547260d4ddf/papers/2026-11-21/Paper_XXI_Complete_Finite_to_Smooth_Schur_Transport_FINAL.pdf)
